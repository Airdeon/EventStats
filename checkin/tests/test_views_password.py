import pytest
from django.urls import reverse

from checkin.models import Festival, Membership


@pytest.mark.django_db
def test_password_change_requires_login(client):
    response = client.get(reverse("checkin:password_change"))

    assert response.status_code == 302
    assert reverse("checkin:login") in response.url


@pytest.mark.django_db
def test_password_change_page_renders_for_authenticated_user(client, django_user_model):
    django_user_model.objects.create_user(username="alice", password="pass12345")
    client.login(username="alice", password="pass12345")

    response = client.get(reverse("checkin:password_change"))

    assert response.status_code == 200
    assert "Changer mon mot de passe" in response.content.decode()


@pytest.mark.django_db
def test_password_change_updates_password_and_keeps_user_logged_in(client, django_user_model):
    user = django_user_model.objects.create_user(username="alice", password="pass12345")
    client.login(username="alice", password="pass12345")

    response = client.post(
        reverse("checkin:password_change"),
        {
            "old_password": "pass12345",
            "new_password1": "Tignecourt-2026",
            "new_password2": "Tignecourt-2026",
        },
    )

    assert response.status_code == 302
    assert response.url == reverse("checkin:select_festival") + "?all=1"
    user.refresh_from_db()
    assert user.check_password("Tignecourt-2026")
    # La session reste valide : une page protégée reste accessible.
    assert client.get(reverse("checkin:festival_create")).status_code == 200


@pytest.mark.django_db
def test_password_change_rejects_wrong_old_password(client, django_user_model):
    user = django_user_model.objects.create_user(username="alice", password="pass12345")
    client.login(username="alice", password="pass12345")

    response = client.post(
        reverse("checkin:password_change"),
        {
            "old_password": "pas-le-bon",
            "new_password1": "Tignecourt-2026",
            "new_password2": "Tignecourt-2026",
        },
    )

    assert response.status_code == 200
    user.refresh_from_db()
    assert user.check_password("pass12345")


@pytest.mark.django_db
def test_festival_list_links_to_password_change(client, django_user_model):
    user = django_user_model.objects.create_user(username="alice", password="pass12345")
    festival_a = Festival.objects.create(nom="Festival A", slug="festival-a")
    festival_b = Festival.objects.create(nom="Festival B", slug="festival-b")
    Membership.objects.create(user=user, festival=festival_a, role=Membership.ROLE_BENEVOLE)
    Membership.objects.create(user=user, festival=festival_b, role=Membership.ROLE_BENEVOLE)
    client.login(username="alice", password="pass12345")

    response = client.get(reverse("checkin:select_festival"))

    assert reverse("checkin:password_change") in response.content.decode()


@pytest.mark.django_db
def test_password_change_page_has_short_help_text(client, django_user_model):
    django_user_model.objects.create_user(username="alice", password="pass12345")
    client.login(username="alice", password="pass12345")

    html = client.get(reverse("checkin:password_change")).content.decode()

    assert "8 caractères minimum, pas uniquement des chiffres." in html
    assert "trop similaire" not in html
    assert "mot de passe couramment utilisé" not in html
