import datetime

import pytest
from django.urls import reverse
from django.utils import timezone

from checkin.models import Edition, Festival, Membership, MembershipRequest
from checkin.selectors import count_pending_requests, get_next_edition


def _festival_with_user(django_user_model, role, username="alice"):
    festival = Festival.objects.create(nom="Festival A", slug="festival-a")
    user = django_user_model.objects.create_user(username=username, password="pass12345")
    Membership.objects.create(user=user, festival=festival, role=role)
    return festival, user


def _edition(festival, start_offset, end_offset, nom="Édition"):
    today = timezone.localdate()
    return Edition.objects.create(
        festival=festival,
        nom=nom,
        date_debut=today + datetime.timedelta(days=start_offset),
        date_fin=today + datetime.timedelta(days=end_offset),
    )


# --- Tâche 1 : statut d'édition -------------------------------------------------


@pytest.mark.django_db
def test_edition_statut_covers_the_three_cases():
    festival = Festival.objects.create(nom="Festival A", slug="festival-a")

    assert _edition(festival, -1, 1).statut == "en_cours"
    assert _edition(festival, 1, 3).statut == "a_venir"
    assert _edition(festival, -5, -2).statut == "terminee"


@pytest.mark.django_db
def test_edition_list_shows_a_status_badge_per_edition(client, django_user_model):
    festival, _ = _festival_with_user(django_user_model, Membership.ROLE_ORGANISATEUR)
    _edition(festival, -1, 1, nom="Actuelle")
    _edition(festival, 10, 12, nom="Prochaine")
    _edition(festival, -30, -28, nom="Ancienne")
    client.login(username="alice", password="pass12345")

    content = client.get(reverse("checkin:edition_list", kwargs={"festival_slug": festival.slug})).content.decode()

    assert 'badge badge--en_cours">En cours' in content
    assert 'badge badge--a_venir">À venir' in content
    assert 'badge badge--terminee">Terminée' in content


# --- Tâche 2 : états vides avec action ------------------------------------------


@pytest.mark.django_db
def test_get_next_edition_returns_the_closest_upcoming_edition():
    festival = Festival.objects.create(nom="Festival A", slug="festival-a")
    _edition(festival, -5, -3, nom="Passée")
    far = _edition(festival, 30, 32, nom="Lointaine")
    near = _edition(festival, 5, 7, nom="Proche")

    assert get_next_edition(festival) == near
    near.delete()
    assert get_next_edition(festival) == far
    far.delete()
    assert get_next_edition(festival) is None


@pytest.mark.django_db
def test_stats_without_edition_offers_to_create_one(client, django_user_model):
    festival, _ = _festival_with_user(django_user_model, Membership.ROLE_ORGANISATEUR)
    client.login(username="alice", password="pass12345")

    content = client.get(reverse("checkin:stats", kwargs={"festival_slug": festival.slug})).content.decode()

    assert "Créer une édition" in content
    assert f'href="{reverse("checkin:edition_list", kwargs={"festival_slug": festival.slug})}"' in content


@pytest.mark.django_db
def test_register_without_edition_offers_organisateur_to_manage_editions(client, django_user_model):
    festival, _ = _festival_with_user(django_user_model, Membership.ROLE_ORGANISATEUR)
    client.login(username="alice", password="pass12345")

    content = client.get(reverse("checkin:register", kwargs={"festival_slug": festival.slug})).content.decode()

    assert "Aucune édition en cours" in content
    assert "Gérer les éditions" in content


@pytest.mark.django_db
def test_register_without_edition_tells_benevole_to_warn_an_organisateur(client, django_user_model):
    festival, _ = _festival_with_user(django_user_model, Membership.ROLE_BENEVOLE)
    client.login(username="alice", password="pass12345")

    content = client.get(reverse("checkin:register", kwargs={"festival_slug": festival.slug})).content.decode()

    assert "Prévenez un organisateur" in content
    assert "Gérer les éditions" not in content


@pytest.mark.django_db
def test_register_without_active_edition_mentions_the_next_one(client, django_user_model):
    festival, _ = _festival_with_user(django_user_model, Membership.ROLE_BENEVOLE)
    upcoming = _edition(festival, 10, 12, nom="Édition de printemps")
    client.login(username="alice", password="pass12345")

    content = client.get(reverse("checkin:register", kwargs={"festival_slug": festival.slug})).content.decode()

    assert "Édition de printemps" in content
    assert "commence le" in content
    assert upcoming.date_debut.strftime("%Y") in content


# --- Tâche 3 : demandes en attente visibles -------------------------------------


@pytest.mark.django_db
def test_count_pending_requests_only_counts_the_given_festival(django_user_model):
    festival_a = Festival.objects.create(nom="Festival A", slug="festival-a")
    festival_b = Festival.objects.create(nom="Festival B", slug="festival-b")
    for index in range(2):
        user = django_user_model.objects.create_user(username=f"u{index}", password="pass12345")
        MembershipRequest.objects.create(user=user, festival=festival_a)
    other = django_user_model.objects.create_user(username="autre", password="pass12345")
    MembershipRequest.objects.create(user=other, festival=festival_b)

    assert count_pending_requests(festival_a) == 2
    assert count_pending_requests(festival_b) == 1


@pytest.mark.django_db
def test_stats_shows_a_badge_with_the_number_of_pending_requests(client, django_user_model):
    festival, _ = _festival_with_user(django_user_model, Membership.ROLE_ORGANISATEUR)
    _edition(festival, -1, 1)
    for index in range(2):
        user = django_user_model.objects.create_user(username=f"u{index}", password="pass12345")
        MembershipRequest.objects.create(user=user, festival=festival)
    client.login(username="alice", password="pass12345")

    content = client.get(reverse("checkin:stats", kwargs={"festival_slug": festival.slug})).content.decode()

    assert '<span class="hub-badge">2</span>' in content


@pytest.mark.django_db
def test_stats_shows_no_badge_without_pending_requests(client, django_user_model):
    festival, _ = _festival_with_user(django_user_model, Membership.ROLE_ORGANISATEUR)
    _edition(festival, -1, 1)
    client.login(username="alice", password="pass12345")

    content = client.get(reverse("checkin:stats", kwargs={"festival_slug": festival.slug})).content.decode()

    assert "hub-badge" not in content


@pytest.mark.django_db
def test_festival_list_mentions_pending_requests_for_organisateur_only(client, django_user_model):
    festival, alice = _festival_with_user(django_user_model, Membership.ROLE_ORGANISATEUR)
    other_festival = Festival.objects.create(nom="Festival B", slug="festival-b")
    Membership.objects.create(user=alice, festival=other_festival, role=Membership.ROLE_BENEVOLE)
    requester = django_user_model.objects.create_user(username="bob", password="pass12345")
    MembershipRequest.objects.create(user=requester, festival=festival)
    MembershipRequest.objects.create(user=django_user_model.objects.create_user(username="carl", password="pass12345"), festival=other_festival)
    client.login(username="alice", password="pass12345")

    content = client.get(reverse("checkin:select_festival")).content.decode()

    assert "1 demande en attente" in content
    assert content.count("en attente") == 1  # rien pour le festival où elle est bénévole


# --- Tâche 4 : confirmation de retrait et hiérarchie des boutons ----------------


@pytest.mark.django_db
def test_volunteer_removal_form_asks_for_confirmation(client, django_user_model):
    festival, _ = _festival_with_user(django_user_model, Membership.ROLE_ORGANISATEUR)
    bob = django_user_model.objects.create_user(username="bob", password="pass12345")
    Membership.objects.create(user=bob, festival=festival, role=Membership.ROLE_BENEVOLE)
    client.login(username="alice", password="pass12345")

    content = client.get(reverse("checkin:volunteer_list", kwargs={"festival_slug": festival.slug})).content.decode()

    assert 'onsubmit="return confirm(' in content
    assert "Retirer l" in content and "bob" in content


@pytest.mark.django_db
def test_join_button_is_secondary_on_festival_list(client, django_user_model):
    _festival_with_user(django_user_model, Membership.ROLE_ORGANISATEUR)
    client.login(username="alice", password="pass12345")

    # Un seul festival : on force la liste.
    content = client.get(reverse("checkin:select_festival") + "?all=1").content.decode()

    assert 'class="action-button action-button--secondary">Rejoindre un événement' in content
