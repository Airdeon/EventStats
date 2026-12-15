import datetime

import pytest
from django.urls import reverse

from checkin.models import Edition, Festival, Membership, Origin, Visit


@pytest.mark.django_db
def test_stats_data_returns_json_for_organisateur(client, django_user_model):
    festival = Festival.objects.create(nom="Festival A", slug="festival-a")
    today = datetime.date.today()
    edition = Edition.objects.create(festival=festival, nom="Édition 2026", date_debut=today, date_fin=today)
    origin = Origin.objects.get(code="75")
    user = django_user_model.objects.create_user(username="alice", password="pass12345")
    Membership.objects.create(user=user, festival=festival, role=Membership.ROLE_ORGANISATEUR)
    Visit.objects.create(edition=edition, origin=origin, enregistre_par=user)
    client.login(username="alice", password="pass12345")

    response = client.get(
        reverse("checkin:stats_data", kwargs={"festival_slug": festival.slug}),
        {"edition": edition.id},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["key_figures"]["total_visiteurs"] == 1
    assert data["ranking"][0]["origin__code"] == "75"


@pytest.mark.django_db
def test_stats_data_denies_access_for_benevole(client, django_user_model):
    festival = Festival.objects.create(nom="Festival A", slug="festival-a")
    today = datetime.date.today()
    edition = Edition.objects.create(festival=festival, nom="Édition 2026", date_debut=today, date_fin=today)
    user = django_user_model.objects.create_user(username="alice", password="pass12345")
    Membership.objects.create(user=user, festival=festival, role=Membership.ROLE_BENEVOLE)
    client.login(username="alice", password="pass12345")

    response = client.get(
        reverse("checkin:stats_data", kwargs={"festival_slug": festival.slug}),
        {"edition": edition.id},
    )

    assert response.status_code == 302


@pytest.mark.django_db
def test_stats_data_returns_404_for_edition_of_another_festival(client, django_user_model):
    festival_a = Festival.objects.create(nom="Festival A", slug="festival-a")
    festival_b = Festival.objects.create(nom="Festival B", slug="festival-b")
    today = datetime.date.today()
    edition_b = Edition.objects.create(festival=festival_b, nom="Édition 2026", date_debut=today, date_fin=today)
    user = django_user_model.objects.create_user(username="alice", password="pass12345")
    Membership.objects.create(user=user, festival=festival_a, role=Membership.ROLE_ORGANISATEUR)
    client.login(username="alice", password="pass12345")

    response = client.get(
        reverse("checkin:stats_data", kwargs={"festival_slug": festival_a.slug}),
        {"edition": edition_b.id},
    )

    assert response.status_code == 404


@pytest.mark.django_db
def test_stats_data_exposes_the_comparison(client, django_user_model):
    festival = Festival.objects.create(nom="Festival A", slug="festival-a")
    user = django_user_model.objects.create_user(username="alice", password="pass12345")
    Membership.objects.create(user=user, festival=festival, role=Membership.ROLE_ORGANISATEUR)
    paris = Origin.objects.get(code="75")
    previous = Edition.objects.create(
        festival=festival, nom="2025", date_debut=datetime.date(2025, 6, 1), date_fin=datetime.date(2025, 6, 2)
    )
    current = Edition.objects.create(
        festival=festival, nom="2026", date_debut=datetime.date(2026, 6, 1), date_fin=datetime.date(2026, 6, 2)
    )
    for _ in range(4):
        Visit.objects.create(edition=previous, origin=paris, enregistre_par=user)
    Visit.objects.create(edition=current, origin=paris, enregistre_par=user)
    client.login(username="alice", password="pass12345")

    data = client.get(
        reverse("checkin:stats_data", kwargs={"festival_slug": festival.slug}), {"edition": current.id}
    ).json()

    assert data["comparison"]["previous_total"] == 4
    assert data["comparison"]["difference"] == -3
