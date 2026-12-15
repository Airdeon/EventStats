import datetime

import pytest

from checkin.models import Edition, Festival
from checkin.selectors import generate_unique_festival_slug, get_active_edition


@pytest.mark.django_db
def test_get_active_edition_returns_edition_within_dates():
    festival = Festival.objects.create(nom="Festival A", slug="festival-a")
    today = datetime.date.today()
    edition = Edition.objects.create(festival=festival, nom="2026", date_debut=today, date_fin=today)

    assert get_active_edition(festival) == edition


@pytest.mark.django_db
def test_get_active_edition_returns_none_when_no_active_edition():
    festival = Festival.objects.create(nom="Festival A", slug="festival-a")
    today = datetime.date.today()
    Edition.objects.create(
        festival=festival, nom="2025",
        date_debut=today - datetime.timedelta(days=10),
        date_fin=today - datetime.timedelta(days=8),
    )

    assert get_active_edition(festival) is None


@pytest.mark.django_db
def test_get_active_edition_ignores_other_festivals():
    festival_a = Festival.objects.create(nom="Festival A", slug="festival-a")
    festival_b = Festival.objects.create(nom="Festival B", slug="festival-b")
    today = datetime.date.today()
    Edition.objects.create(festival=festival_b, nom="2026", date_debut=today, date_fin=today)

    assert get_active_edition(festival_a) is None


@pytest.mark.django_db
def test_generate_unique_festival_slug_from_name():
    slug = generate_unique_festival_slug("Festival Photo de Tignecourt")
    assert slug == "festival-photo-de-tignecourt"


@pytest.mark.django_db
def test_generate_unique_festival_slug_adds_suffix_on_collision():
    Festival.objects.create(nom="Festival A", slug="festival-a")
    slug = generate_unique_festival_slug("Festival A")
    assert slug == "festival-a-2"


@pytest.mark.django_db
def test_generate_unique_festival_slug_increments_suffix_further():
    Festival.objects.create(nom="Festival A", slug="festival-a")
    Festival.objects.create(nom="Festival A bis", slug="festival-a-2")
    slug = generate_unique_festival_slug("Festival A")
    assert slug == "festival-a-3"


def test_normalize_for_search_ignores_accents_and_case():
    from checkin.selectors import normalize_for_search

    assert normalize_for_search("Tignécourt") == "tignecourt"
    assert normalize_for_search("ÉTÉ à Saint-Étienne") == "ete a saint-etienne"
    assert normalize_for_search("Œuvre") == normalize_for_search("œuvre")


def _make_visit(edition, user, origin_code="75", days_ago=0):
    import datetime as dt

    from django.utils import timezone

    from checkin.models import Origin, Visit

    visit = Visit.objects.create(edition=edition, origin=Origin.objects.get(code=origin_code), enregistre_par=user)
    if days_ago:
        Visit.objects.filter(pk=visit.pk).update(horodatage=timezone.now() - dt.timedelta(days=days_ago))
    return visit


@pytest.mark.django_db
def test_get_register_counters_counts_only_today_for_the_given_edition(django_user_model):
    from django.utils import timezone

    from checkin.selectors import get_register_counters

    festival = Festival.objects.create(nom="Festival A", slug="festival-a")
    today = timezone.localdate()
    edition = Edition.objects.create(festival=festival, nom="2026", date_debut=today, date_fin=today)
    other_edition = Edition.objects.create(festival=festival, nom="2025", date_debut=today, date_fin=today)
    alice = django_user_model.objects.create_user(username="alice", password="pass12345")
    bob = django_user_model.objects.create_user(username="bob", password="pass12345")

    _make_visit(edition, alice)
    _make_visit(edition, alice)
    _make_visit(edition, bob)
    _make_visit(edition, alice, days_ago=1)  # hier : ignoré
    _make_visit(other_edition, alice)  # autre édition : ignorée

    assert get_register_counters(edition, alice) == {"today_total": 3, "my_total": 2}
    assert get_register_counters(edition, bob) == {"today_total": 3, "my_total": 1}


@pytest.mark.django_db
def test_get_register_counters_returns_zeros_without_visits(django_user_model):
    from django.utils import timezone

    from checkin.selectors import get_register_counters

    festival = Festival.objects.create(nom="Festival A", slug="festival-a")
    today = timezone.localdate()
    edition = Edition.objects.create(festival=festival, nom="2026", date_debut=today, date_fin=today)
    alice = django_user_model.objects.create_user(username="alice", password="pass12345")

    assert get_register_counters(edition, alice) == {"today_total": 0, "my_total": 0}
