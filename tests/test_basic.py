import pytest
from app import create_app


@pytest.fixture
def client(tmp_path):
    db_file = tmp_path / "test_beauty.db"
    app = create_app(str(db_file))
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def test_home_page(client):
    response = client.get("/")
    assert response.status_code == 200


def test_add_valid_service(client):
    response = client.post(
        "/services",
        json={"name": "Cilt Bakımı", "duration_minutes": 60, "price": 750.0},
    )
    assert response.status_code == 201
    assert response.get_json()["name"] == "Cilt Bakımı"


def test_add_invalid_service_negative_price(client):
    response = client.post(
        "/services",
        json={"name": "Hatalı Hizmet", "duration_minutes": 30, "price": -100},
    )
    assert response.status_code == 400