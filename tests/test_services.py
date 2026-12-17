import pytest

from app import create_app


@pytest.fixture
def client(tmp_path):
    db_file = tmp_path / "test_beauty.db"
    app = create_app(str(db_file))
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def test_hizmet_ekle_ve_listele(client):
    cevap = client.post(
        "/services",
        json={"name": "Cilt Bakimi", "duration_minutes": 60, "price": 750},
    )
    assert cevap.status_code == 201

    liste_cevabi = client.get("/services")
    assert liste_cevabi.status_code == 200
    assert len(liste_cevabi.get_json()) == 1


def test_hatali_veri_ile_hizmet_ekleme(client):
    cevap = client.post(
        "/services",
        json={"name": "Hatali Islem", "duration_minutes": 0, "price": -50},
    )
    assert cevap.status_code == 400


def test_hizmet_guncelleme(client):
    ekle = client.post(
        "/services",
        json={"name": "Manikur", "duration_minutes": 30, "price": 300},
    )
    hizmet_id = ekle.get_json()["id"]

    guncelle = client.put(
        f"/services/{hizmet_id}",
        json={"name": "Kalici Oje", "duration_minutes": 45, "price": 450},
    )
    assert guncelle.status_code == 200


def test_hizmet_silme(client):
    ekle = client.post(
        "/services",
        json={"name": "Kas Tasarimi", "duration_minutes": 20, "price": 200},
    )
    hizmet_id = ekle.get_json()["id"]

    sil = client.delete(f"/services/{hizmet_id}")
    assert sil.status_code == 200

    liste = client.get("/services").get_json()
    assert len(liste) == 0