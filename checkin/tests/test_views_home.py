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
