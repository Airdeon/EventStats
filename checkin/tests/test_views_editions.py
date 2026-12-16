import datetime

import pytest
from django.urls import reverse

from checkin.models import Edition, Festival, Membership


@pytest.mark.django_db
def test_edition_list_denies_access_for_benevole(client, django_user_model):
    festival = Festival.objects.create(nom="Festival A", slug="festival-a")
    user = django_user_model.objects.create_user(username="alice", password="pass12345")
    Membership.objects.create(user=user, festival=festival, role=Membership.ROLE_BENEVOLE)
    client.login(username="alice", password="pass12345")

    response = client.get(reverse("checkin:edition_list", kwargs={"festival_slug": festival.slug}))

    assert response.status_code == 302


@pytest.mark.django_db
def test_edition_list_shows_existing_editions(client, django_user_model):
    festival = Festival.objects.create(nom="Festival A", slug="festival-a")
    today = datetime.date.today()
    Edition.objects.create(festival=festival, nom="Édition 2026", date_debut=today, date_fin=today)
    user = django_user_model.objects.create_user(username="alice", password="pass12345")
    Membership.objects.create(user=user, festival=festival, role=Membership.ROLE_ORGANISATEUR)
    client.login(username="alice", password="pass12345")

    response = client.get(reverse("checkin:edition_list", kwargs={"festival_slug": festival.slug}))

    assert response.status_code == 200
    assert "Édition 2026" in response.content.decode()


@pytest.mark.django_db
def test_edition_list_creates_a_new_edition(client, django_user_model):
    festival = Festival.objects.create(nom="Festival A", slug="festival-a")
    user = django_user_model.objects.create_user(username="alice", password="pass12345")
    Membership.objects.create(user=user, festival=festival, role=Membership.ROLE_ORGANISATEUR)
    client.login(username="alice", password="pass12345")

    response = client.post(
        reverse("checkin:edition_list", kwargs={"festival_slug": festival.slug}),
        {"nom": "Édition 2027", "date_debut": "2027-06-19", "date_fin": "2027-06-21"},
    )

    assert response.status_code == 302
    edition = Edition.objects.get(nom="Édition 2027")
    assert edition.festival == festival


@pytest.mark.django_db
def test_edition_list_rejects_end_date_before_start_date(client, django_user_model):
    festival = Festival.objects.create(nom="Festival A", slug="festival-a")
    user = django_user_model.objects.create_user(username="alice", password="pass12345")
    Membership.objects.create(user=user, festival=festival, role=Membership.ROLE_ORGANISATEUR)
    client.login(username="alice", password="pass12345")

    response = client.post(
        reverse("checkin:edition_list", kwargs={"festival_slug": festival.slug}),
        {"nom": "Édition invalide", "date_debut": "2027-06-21", "date_fin": "2027-06-19"},
    )

    assert response.status_code == 200
    assert not Edition.objects.filter(nom="Édition invalide").exists()


@pytest.mark.django_db
def test_edition_list_shows_back_link_to_stats(client, django_user_model):
    festival = Festival.objects.create(nom="Festival A", slug="festival-a")
    user = django_user_model.objects.create_user(username="alice", password="pass12345")
    Membership.objects.create(user=user, festival=festival, role=Membership.ROLE_ORGANISATEUR)
    client.login(username="alice", password="pass12345")

    response = client.get(reverse("checkin:edition_list", kwargs={"festival_slug": festival.slug}))

    assert response.status_code == 200
    assert reverse("checkin:stats", kwargs={"festival_slug": festival.slug}) in response.content.decode()


@pytest.mark.django_db
def test_edition_list_shows_french_labels_and_empty_message(client, django_user_model):
    festival = Festival.objects.create(nom="Festival A", slug="festival-a")
    user = django_user_model.objects.create_user(username="alice", password="pass12345")
    Membership.objects.create(user=user, festival=festival, role=Membership.ROLE_ORGANISATEUR)
    client.login(username="alice", password="pass12345")

    response = client.get(reverse("checkin:edition_list", kwargs={"festival_slug": festival.slug}))

    content = response.content.decode()
    assert "Date de début" in content
    assert "Date de fin" in content
    assert "Aucune édition pour le moment." in content


@pytest.mark.django_db
def test_volunteer_list_shows_french_labels_and_empty_messages(client, django_user_model):
    festival = Festival.objects.create(nom="Festival A", slug="festival-a")
    user = django_user_model.objects.create_user(username="alice", password="pass12345")
    Membership.objects.create(user=user, festival=festival, role=Membership.ROLE_ORGANISATEUR)
    client.login(username="alice", password="pass12345")

    response = client.get(reverse("checkin:volunteer_list", kwargs={"festival_slug": festival.slug}))

    content = response.content.decode()
    assert "Nom d&#x27;utilisateur" in content or "Nom d'utilisateur" in content
    assert "Mot de passe" in content
    assert "Aucun bénévole pour le moment." in content
    assert "Aucune demande en attente." in content
    assert "Username" not in content and "Password" not in content


@pytest.mark.django_db
def test_theme_toggle_has_accented_accessible_label(client, django_user_model):
    django_user_model.objects.create_user(username="alice", password="pass12345")
    client.login(username="alice", password="pass12345")

    response = client.get(reverse("checkin:festival_create"))

    assert 'aria-label="Changer de thème"' in response.content.decode()


# --- Modification et suppression d'une édition ----------------------------------


def _organisateur_with_edition(client, django_user_model, festival_slug="festival-a"):
    from django.utils import timezone

    festival = Festival.objects.create(nom=f"Festival {festival_slug}", slug=festival_slug)
    user = django_user_model.objects.create_user(username=f"orga-{festival_slug}", password="pass12345")
    Membership.objects.create(user=user, festival=festival, role=Membership.ROLE_ORGANISATEUR)
    today = timezone.localdate()
    edition = Edition.objects.create(festival=festival, nom="Édition 2026", date_debut=today, date_fin=today)
    client.login(username=f"orga-{festival_slug}", password="pass12345")
    return festival, edition


def _edit_url(festival, edition):
    return reverse("checkin:edition_update", kwargs={"festival_slug": festival.slug, "edition_id": edition.id})


def _delete_url(festival, edition):
    return reverse("checkin:edition_delete", kwargs={"festival_slug": festival.slug, "edition_id": edition.id})


@pytest.mark.django_db
def test_edition_update_page_is_prefilled(client, django_user_model):
    festival, edition = _organisateur_with_edition(client, django_user_model)

    response = client.get(_edit_url(festival, edition))

    assert response.status_code == 200
    assert 'value="Édition 2026"' in response.content.decode()


@pytest.mark.django_db
def test_edition_update_saves_changes(client, django_user_model):
    festival, edition = _organisateur_with_edition(client, django_user_model)

    response = client.post(
        _edit_url(festival, edition),
        {"nom": "Édition corrigée", "date_debut": "2026-12-01", "date_fin": "2026-12-03"},
    )

    assert response.status_code == 302
    assert response.url == reverse("checkin:edition_list", kwargs={"festival_slug": festival.slug})
    edition.refresh_from_db()
    assert edition.nom == "Édition corrigée"
    assert str(edition.date_fin) == "2026-12-03"


@pytest.mark.django_db
def test_edition_update_rejects_end_date_before_start_date(client, django_user_model):
    festival, edition = _organisateur_with_edition(client, django_user_model)

    response = client.post(
        _edit_url(festival, edition),
        {"nom": "Édition corrigée", "date_debut": "2026-12-05", "date_fin": "2026-12-03"},
    )

    assert response.status_code == 200
    edition.refresh_from_db()
    assert edition.nom == "Édition 2026"


@pytest.mark.django_db
def test_edition_update_and_delete_deny_access_for_benevole(client, django_user_model):
    festival, edition = _organisateur_with_edition(client, django_user_model)
    client.logout()
    bob = django_user_model.objects.create_user(username="bob", password="pass12345")
    Membership.objects.create(user=bob, festival=festival, role=Membership.ROLE_BENEVOLE)
    client.login(username="bob", password="pass12345")

    assert client.get(_edit_url(festival, edition)).status_code == 302
    assert client.post(_delete_url(festival, edition)).status_code == 302
    assert Edition.objects.filter(id=edition.id).exists()


@pytest.mark.django_db
def test_edition_of_another_festival_returns_404(client, django_user_model):
    festival_a, _ = _organisateur_with_edition(client, django_user_model, festival_slug="festival-a")
    client.logout()
    festival_b, edition_b = _organisateur_with_edition(client, django_user_model, festival_slug="festival-b")
    client.logout()
    client.login(username="orga-festival-a", password="pass12345")

    # L'organisateur de A vise l'édition de B via l'URL de A.
    wrong_edit = reverse("checkin:edition_update", kwargs={"festival_slug": festival_a.slug, "edition_id": edition_b.id})
    wrong_delete = reverse("checkin:edition_delete", kwargs={"festival_slug": festival_a.slug, "edition_id": edition_b.id})

    assert client.get(wrong_edit).status_code == 404
    assert client.post(wrong_delete).status_code == 404
    assert Edition.objects.filter(id=edition_b.id).exists()


@pytest.mark.django_db
def test_edition_delete_refuses_when_the_edition_has_visits(client, django_user_model):
    from checkin.models import Origin, Visit

    festival, edition = _organisateur_with_edition(client, django_user_model)
    user = django_user_model.objects.get(username="orga-festival-a")
    for _ in range(3):
        Visit.objects.create(edition=edition, origin=Origin.objects.get(code="75"), enregistre_par=user)

    response = client.post(_delete_url(festival, edition), follow=True)

    assert Edition.objects.filter(id=edition.id).exists()
    assert Visit.objects.filter(edition=edition).count() == 3
    assert "3 visites" in response.content.decode()


@pytest.mark.django_db
def test_edition_delete_removes_an_empty_edition(client, django_user_model):
    festival, edition = _organisateur_with_edition(client, django_user_model)

    response = client.post(_delete_url(festival, edition))

    assert response.status_code == 302
    assert response.url == reverse("checkin:edition_list", kwargs={"festival_slug": festival.slug})
    assert not Edition.objects.filter(id=edition.id).exists()


@pytest.mark.django_db
def test_edition_delete_rejects_get(client, django_user_model):
    festival, edition = _organisateur_with_edition(client, django_user_model)

    response = client.get(_delete_url(festival, edition))

    assert response.status_code == 405
    assert Edition.objects.filter(id=edition.id).exists()


@pytest.mark.django_db
def test_edition_list_offers_edit_and_delete_only_when_empty(client, django_user_model):
    from django.utils import timezone

    from checkin.models import Origin, Visit

    festival, edition = _organisateur_with_edition(client, django_user_model)
    user = django_user_model.objects.get(username="orga-festival-a")
    today = timezone.localdate()
    used = Edition.objects.create(festival=festival, nom="Utilisée", date_debut=today, date_fin=today)
    Visit.objects.create(edition=used, origin=Origin.objects.get(code="75"), enregistre_par=user)

    content = client.get(reverse("checkin:edition_list", kwargs={"festival_slug": festival.slug})).content.decode()

    assert _edit_url(festival, edition) in content and _edit_url(festival, used) in content
    assert _delete_url(festival, edition) in content
    assert _delete_url(festival, used) not in content


@pytest.mark.django_db
def test_edition_update_page_prefills_dates_in_html5_format(client, django_user_model):
    # Un champ <input type="date"> n'accepte que AAAA-MM-JJ : sinon il s'affiche vide.
    festival, edition = _organisateur_with_edition(client, django_user_model)
    edition.date_debut = datetime.date(2026, 12, 1)
    edition.date_fin = datetime.date(2026, 12, 3)
    edition.save()

    content = client.get(_edit_url(festival, edition)).content.decode()

    assert 'value="2026-12-01"' in content
    assert 'value="2026-12-03"' in content


@pytest.mark.django_db
def test_edition_dates_use_lowercase_abbreviated_months(client, django_user_model):
    festival = Festival.objects.create(nom="Festival A", slug="festival-a")
    Edition.objects.create(
        festival=festival, nom="Édition 2026", date_debut=datetime.date(2026, 12, 14), date_fin=datetime.date(2026, 12, 16)
    )
    user = django_user_model.objects.create_user(username="alice", password="pass12345")
    Membership.objects.create(user=user, festival=festival, role=Membership.ROLE_ORGANISATEUR)
    client.login(username="alice", password="pass12345")

    html = client.get(reverse("checkin:edition_list", kwargs={"festival_slug": festival.slug})).content.decode()

    assert "14 déc. 2026" in html
    assert "Déc" not in html
