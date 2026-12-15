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
