import datetime

import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from checkin.models import Edition, Festival, Membership, Origin


@pytest.mark.django_db
def test_select_festival_requires_login(client):
    response = client.get(reverse("checkin:select_festival"))
    assert response.status_code == 302


@pytest.mark.django_db
def test_select_festival_lists_user_memberships_when_several(client, django_user_model):
    user = django_user_model.objects.create_user(username="alice", password="pass12345")
    festival_a = Festival.objects.create(nom="Festival Photo de Tignecourt", slug="festival-photo-tignecourt")
    festival_b = Festival.objects.create(nom="Festival B", slug="festival-b")
    Membership.objects.create(user=user, festival=festival_a, role=Membership.ROLE_BENEVOLE)
    Membership.objects.create(user=user, festival=festival_b, role=Membership.ROLE_BENEVOLE)
    client.login(username="alice", password="pass12345")

    response = client.get(reverse("checkin:select_festival"))

    assert response.status_code == 200
    assert "Festival Photo de Tignecourt" in response.content.decode()


@pytest.mark.django_db
def test_select_festival_shows_message_when_no_memberships(client, django_user_model):
    django_user_model.objects.create_user(username="alice", password="pass12345")
    client.login(username="alice", password="pass12345")

    response = client.get(reverse("checkin:select_festival"))

    assert "aucun événement" in response.content.decode()


@pytest.mark.django_db
def test_register_shows_no_active_edition_message(client, django_user_model):
    festival = Festival.objects.create(nom="Festival A", slug="festival-a")
    user = django_user_model.objects.create_user(username="alice", password="pass12345")
    Membership.objects.create(user=user, festival=festival, role=Membership.ROLE_BENEVOLE)
    client.login(username="alice", password="pass12345")

    response = client.get(reverse("checkin:register", kwargs={"festival_slug": festival.slug}))

    assert response.status_code == 200
    assert "Aucune édition en cours" in response.content.decode()


@pytest.mark.django_db
def test_register_shows_origins_when_edition_is_active(client, django_user_model):
    festival = Festival.objects.create(nom="Festival A", slug="festival-a")
    today = datetime.date.today()
    Edition.objects.create(festival=festival, nom="Édition 2026", date_debut=today, date_fin=today)
    user = django_user_model.objects.create_user(username="alice", password="pass12345")
    Membership.objects.create(user=user, festival=festival, role=Membership.ROLE_BENEVOLE)
    client.login(username="alice", password="pass12345")

    response = client.get(reverse("checkin:register", kwargs={"festival_slug": festival.slug}))

    assert response.status_code == 200
    assert Origin.objects.filter(code="75").exists()
    assert "Paris" in response.content.decode()


@pytest.mark.django_db
def test_register_denies_access_without_membership(client, django_user_model):
    festival = Festival.objects.create(nom="Festival A", slug="festival-a")
    django_user_model.objects.create_user(username="alice", password="pass12345")
    client.login(username="alice", password="pass12345")

    response = client.get(reverse("checkin:register", kwargs={"festival_slug": festival.slug}))

    assert response.status_code == 302


@pytest.mark.django_db
def test_select_festival_redirects_when_single_membership_benevole(client, django_user_model):
    festival = Festival.objects.create(nom="Festival A", slug="festival-a")
    user = django_user_model.objects.create_user(username="alice", password="pass12345")
    Membership.objects.create(user=user, festival=festival, role=Membership.ROLE_BENEVOLE)
    client.login(username="alice", password="pass12345")

    response = client.get(reverse("checkin:select_festival"))

    assert response.status_code == 302
    assert response.url == reverse("checkin:register", kwargs={"festival_slug": festival.slug})


@pytest.mark.django_db
def test_select_festival_redirects_when_single_membership_organisateur(client, django_user_model):
    festival = Festival.objects.create(nom="Festival A", slug="festival-a")
    user = django_user_model.objects.create_user(username="alice", password="pass12345")
    Membership.objects.create(user=user, festival=festival, role=Membership.ROLE_ORGANISATEUR)
    client.login(username="alice", password="pass12345")

    response = client.get(reverse("checkin:select_festival"))

    assert response.status_code == 302
    assert response.url == reverse("checkin:stats", kwargs={"festival_slug": festival.slug})


@pytest.mark.django_db
def test_select_festival_lists_links_when_multiple_memberships(client, django_user_model):
    festival_a = Festival.objects.create(nom="Festival A", slug="festival-a")
    festival_b = Festival.objects.create(nom="Festival B", slug="festival-b")
    user = django_user_model.objects.create_user(username="alice", password="pass12345")
    Membership.objects.create(user=user, festival=festival_a, role=Membership.ROLE_BENEVOLE)
    Membership.objects.create(user=user, festival=festival_b, role=Membership.ROLE_ORGANISATEUR)
    client.login(username="alice", password="pass12345")

    response = client.get(reverse("checkin:select_festival"))

    assert response.status_code == 200
    content = response.content.decode()
    assert reverse("checkin:register", kwargs={"festival_slug": festival_a.slug}) in content
    assert reverse("checkin:stats", kwargs={"festival_slug": festival_b.slug}) in content


@pytest.mark.django_db
def test_base_template_shows_logout_button_when_authenticated(client, django_user_model):
    festival_a = Festival.objects.create(nom="Festival A", slug="festival-a")
    festival_b = Festival.objects.create(nom="Festival B", slug="festival-b")
    user = django_user_model.objects.create_user(username="alice", password="pass12345")
    Membership.objects.create(user=user, festival=festival_a, role=Membership.ROLE_BENEVOLE)
    Membership.objects.create(user=user, festival=festival_b, role=Membership.ROLE_BENEVOLE)
    client.login(username="alice", password="pass12345")

    response = client.get(reverse("checkin:select_festival"))

    assert response.status_code == 200
    assert 'action="/logout/"' in response.content.decode()


def test_login_page_does_not_show_logout_button(client):
    response = client.get(reverse("checkin:login"))
    assert response.status_code == 200
    assert 'action="/logout/"' not in response.content.decode()


@pytest.mark.django_db
def test_signup_creates_user_and_logs_in(client):
    response = client.post(
        reverse("checkin:signup"),
        {"username": "newuser", "password1": "un-mot-de-passe-solide-42", "password2": "un-mot-de-passe-solide-42"},
    )

    assert response.status_code == 302
    assert User.objects.filter(username="newuser").exists()
    assert "_auth_user_id" in client.session


@pytest.mark.django_db
def test_signup_rejects_duplicate_username(client, django_user_model):
    django_user_model.objects.create_user(username="bob", password="pass12345")

    response = client.post(
        reverse("checkin:signup"),
        {"username": "bob", "password1": "un-mot-de-passe-solide-42", "password2": "un-mot-de-passe-solide-42"},
    )

    assert response.status_code == 200
    assert User.objects.filter(username="bob").count() == 1


@pytest.mark.django_db
def test_signup_redirects_authenticated_user(client, django_user_model):
    django_user_model.objects.create_user(username="alice", password="pass12345")
    client.login(username="alice", password="pass12345")

    response = client.get(reverse("checkin:signup"))

    assert response.status_code == 302


def test_signup_page_shows_back_link_to_login(client):
    response = client.get(reverse("checkin:signup"))
    assert response.status_code == 200
    assert reverse("checkin:login") in response.content.decode()


@pytest.mark.django_db
def test_register_shows_back_link_even_with_a_single_festival(client, django_user_model):
    # select_festival auto-redirects a single-membership user straight back to this page,
    # so the link must carry ?all=1 to bypass that shortcut instead of looping.
    festival = Festival.objects.create(nom="Festival A", slug="festival-a")
    user = django_user_model.objects.create_user(username="alice", password="pass12345")
    Membership.objects.create(user=user, festival=festival, role=Membership.ROLE_BENEVOLE)
    client.login(username="alice", password="pass12345")

    response = client.get(reverse("checkin:register", kwargs={"festival_slug": festival.slug}))

    assert response.status_code == 200
    assert reverse("checkin:select_festival") + "?all=1" in response.content.decode()


@pytest.mark.django_db
def test_select_festival_all_param_bypasses_single_membership_redirect(client, django_user_model):
    festival = Festival.objects.create(nom="Festival A", slug="festival-a")
    user = django_user_model.objects.create_user(username="alice", password="pass12345")
    Membership.objects.create(user=user, festival=festival, role=Membership.ROLE_BENEVOLE)
    client.login(username="alice", password="pass12345")

    response = client.get(reverse("checkin:select_festival"), {"all": "1"})

    assert response.status_code == 200
    assert "Festival A" in response.content.decode()


@pytest.mark.django_db
def test_select_festival_always_shows_create_and_join_links(client, django_user_model):
    festival_a = Festival.objects.create(nom="Festival A", slug="festival-a")
    festival_b = Festival.objects.create(nom="Festival B", slug="festival-b")
    user = django_user_model.objects.create_user(username="alice", password="pass12345")
    Membership.objects.create(user=user, festival=festival_a, role=Membership.ROLE_BENEVOLE)
    Membership.objects.create(user=user, festival=festival_b, role=Membership.ROLE_BENEVOLE)
    client.login(username="alice", password="pass12345")

    response = client.get(reverse("checkin:select_festival"))

    assert response.status_code == 200
    content = response.content.decode()
    assert reverse("checkin:festival_create") in content
    assert reverse("checkin:festival_search") in content


def _active_festival_with_user(django_user_model, role):
    from django.utils import timezone

    festival = Festival.objects.create(nom="Festival A", slug="festival-a")
    today = timezone.localdate()
    edition = Edition.objects.create(
        festival=festival, nom="Édition 2026", date_debut=today, date_fin=today + datetime.timedelta(days=2)
    )
    user = django_user_model.objects.create_user(username="alice", password="pass12345")
    Membership.objects.create(user=user, festival=festival, role=role)
    return festival, edition, user


@pytest.mark.django_db
def test_register_shows_today_counters(client, django_user_model):
    from checkin.models import Visit

    festival, edition, user = _active_festival_with_user(django_user_model, Membership.ROLE_BENEVOLE)
    other = django_user_model.objects.create_user(username="bob", password="pass12345")
    origin = Origin.objects.get(code="75")
    for _ in range(3):
        Visit.objects.create(edition=edition, origin=origin, enregistre_par=user)
    for _ in range(2):
        Visit.objects.create(edition=edition, origin=origin, enregistre_par=other)
    client.login(username="alice", password="pass12345")

    response = client.get(reverse("checkin:register", kwargs={"festival_slug": festival.slug}))

    content = response.content.decode()
    assert 'id="counters"' in content
    assert '<strong id="counter-today">5</strong>' in content
    assert '<strong id="counter-mine">3</strong>' in content


@pytest.mark.django_db
def test_register_shows_edition_name_and_dates(client, django_user_model):
    festival, edition, _ = _active_festival_with_user(django_user_model, Membership.ROLE_BENEVOLE)
    client.login(username="alice", password="pass12345")

    response = client.get(reverse("checkin:register", kwargs={"festival_slug": festival.slug}))

    content = response.content.decode()
    assert "Édition 2026" in content
    assert 'class="register-header"' in content


@pytest.mark.django_db
def test_register_links_to_stats_for_organisateur_only(client, django_user_model):
    festival, _, _ = _active_festival_with_user(django_user_model, Membership.ROLE_ORGANISATEUR)
    stats_url = reverse("checkin:stats", kwargs={"festival_slug": festival.slug})
    client.login(username="alice", password="pass12345")
    organisateur_page = client.get(reverse("checkin:register", kwargs={"festival_slug": festival.slug})).content.decode()
    client.logout()

    bob = django_user_model.objects.create_user(username="bob", password="pass12345")
    Membership.objects.create(user=bob, festival=festival, role=Membership.ROLE_BENEVOLE)
    client.login(username="bob", password="pass12345")
    benevole_page = client.get(reverse("checkin:register", kwargs={"festival_slug": festival.slug})).content.decode()

    assert f'href="{stats_url}"' in organisateur_page
    assert f'href="{stats_url}"' not in benevole_page
