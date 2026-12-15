import pytest
from django.urls import reverse

from checkin.models import Festival, Membership, MembershipRequest


@pytest.mark.django_db
def test_volunteer_list_denies_access_for_benevole(client, django_user_model):
    festival = Festival.objects.create(nom="Festival A", slug="festival-a")
    user = django_user_model.objects.create_user(username="alice", password="pass12345")
    Membership.objects.create(user=user, festival=festival, role=Membership.ROLE_BENEVOLE)
    client.login(username="alice", password="pass12345")

    response = client.get(reverse("checkin:volunteer_list", kwargs={"festival_slug": festival.slug}))

    assert response.status_code == 302


@pytest.mark.django_db
def test_volunteer_list_creates_a_volunteer_account(client, django_user_model):
    festival = Festival.objects.create(nom="Festival A", slug="festival-a")
    user = django_user_model.objects.create_user(username="alice", password="pass12345")
    Membership.objects.create(user=user, festival=festival, role=Membership.ROLE_ORGANISATEUR)
    client.login(username="alice", password="pass12345")

    response = client.post(
        reverse("checkin:volunteer_list", kwargs={"festival_slug": festival.slug}),
        {"username": "bob", "password": "pass67890"},
    )

    assert response.status_code == 302
    new_membership = Membership.objects.get(user__username="bob", festival=festival)
    assert new_membership.role == Membership.ROLE_BENEVOLE
    assert new_membership.user.check_password("pass67890")


@pytest.mark.django_db
def test_volunteer_list_rejects_duplicate_username(client, django_user_model):
    festival = Festival.objects.create(nom="Festival A", slug="festival-a")
    django_user_model.objects.create_user(username="bob", password="pass12345")
    user = django_user_model.objects.create_user(username="alice", password="pass12345")
    Membership.objects.create(user=user, festival=festival, role=Membership.ROLE_ORGANISATEUR)
    client.login(username="alice", password="pass12345")

    response = client.post(
        reverse("checkin:volunteer_list", kwargs={"festival_slug": festival.slug}),
        {"username": "bob", "password": "pass67890"},
    )

    assert response.status_code == 200
    assert Membership.objects.filter(festival=festival, user__username="bob").count() == 0


@pytest.mark.django_db
def test_volunteer_remove_deletes_membership(client, django_user_model):
    festival = Festival.objects.create(nom="Festival A", slug="festival-a")
    organisateur = django_user_model.objects.create_user(username="alice", password="pass12345")
    Membership.objects.create(user=organisateur, festival=festival, role=Membership.ROLE_ORGANISATEUR)
    volunteer_user = django_user_model.objects.create_user(username="bob", password="pass12345")
    volunteer_membership = Membership.objects.create(user=volunteer_user, festival=festival, role=Membership.ROLE_BENEVOLE)
    client.login(username="alice", password="pass12345")

    response = client.post(
        reverse("checkin:volunteer_remove", kwargs={"festival_slug": festival.slug, "membership_id": volunteer_membership.id})
    )

    assert response.status_code == 302
    assert not Membership.objects.filter(id=volunteer_membership.id).exists()
    assert django_user_model.objects.filter(username="bob").exists()


@pytest.mark.django_db
def test_volunteer_list_shows_pending_requests(client, django_user_model):
    festival = Festival.objects.create(nom="Festival A", slug="festival-a")
    organisateur = django_user_model.objects.create_user(username="alice", password="pass12345")
    Membership.objects.create(user=organisateur, festival=festival, role=Membership.ROLE_ORGANISATEUR)
    requester = django_user_model.objects.create_user(username="bob", password="pass12345")
    MembershipRequest.objects.create(user=requester, festival=festival)
    client.login(username="alice", password="pass12345")

    response = client.get(reverse("checkin:volunteer_list", kwargs={"festival_slug": festival.slug}))

    assert response.status_code == 200
    assert "bob" in response.content.decode()


@pytest.mark.django_db
def test_volunteer_list_ignores_pending_requests_from_other_festivals(client, django_user_model):
    """Test that pending requests from other festivals don't appear in the volunteer list."""
    festival_a = Festival.objects.create(nom="Festival A", slug="festival-a")
    festival_b = Festival.objects.create(nom="Festival B", slug="festival-b")

    organisateur = django_user_model.objects.create_user(username="alice", password="pass12345")
    Membership.objects.create(user=organisateur, festival=festival_a, role=Membership.ROLE_ORGANISATEUR)

    requester = django_user_model.objects.create_user(username="bob", password="pass12345")
    # Create a pending request for Festival B, not Festival A
    MembershipRequest.objects.create(user=requester, festival=festival_b)

    client.login(username="alice", password="pass12345")

    response = client.get(reverse("checkin:volunteer_list", kwargs={"festival_slug": festival_a.slug}))

    assert response.status_code == 200
    # The user "bob" who has a pending request on Festival B should NOT appear in Festival A's volunteer list
    assert "bob" not in response.content.decode()


@pytest.mark.django_db
def test_volunteer_list_shows_back_link_to_stats(client, django_user_model):
    festival = Festival.objects.create(nom="Festival A", slug="festival-a")
    user = django_user_model.objects.create_user(username="alice", password="pass12345")
    Membership.objects.create(user=user, festival=festival, role=Membership.ROLE_ORGANISATEUR)
    client.login(username="alice", password="pass12345")

    response = client.get(reverse("checkin:volunteer_list", kwargs={"festival_slug": festival.slug}))

    assert response.status_code == 200
    assert reverse("checkin:stats", kwargs={"festival_slug": festival.slug}) in response.content.decode()


def _login_organisateur(client, django_user_model, festival):
    user = django_user_model.objects.create_user(username="alice", password="pass12345")
    Membership.objects.create(user=user, festival=festival, role=Membership.ROLE_ORGANISATEUR)
    client.login(username="alice", password="pass12345")
    return user


@pytest.mark.django_db
@pytest.mark.parametrize("weak_password", ["b", "12345678", "alice123", "bob"])
def test_volunteer_creation_rejects_weak_passwords(client, django_user_model, weak_password):
    festival = Festival.objects.create(nom="Festival A", slug="festival-a")
    _login_organisateur(client, django_user_model, festival)

    response = client.post(
        reverse("checkin:volunteer_list", kwargs={"festival_slug": festival.slug}),
        {"username": "bob", "password": weak_password},
    )

    assert response.status_code == 200
    assert not django_user_model.objects.filter(username="bob").exists()
    assert "errorlist" in response.content.decode()


@pytest.mark.django_db
def test_volunteer_creation_rejects_password_similar_to_username(client, django_user_model):
    festival = Festival.objects.create(nom="Festival A", slug="festival-a")
    _login_organisateur(client, django_user_model, festival)

    response = client.post(
        reverse("checkin:volunteer_list", kwargs={"festival_slug": festival.slug}),
        {"username": "benevole2026", "password": "benevole2026"},
    )

    assert response.status_code == 200
    assert not django_user_model.objects.filter(username="benevole2026").exists()


@pytest.mark.django_db
def test_volunteer_creation_accepts_a_strong_password(client, django_user_model):
    festival = Festival.objects.create(nom="Festival A", slug="festival-a")
    _login_organisateur(client, django_user_model, festival)

    response = client.post(
        reverse("checkin:volunteer_list", kwargs={"festival_slug": festival.slug}),
        {"username": "bob", "password": "Tignecourt-2026"},
    )

    assert response.status_code == 302
    assert django_user_model.objects.get(username="bob").check_password("Tignecourt-2026")


def _set_password_url(festival, membership):
    return reverse(
        "checkin:volunteer_set_password",
        kwargs={"festival_slug": festival.slug, "membership_id": membership.id},
    )


def _create_volunteer(django_user_model, festival, username="bob"):
    user = django_user_model.objects.create_user(username=username, password="ancien-Mdp-2026")
    membership = Membership.objects.create(user=user, festival=festival, role=Membership.ROLE_BENEVOLE)
    return user, membership


@pytest.mark.django_db
def test_set_password_page_renders_for_eligible_volunteer(client, django_user_model):
    festival = Festival.objects.create(nom="Festival A", slug="festival-a")
    _login_organisateur(client, django_user_model, festival)
    _, membership = _create_volunteer(django_user_model, festival)

    response = client.get(_set_password_url(festival, membership))

    assert response.status_code == 200
    assert "bob" in response.content.decode()


@pytest.mark.django_db
def test_set_password_changes_the_volunteer_password(client, django_user_model):
    festival = Festival.objects.create(nom="Festival A", slug="festival-a")
    _login_organisateur(client, django_user_model, festival)
    volunteer, membership = _create_volunteer(django_user_model, festival)

    response = client.post(_set_password_url(festival, membership), {"password": "Nouveau-Mdp-2026"})

    assert response.status_code == 302
    assert response.url == reverse("checkin:volunteer_list", kwargs={"festival_slug": festival.slug})
    volunteer.refresh_from_db()
    assert volunteer.check_password("Nouveau-Mdp-2026")


@pytest.mark.django_db
def test_set_password_rejects_weak_password(client, django_user_model):
    festival = Festival.objects.create(nom="Festival A", slug="festival-a")
    _login_organisateur(client, django_user_model, festival)
    volunteer, membership = _create_volunteer(django_user_model, festival)

    response = client.post(_set_password_url(festival, membership), {"password": "b"})

    assert response.status_code == 200
    volunteer.refresh_from_db()
    assert volunteer.check_password("ancien-Mdp-2026")


@pytest.mark.django_db
def test_set_password_returns_404_for_membership_of_another_festival(client, django_user_model):
    festival_a = Festival.objects.create(nom="Festival A", slug="festival-a")
    festival_b = Festival.objects.create(nom="Festival B", slug="festival-b")
    _login_organisateur(client, django_user_model, festival_a)
    volunteer, membership_b = _create_volunteer(django_user_model, festival_b)

    response = client.post(_set_password_url(festival_a, membership_b), {"password": "Nouveau-Mdp-2026"})

    assert response.status_code == 404
    volunteer.refresh_from_db()
    assert volunteer.check_password("ancien-Mdp-2026")


@pytest.mark.django_db
def test_set_password_is_refused_for_user_with_another_membership(client, django_user_model):
    festival_a = Festival.objects.create(nom="Festival A", slug="festival-a")
    festival_b = Festival.objects.create(nom="Festival B", slug="festival-b")
    _login_organisateur(client, django_user_model, festival_a)
    volunteer, membership_a = _create_volunteer(django_user_model, festival_a)
    Membership.objects.create(user=volunteer, festival=festival_b, role=Membership.ROLE_ORGANISATEUR)

    response = client.post(_set_password_url(festival_a, membership_a), {"password": "Nouveau-Mdp-2026"})

    assert response.status_code == 302
    assert response.url == reverse("checkin:volunteer_list", kwargs={"festival_slug": festival_a.slug})
    volunteer.refresh_from_db()
    assert volunteer.check_password("ancien-Mdp-2026")


@pytest.mark.django_db
@pytest.mark.parametrize("flag", ["is_staff", "is_superuser"])
def test_set_password_is_refused_for_staff_accounts(client, django_user_model, flag):
    festival = Festival.objects.create(nom="Festival A", slug="festival-a")
    _login_organisateur(client, django_user_model, festival)
    volunteer, membership = _create_volunteer(django_user_model, festival)
    setattr(volunteer, flag, True)
    volunteer.save()

    response = client.post(_set_password_url(festival, membership), {"password": "Nouveau-Mdp-2026"})

    assert response.status_code == 302
    volunteer.refresh_from_db()
    assert volunteer.check_password("ancien-Mdp-2026")


@pytest.mark.django_db
def test_set_password_denies_access_for_benevole(client, django_user_model):
    festival = Festival.objects.create(nom="Festival A", slug="festival-a")
    _, membership = _create_volunteer(django_user_model, festival, username="bob")
    other = django_user_model.objects.create_user(username="carol", password="pass12345")
    Membership.objects.create(user=other, festival=festival, role=Membership.ROLE_BENEVOLE)
    client.login(username="carol", password="pass12345")

    response = client.post(_set_password_url(festival, membership), {"password": "Nouveau-Mdp-2026"})

    assert response.status_code == 302
    assert response.url == reverse("checkin:select_festival")
    membership.user.refresh_from_db()
    assert membership.user.check_password("ancien-Mdp-2026")


@pytest.mark.django_db
def test_set_password_requires_post_to_change_anything(client, django_user_model):
    festival = Festival.objects.create(nom="Festival A", slug="festival-a")
    _login_organisateur(client, django_user_model, festival)
    volunteer, membership = _create_volunteer(django_user_model, festival)

    client.get(_set_password_url(festival, membership) + "?password=Nouveau-Mdp-2026")

    volunteer.refresh_from_db()
    assert volunteer.check_password("ancien-Mdp-2026")


@pytest.mark.django_db
def test_volunteer_list_shows_reset_button_only_for_eligible_volunteers(client, django_user_model):
    festival_a = Festival.objects.create(nom="Festival A", slug="festival-a")
    festival_b = Festival.objects.create(nom="Festival B", slug="festival-b")
    _login_organisateur(client, django_user_model, festival_a)
    _, eligible = _create_volunteer(django_user_model, festival_a, username="eligible")
    shared_user, shared = _create_volunteer(django_user_model, festival_a, username="partage")
    Membership.objects.create(user=shared_user, festival=festival_b, role=Membership.ROLE_BENEVOLE)

    response = client.get(reverse("checkin:volunteer_list", kwargs={"festival_slug": festival_a.slug}))

    content = response.content.decode()
    assert _set_password_url(festival_a, eligible) in content
    assert _set_password_url(festival_a, shared) not in content


@pytest.mark.django_db
def test_volunteer_username_field_disables_browser_autocomplete(client, django_user_model):
    festival = Festival.objects.create(nom="Festival A", slug="festival-a")
    user = django_user_model.objects.create_user(username="alice", password="pass12345")
    Membership.objects.create(user=user, festival=festival, role=Membership.ROLE_ORGANISATEUR)
    client.login(username="alice", password="pass12345")

    html = client.get(reverse("checkin:volunteer_list", kwargs={"festival_slug": festival.slug})).content.decode()

    assert 'name="username"' in html
    assert 'autocomplete="off"' in html
