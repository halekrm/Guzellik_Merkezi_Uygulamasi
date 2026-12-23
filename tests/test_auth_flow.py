import pytest

from app import create_app


@pytest.fixture
def client(tmp_path):
    db_path = tmp_path / "test_beauty.db"
    app = create_app(str(db_path))
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def test_randevu_redirects_to_login_when_not_logged_in(client):
    response = client.get("/randevu-al/1", follow_redirects=True)
    assert response.status_code == 200
    assert "Giriş Yap".encode() in response.data


def test_login_page_loads(client):
    response = client.get("/login")
    assert response.status_code == 200
    assert "Giriş Yap".encode() in response.data


def test_logout_clears_session_and_redirects(client):
    with client.session_transaction() as sess:
        sess["user_id"] = 1

    response = client.get("/logout", follow_redirects=True)
    assert response.status_code == 200
    assert b"Hizmetlerimiz" in response.data