import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_home_shows_landing_page_to_anonymous_visitor(client):
    response = client.get("/")

    assert response.status_code == 200
    content = response.content.decode()
    assert f'href="{reverse("checkin:login")}"' in content
    assert f'href="{reverse("checkin:signup")}"' in content
    assert "Se connecter" in content
    assert "Créer un compte" in content


@pytest.mark.django_db
def test_home_redirects_authenticated_user_to_festival_list(client, django_user_model):
    django_user_model.objects.create_user(username="alice", password="pass12345")
    client.login(username="alice", password="pass12345")

    response = client.get("/")

    assert response.status_code == 302
    assert response.url == reverse("checkin:select_festival")


@pytest.mark.django_db
def test_pages_declare_a_favicon(client):
    for url in ("/", reverse("checkin:login")):
        content = client.get(url).content.decode()
        assert 'rel="icon"' in content
        assert "favicon.svg" in content


@pytest.mark.django_db
def test_login_page_links_back_to_home(client):
    content = client.get(reverse("checkin:login")).content.decode()

    assert f'href="{reverse("checkin:home")}"' in content


@pytest.mark.django_db
def test_signup_page_has_short_help_texts(client):
    response = client.get(reverse("checkin:signup"))
    html = response.content.decode()
    assert "150 caractères maximum" not in html
    assert "Votre mot de passe ne peut pas" not in html
    assert "8 caractères minimum" in html


@pytest.mark.django_db
def test_signup_rejects_weak_password_with_french_message(client):
    response = client.post(
        reverse("checkin:signup"),
        {"username": "nouveau", "password1": "b", "password2": "b"},
    )
    assert response.status_code == 200
    assert "trop court" in response.content.decode()


@pytest.mark.django_db
@pytest.mark.parametrize("url_name", ["checkin:home", "checkin:login", "checkin:signup"])
def test_public_pages_use_the_new_name_and_vocabulary(client, url_name):
    html = client.get(reverse(url_name)).content.decode()
    assert "EventStats" in html
    assert "Festival Count" not in html
    assert "festival" not in html.lower()


@pytest.mark.django_db
def test_festival_pages_say_evenement_not_festival(client, django_user_model):
    django_user_model.objects.create_user(username="visiteur", password="Tignecourt-2026!")
    client.login(username="visiteur", password="Tignecourt-2026!")
    for url_name in ["checkin:select_festival", "checkin:festival_create", "checkin:festival_search"]:
        html = client.get(reverse(url_name), follow=True).content.decode()
        assert "EventStats" in html
        text = html.replace("select_festival", "").replace("festival_create", "").replace("festival_search", "")
        assert "festival" not in text.lower().replace("/festivals/", "")
