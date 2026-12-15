import csv
import json

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.views import PasswordChangeView
from django.contrib.messages.views import SuccessMessageMixin
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.db.models import Count
from django.http import HttpResponse, HttpResponseBadRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import urlencode
from django.utils.text import slugify
from django.views.decorators.http import require_POST

from checkin.forms import (
    EditionForm,
    FestivalCreationForm,
    ShortHelpPasswordChangeForm,
    SignupForm,
    VolunteerCreationForm,
    VolunteerPasswordForm,
)
from checkin.models import Edition, Festival, Membership, MembershipRequest, Origin, Visit
from checkin.permissions import can_reset_password, membership_required
from checkin.selectors import (
    count_pending_requests,
    generate_unique_festival_slug,
    get_active_edition,
    get_next_edition,
    get_register_counters,
    normalize_for_search,
)
from checkin.stats import (
    get_comparison,
    get_hour_export_rows,
    get_hourly_evolution,
    get_key_figures,
    get_origin_export_rows,
    get_ranking,
)


def home(request):
    if request.user.is_authenticated:
        return redirect("checkin:select_festival")
    return render(request, "checkin/home.html")


def signup(request):
    if request.user.is_authenticated:
        return redirect("checkin:select_festival")

    if request.method == "POST":
        form = SignupForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("checkin:select_festival")
    else:
        form = SignupForm()

    return render(request, "checkin/signup.html", {"form": form})


class PasswordChangeFlow(SuccessMessageMixin, PasswordChangeView):
    template_name = "checkin/password_change.html"
    form_class = ShortHelpPasswordChangeForm
    success_message = "Mot de passe modifié."

    def get_success_url(self):
        return reverse("checkin:select_festival") + "?all=1"


@login_required
def select_festival(request):
    memberships = Membership.objects.filter(user=request.user).select_related("festival")
    # "all=1" lets in-app links (the "<- Événements" back link) force the real list
    # page even for a single-membership user, instead of bouncing straight back to their
    # only festival - the shortcut below is only for the plain post-login landing.
    if memberships.count() == 1 and request.GET.get("all") != "1":
        membership = memberships.first()
        target_view = "checkin:stats" if membership.role == Membership.ROLE_ORGANISATEUR else "checkin:register"
        return redirect(target_view, festival_slug=membership.festival.slug)
    for membership in memberships:
        membership.pending_count = (
            count_pending_requests(membership.festival) if membership.role == Membership.ROLE_ORGANISATEUR else 0
        )
    return render(request, "checkin/select_festival.html", {"memberships": memberships})


@login_required
def festival_create(request):
    if request.method == "POST":
        form = FestivalCreationForm(request.POST)
        if form.is_valid():
            nom = form.cleaned_data["nom"]
            slug = generate_unique_festival_slug(nom)
            try:
                festival = Festival.objects.create(nom=nom, slug=slug)
            except IntegrityError:
                # Race condition: another request grabbed this slug in the same instant.
                # Regenerate the slug to account for the newly-created row and retry.
                slug = generate_unique_festival_slug(nom)
                festival = Festival.objects.create(nom=nom, slug=slug)
            Membership.objects.create(user=request.user, festival=festival, role=Membership.ROLE_ORGANISATEUR)
            messages.success(request, f"Événement « {festival.nom} » créé avec succès.")
            return redirect("checkin:stats", festival_slug=festival.slug)
    else:
        form = FestivalCreationForm()

    return render(request, "checkin/festival_create.html", {"form": form})


@membership_required()
def register(request, festival_slug):
    edition = get_active_edition(request.festival)
    origins = Origin.objects.all() if edition else Origin.objects.none()
    counters = get_register_counters(edition, request.user) if edition else None
    next_edition = None if edition else get_next_edition(request.festival)
    return render(
        request,
        "checkin/register.html",
        {"edition": edition, "origins": origins, "counters": counters, "next_edition": next_edition},
    )


@require_POST
@membership_required()
def visit_create(request, festival_slug):
    edition = get_active_edition(request.festival)
    if edition is None:
        return JsonResponse({"error": "Aucune édition en cours."}, status=400)

    try:
        payload = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Requête invalide."}, status=400)

    origin_code = payload.get("origin_code")
    origin = Origin.objects.filter(code=origin_code).first()
    if origin is None:
        return JsonResponse({"error": "Origine inconnue."}, status=400)

    count = payload.get("count", 1)
    if not isinstance(count, int) or isinstance(count, bool) or count < 1 or count > 10:
        return JsonResponse({"error": "Nombre invalide."}, status=400)

    precision_libre = payload.get("precision_libre") or ""

    with transaction.atomic():
        visits = [
            Visit.objects.create(
                edition=edition,
                origin=origin,
                enregistre_par=request.user,
                precision_libre=precision_libre,
            )
            for _ in range(count)
        ]

    return JsonResponse(
        {
            "id": visits[0].id,
            "ids": [visit.id for visit in visits],
            "origin_nom": origin.nom,
            "counters": get_register_counters(edition, request.user),
        },
        status=201,
    )


@require_POST
@membership_required()
def visit_cancel(request, festival_slug, visit_id):
    visit = Visit.objects.filter(id=visit_id, edition__festival=request.festival).first()
    if visit is None:
        return JsonResponse({"error": "Visite introuvable."}, status=404)
    edition = visit.edition
    visit.delete()
    return JsonResponse({"deleted": True, "counters": get_register_counters(edition, request.user)})


@membership_required(roles=[Membership.ROLE_ORGANISATEUR])
def stats(request, festival_slug):
    editions = request.festival.editions.all()
    active_edition = get_active_edition(request.festival)

    edition_id = request.GET.get("edition")
    edition = editions.filter(id=edition_id).first() if edition_id else active_edition
    if edition is None:
        edition = editions.first()

    context = {
        "editions": editions,
        "selected_edition": edition,
        "pending_requests_count": count_pending_requests(request.festival),
    }
    if edition is not None:
        context["key_figures"] = get_key_figures(edition)
        context["comparison"] = get_comparison(edition)
        ranking = get_ranking(edition)
        max_count = max((row["nombre"] for row in ranking), default=0)
        for row in ranking:
            row["pourcentage"] = round((row["nombre"] / max_count) * 100) if max_count else 0
        context["ranking"] = ranking
        context["hourly_evolution"] = get_hourly_evolution(edition)
        context["is_current_edition"] = edition == active_edition

    return render(request, "checkin/stats.html", context)


@membership_required(roles=[Membership.ROLE_ORGANISATEUR])
def stats_data(request, festival_slug):
    edition_id = request.GET.get("edition")
    edition = request.festival.editions.filter(id=edition_id).first()
    if edition is None:
        return JsonResponse({"error": "Édition introuvable."}, status=404)

    return JsonResponse({
        "key_figures": get_key_figures(edition),
        "ranking": get_ranking(edition),
        "hourly_evolution": get_hourly_evolution(edition),
        "comparison": get_comparison(edition),
    })


EXPORT_DATASETS = {
    "origines": (["code", "origine", "type", "nombre", "part_pourcentage"], get_origin_export_rows),
    "heures": (["heure_locale", "nombre"], get_hour_export_rows),
}


@membership_required(roles=[Membership.ROLE_ORGANISATEUR])
def stats_export(request, festival_slug):
    edition_id = request.GET.get("edition", "")
    edition = None
    if edition_id.isdigit():
        edition = request.festival.editions.filter(id=int(edition_id)).first()
    if edition is None:
        return JsonResponse({"error": "Édition introuvable."}, status=404)

    dataset = request.GET.get("jeu", "origines")
    if dataset not in EXPORT_DATASETS:
        return HttpResponseBadRequest("Jeu de données inconnu.")
    header, build_rows = EXPORT_DATASETS[dataset]

    # UTF-8 avec BOM, séparateur « ; » et fin de ligne CRLF : s'ouvre directement dans Excel en français.
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response.write("\ufeff")
    writer = csv.writer(response, delimiter=";", lineterminator="\r\n")
    writer.writerow(header)
    writer.writerows(build_rows(edition))
    filename = f"{slugify(request.festival.slug)}_{slugify(edition.nom) or 'edition'}_{dataset}.csv"
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


@membership_required(roles=[Membership.ROLE_ORGANISATEUR])
def edition_list(request, festival_slug):
    editions = request.festival.editions.annotate(visit_count=Count("visits"))

    if request.method == "POST":
        form = EditionForm(request.POST)
        if form.is_valid():
            edition = form.save(commit=False)
            edition.festival = request.festival
            edition.save()
            messages.success(request, "Édition créée avec succès.")
            return redirect("checkin:edition_list", festival_slug=festival_slug)
    else:
        form = EditionForm()

    return render(request, "checkin/edition_list.html", {"editions": editions, "form": form})


@membership_required(roles=[Membership.ROLE_ORGANISATEUR])
def edition_update(request, festival_slug, edition_id):
    edition = get_object_or_404(Edition, id=edition_id, festival=request.festival)

    if request.method == "POST":
        form = EditionForm(request.POST, instance=edition)
        if form.is_valid():
            form.save()
            messages.success(request, "Édition modifiée.")
            return redirect("checkin:edition_list", festival_slug=festival_slug)
    else:
        form = EditionForm(instance=edition)

    return render(request, "checkin/edition_form.html", {"form": form, "edition": edition})


@require_POST
@membership_required(roles=[Membership.ROLE_ORGANISATEUR])
def edition_delete(request, festival_slug, edition_id):
    edition = get_object_or_404(Edition, id=edition_id, festival=request.festival)

    # Supprimer une édition supprimerait en cascade toutes ses visites : on refuse dès qu'il y en a une.
    with transaction.atomic():
        visit_count = edition.visits.count()
        if visit_count == 0:
            edition.delete()

    if visit_count:
        messages.error(
            request,
            f"Cette édition contient {visit_count} visite{'s' if visit_count > 1 else ''} : "
            "elle ne peut pas être supprimée.",
        )
    else:
        messages.success(request, "Édition supprimée.")
    return redirect("checkin:edition_list", festival_slug=festival_slug)


@membership_required(roles=[Membership.ROLE_ORGANISATEUR])
def volunteer_list(request, festival_slug):
    memberships = Membership.objects.filter(
        festival=request.festival, role=Membership.ROLE_BENEVOLE
    ).select_related("user")
    pending_requests = MembershipRequest.objects.filter(festival=request.festival).select_related("user")

    if request.method == "POST":
        form = VolunteerCreationForm(request.POST)
        if form.is_valid():
            user = User.objects.create_user(
                username=form.cleaned_data["username"],
                password=form.cleaned_data["password"],
            )
            Membership.objects.create(user=user, festival=request.festival, role=Membership.ROLE_BENEVOLE)
            messages.success(request, "Compte bénévole créé avec succès.")
            return redirect("checkin:volunteer_list", festival_slug=festival_slug)
    else:
        form = VolunteerCreationForm()

    volunteers = [
        {"membership": membership, "can_reset_password": can_reset_password(membership)}
        for membership in memberships
    ]

    return render(
        request,
        "checkin/volunteer_list.html",
        {"volunteers": volunteers, "pending_requests": pending_requests, "form": form},
    )


@membership_required(roles=[Membership.ROLE_ORGANISATEUR])
def volunteer_set_password(request, festival_slug, membership_id):
    membership = get_object_or_404(
        Membership.objects.select_related("user"),
        id=membership_id,
        festival=request.festival,
        role=Membership.ROLE_BENEVOLE,
    )
    volunteer_list_url = reverse("checkin:volunteer_list", kwargs={"festival_slug": festival_slug})

    if not can_reset_password(membership):
        messages.error(
            request,
            "Ce compte appartient aussi à d'autres événements : seul son propriétaire peut changer son mot de passe.",
        )
        return redirect(volunteer_list_url)

    if request.method == "POST":
        form = VolunteerPasswordForm(request.POST, user=membership.user)
        if form.is_valid():
            membership.user.set_password(form.cleaned_data["password"])
            membership.user.save()
            messages.success(request, f"Mot de passe de {membership.user.username} modifié.")
            return redirect(volunteer_list_url)
    else:
        form = VolunteerPasswordForm(user=membership.user)

    return render(
        request,
        "checkin/volunteer_password.html",
        {"form": form, "volunteer": membership.user},
    )


@require_POST
@membership_required(roles=[Membership.ROLE_ORGANISATEUR])
def volunteer_remove(request, festival_slug, membership_id):
    membership = Membership.objects.filter(
        id=membership_id, festival=request.festival, role=Membership.ROLE_BENEVOLE
    ).first()
    if membership is not None:
        membership.delete()
        messages.success(request, "Accès du bénévole retiré.")
    return redirect("checkin:volunteer_list", festival_slug=festival_slug)


@login_required
def festival_search(request):
    query = request.GET.get("q", "").strip()
    results = []
    if query:
        member_festival_ids = Membership.objects.filter(user=request.user).values_list("festival_id", flat=True)
        pending_festival_ids = set(
            MembershipRequest.objects.filter(user=request.user).values_list("festival_id", flat=True)
        )
        normalized_query = normalize_for_search(query)
        # Le filtre se fait en Python : SQLite ne sait pas ignorer les accents, et le nombre
        # de festivals reste faible.
        festivals = Festival.objects.exclude(id__in=member_festival_ids)
        results = [
            {"festival": festival, "pending": festival.id in pending_festival_ids}
            for festival in festivals
            if normalized_query in normalize_for_search(festival.nom)
        ]

    context = {"query": query, "results": results}
    return render(request, "checkin/festival_search.html", context)


@require_POST
@login_required
def membership_request_create(request, festival_slug):
    festival = get_object_or_404(Festival, slug=festival_slug)

    if Membership.objects.filter(user=request.user, festival=festival).exists():
        messages.error(request, "Vous êtes déjà membre de cet événement.")
    elif MembershipRequest.objects.filter(user=request.user, festival=festival).exists():
        messages.info(request, "Votre demande est déjà en attente.")
    else:
        try:
            MembershipRequest.objects.create(user=request.user, festival=festival)
            messages.success(request, "Demande envoyée. L'organisateur doit encore la valider.")
        except IntegrityError:
            messages.info(request, "Votre demande est déjà en attente.")

    query = request.POST.get("q", "")
    return redirect(f"{reverse('checkin:festival_search')}?{urlencode({'q': query})}")


@require_POST
@membership_required(roles=[Membership.ROLE_ORGANISATEUR])
def membership_request_accept(request, festival_slug, request_id):
    membership_request = MembershipRequest.objects.filter(id=request_id, festival=request.festival).first()
    if membership_request is not None:
        try:
            Membership.objects.create(
                user=membership_request.user, festival=request.festival, role=Membership.ROLE_BENEVOLE
            )
        except IntegrityError:
            # Race condition: someone else already accepted this request concurrently.
            # The end state is the same (user is a member), so we proceed to clean up and show success.
            pass
        membership_request.delete()
        messages.success(request, "Demande acceptée.")
    return redirect("checkin:volunteer_list", festival_slug=festival_slug)


@require_POST
@membership_required(roles=[Membership.ROLE_ORGANISATEUR])
def membership_request_reject(request, festival_slug, request_id):
    membership_request = MembershipRequest.objects.filter(id=request_id, festival=request.festival).first()
    if membership_request is not None:
        membership_request.delete()
        messages.success(request, "Demande refusée.")
    return redirect("checkin:volunteer_list", festival_slug=festival_slug)
