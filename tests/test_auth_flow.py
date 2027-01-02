from app import create_app
from database import get_db_connection


def _create_test_data(db_path):
    conn = get_db_connection(str(db_path))
    conn.execute("DELETE FROM users WHERE email = 'test@example.com'")
    conn.execute(
        "INSERT INTO users (name, email, password) VALUES ('Test Kullanici', 'test@example.com', '123456')"
    )
    conn.execute(
        "INSERT OR IGNORE INTO services (id, name, duration_minutes, price, is_active) VALUES (1, 'Cilt Bakimi', 60, 500, 1)"
    )
    conn.commit()
    conn.close()

def test_randevu_redirects_to_login_when_not_logged_in(tmp_path):
    db_path = tmp_path / "test.db"
    app = create_app(str(db_path))
    _create_test_data(db_path)

    client = app.test_client()
    response = client.get("/randevu-al/1", follow_redirects=False)

    assert response.status_code == 302
    assert "/login?next=/randevu-al/1" in response.headers["Location"]


def test_login_and_access_randevu_page(tmp_path):
    db_path = tmp_path / "test.db"
    app = create_app(str(db_path))
    _create_test_data(db_path)

    client = app.test_client()
    login_response = client.post(
        "/login",
        data={
            "email": "test@example.com",
            "password": "123456",
            "next": "/randevu-al/1",
        },
        follow_redirects=False,
    )

    assert login_response.status_code == 302
    assert "/randevu-al/1" in login_response.headers["Location"]

    page_response = client.get("/randevu-al/1")
    assert page_response.status_code == 200
    assert "Cilt Bakimi" in page_response.get_data(as_text=True)


def test_logout_clears_session(tmp_path):
    db_path = tmp_path / "test.db"
    app = create_app(str(db_path))
    _create_test_data(db_path)

    client = app.test_client()
    with client.session_transaction() as sess:
        sess["user_id"] = 1

    logout_response = client.get("/logout", follow_redirects=False)
    assert logout_response.status_code == 302

    protected_response = client.get("/randevu-al/1", follow_redirects=False)
    assert protected_response.status_code == 302
    assert "/login?next=/randevu-al/1" in protected_response.headers["Location"]
 