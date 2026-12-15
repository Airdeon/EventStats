import csv
import datetime
import io

import pytest
from django.urls import reverse
from django.utils import timezone

from checkin.models import Edition, Festival, Membership, Origin, Visit


def _setup(client, django_user_model, role=Membership.ROLE_ORGANISATEUR):
    festival = Festival.objects.create(nom="Festival A", slug="festival-a")
    user = django_user_model.objects.create_user(username="alice", password="pass12345")
    Membership.objects.create(user=user, festival=festival, role=role)
    edition = Edition.objects.create(
        festival=festival, nom="Édition 2026", date_debut=datetime.date(2026, 6, 1), date_fin=datetime.date(2026, 6, 3)
    )
    client.login(username="alice", password="pass12345")
    return festival, user, edition


def _url(festival):
    return reverse("checkin:stats_export", kwargs={"festival_slug": festival.slug})


def _rows(response):
    text = response.content.decode("utf-8-sig")
    return list(csv.reader(io.StringIO(text), delimiter=";"))


def _visit(edition, user, code, when=None):
    visit = Visit.objects.create(edition=edition, origin=Origin.objects.get(code=code), enregistre_par=user)
    if when:
        Visit.objects.filter(pk=visit.pk).update(horodatage=when)
    return visit


@pytest.mark.django_db
def test_export_origins_lists_ranking_with_percentages(client, django_user_model):
    festival, user, edition = _setup(client, django_user_model)
    for _ in range(3):
        _visit(edition, user, "75")
    _visit(edition, user, "BE")

    response = client.get(_url(festival), {"edition": edition.id})

    assert response.status_code == 200
    rows = _rows(response)
    assert rows[0] == ["code", "origine", "type", "nombre", "part_pourcentage"]
    assert rows[1][:2] == ["75", "Paris"] and rows[1][3] == "3" and rows[1][4] == "75,0"
    assert rows[2][:2] == ["BE", "Belgique"] and rows[2][3] == "1" and rows[2][4] == "25,0"
    assert len(rows) == 3


@pytest.mark.django_db
def test_export_uses_excel_friendly_format_and_filename(client, django_user_model):
    festival, user, edition = _setup(client, django_user_model)
    _visit(edition, user, "75")

    response = client.get(_url(festival), {"edition": edition.id})

    assert response["Content-Type"].startswith("text/csv")
    assert "charset=utf-8" in response["Content-Type"].lower()
    assert response.content.startswith("﻿".encode("utf-8"))
    assert b";" in response.content and b"\r\n" in response.content
    assert response["Content-Disposition"] == 'attachment; filename="festival-a_edition-2026_origines.csv"'


@pytest.mark.django_db
def test_export_hours_groups_visits_by_local_hour(client, django_user_model):
    festival, user, edition = _setup(client, django_user_model)
    first = timezone.make_aware(datetime.datetime(2026, 6, 1, 10, 15))
    second = timezone.make_aware(datetime.datetime(2026, 6, 1, 10, 45))
    third = timezone.make_aware(datetime.datetime(2026, 6, 1, 14, 5))
    _visit(edition, user, "75", first)
    _visit(edition, user, "75", second)
    _visit(edition, user, "69", third)

    response = client.get(_url(festival), {"edition": edition.id, "jeu": "heures"})

    rows = _rows(response)
    assert rows == [["heure_locale", "nombre"], ["2026-06-01 10:00", "2"], ["2026-06-01 14:00", "1"]]
    assert response["Content-Disposition"].endswith('_heures.csv"')


@pytest.mark.django_db
def test_export_without_visits_returns_only_the_header(client, django_user_model):
    festival, _, edition = _setup(client, django_user_model)

    rows = _rows(client.get(_url(festival), {"edition": edition.id}))

    assert rows == [["code", "origine", "type", "nombre", "part_pourcentage"]]


@pytest.mark.django_db
def test_export_denies_access_for_benevole(client, django_user_model):
    festival, _, edition = _setup(client, django_user_model, role=Membership.ROLE_BENEVOLE)

    response = client.get(_url(festival), {"edition": edition.id})

    assert response.status_code == 302


@pytest.mark.django_db
def test_export_requires_login(client):
    festival = Festival.objects.create(nom="Festival A", slug="festival-a")

    assert client.get(_url(festival)).status_code == 302


@pytest.mark.django_db
def test_export_returns_404_for_edition_of_another_festival_or_missing_parameter(client, django_user_model):
    festival, _, edition = _setup(client, django_user_model)
    other = Festival.objects.create(nom="Festival B", slug="festival-b")
    other_edition = Edition.objects.create(
        festival=other, nom="B", date_debut=datetime.date(2026, 6, 1), date_fin=datetime.date(2026, 6, 2)
    )

    assert client.get(_url(festival), {"edition": other_edition.id}).status_code == 404
    assert client.get(_url(festival)).status_code == 404
    assert client.get(_url(festival), {"edition": "abc"}).status_code == 404


@pytest.mark.django_db
def test_export_rejects_unknown_dataset(client, django_user_model):
    festival, _, edition = _setup(client, django_user_model)

    response = client.get(_url(festival), {"edition": edition.id, "jeu": "secrets"})

    assert response.status_code == 400


@pytest.mark.django_db
def test_stats_page_links_to_both_exports(client, django_user_model):
    festival, user, edition = _setup(client, django_user_model)
    _visit(edition, user, "75")

    content = client.get(reverse("checkin:stats", kwargs={"festival_slug": festival.slug}), {"edition": edition.id}).content.decode()

    assert f"{_url(festival)}?edition={edition.id}&amp;jeu=origines" in content or f"{_url(festival)}?edition={edition.id}&jeu=origines" in content
    assert "jeu=heures" in content
