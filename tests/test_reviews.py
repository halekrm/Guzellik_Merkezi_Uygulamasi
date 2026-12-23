import pytest

from app import create_app


@pytest.fixture
def client(tmp_path):
    db_path = tmp_path / "test_beauty.db"
    app = create_app(str(db_path))
    with app.test_client() as client:
        yield client


def test_home_page_loads_without_login(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Hizmetlerimiz" in response.data


def test_create_review_invalid_rating(client):
    response = client.post(
        "/api/reviews",
        json={"service_id": 1, "rating": 6, "comment": "Cok iyi"},
    )
    assert response.status_code == 400


def test_create_and_list_review(client):
    service_resp = client.post(
        "/services",
        json={"name": "Cilt Bakimi", "duration_minutes": 60, "price": 500},
    )
    assert service_resp.status_code in (200, 201)
    service_id = service_resp.get_json()["id"]

    review_resp = client.post(
        "/api/reviews",
        json={"service_id": service_id, "rating": 5, "comment": "Harikaydi"},
    )
    assert review_resp.status_code == 201

    list_resp = client.get("/api/reviews")
    assert list_resp.status_code == 200
    data = list_resp.get_json()
    assert len(data) == 1
    assert data[0]["rating"] == 5