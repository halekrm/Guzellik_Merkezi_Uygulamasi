import pytest

from app import create_app


@pytest.fixture
def client(tmp_path):
    db_file = tmp_path / "test_staff.db"
    app = create_app(str(db_file))
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def test_personel_ekle_ve_listele(client):
    cevap = client.post("/staff", json={"full_name": "Ayse Yilmaz", "specialty": "Cilt"})
    assert cevap.status_code == 201

    liste = client.get("/staff")
    assert liste.status_code == 200
    assert len(liste.get_json()) == 1


def test_hizmet_atama_basarili(client):
    hizmet = client.post("/services", json={"name": "Cilt Bakimi", "duration_minutes": 60, "price": 500})
    personel = client.post("/staff", json={"full_name": "Zeynep Kaya", "specialty": "Cilt"})

    hizmet_id = hizmet.get_json()["id"]
    personel_id = personel.get_json()["id"]

    sonuc = client.post(f"/staff/{personel_id}/services", json={"service_id": hizmet_id})
    assert sonuc.status_code == 201


def test_uzmanlik_uyumsuz_hizmet_engeli(client):
    hizmet = client.post("/services", json={"name": "Cilt Bakimi", "duration_minutes": 60, "price": 500})
    personel = client.post("/staff", json={"full_name": "Selin Demir", "specialty": "Tirnak"})

    hizmet_id = hizmet.get_json()["id"]
    personel_id = personel.get_json()["id"]

    sonuc = client.post(f"/staff/{personel_id}/services", json={"service_id": hizmet_id})
    assert sonuc.status_code == 400