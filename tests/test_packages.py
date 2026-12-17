from datetime import datetime, timedelta

import pytest

from app import create_app
from database import get_db_connection


@pytest.fixture
def client(tmp_path):
    db_file = tmp_path / "test_paket.db"
    app = create_app(str(db_file))
    app.config["TESTING"] = True

    conn = get_db_connection(str(db_file))
    cur = conn.cursor()
    cur.execute("INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, ?)", ("Musteri Ali", "ali@mail.com", "1234", "customer"))
    cur.execute("INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, ?)", ("Uzman Selin", "selin@mail.com", "1234", "staff"))
    cur.execute("INSERT INTO services (name, duration_minutes, price) VALUES (?, ?, ?)", ("Lazer Epilasyon", 45, 1200.0))
    conn.commit()
    conn.close()

    with app.test_client() as client:
        yield client


def yarin():
    return (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")


def test_paket_tanimlama_ve_kalan_seans_sorgulama(client):
    post_res = client.post("/packages", json={
        "customer_id": 1,
        "service_id": 1,
        "total_sessions": 8
    })
    assert post_res.status_code == 201
    assert post_res.get_json()["remaining_sessions"] == 8

    get_res = client.get("/customers/1/packages")
    assert get_res.status_code == 200
    paketler = get_res.get_json()
    assert len(paketler) == 1
    assert paketler[0]["remaining_sessions"] == 8


def test_sifir_veya_negatif_seansli_paket_reddi(client):
    res = client.post("/packages", json={
        "customer_id": 1,
        "service_id": 1,
        "total_sessions": 0
    })
    assert res.status_code == 400


def test_randevu_completed_olunca_seans_dusumu(client):
    tarih = yarin()
    pkg = client.post("/packages", json={"customer_id": 1, "service_id": 1, "total_sessions": 5}).get_json()

    appt = client.post("/appointments", json={
        "customer_id": 1,
        "staff_id": 2,
        "service_id": 1,
        "package_id": pkg["id"],
        "start_time": f"{tarih} 10:00"
    }).get_json()

    res = client.patch(f"/appointments/{appt['id']}/status", json={"status": "completed"})
    assert res.status_code == 200
    assert res.get_json()["remaining_sessions"] == 4

    # Sorgulamada da 4 kaldigini dogrula
    sorgu = client.get("/customers/1/packages").get_json()
    assert sorgu[0]["remaining_sessions"] == 4


def test_kalan_seansi_sifir_olan_paketle_randevu_engeli(client):
    tarih = yarin()
    # 1 seanslik paket tanimla
    pkg = client.post("/packages", json={"customer_id": 1, "service_id": 1, "total_sessions": 1}).get_json()

    # Ilk randevuyu al ve tamamla -> kalan seans 0 olur
    appt1 = client.post("/appointments", json={
        "customer_id": 1,
        "staff_id": 2,
        "service_id": 1,
        "package_id": pkg["id"],
        "start_time": f"{tarih} 10:00"
    }).get_json()
    client.patch(f"/appointments/{appt1['id']}/status", json={"status": "completed"})

    # Kalan seans 0 iken ayni paketle yeni randevu talebi reddedilmeli
    res_engelli = client.post("/appointments", json={
        "customer_id": 1,
        "staff_id": 2,
        "service_id": 1,
        "package_id": pkg["id"],
        "start_time": f"{tarih} 12:00"
    })
    assert res_engelli.status_code == 400


def test_tamamlanmis_randevu_tekrar_completed_yapilamaz(client):
    tarih = yarin()
    pkg = client.post("/packages", json={"customer_id": 1, "service_id": 1, "total_sessions": 3}).get_json()
    appt = client.post("/appointments", json={
        "customer_id": 1,
        "staff_id": 2,
        "service_id": 1,
        "package_id": pkg["id"],
        "start_time": f"{tarih} 14:00"
    }).get_json()

    client.patch(f"/appointments/{appt['id']}/status", json={"status": "completed"})
    ikinci = client.patch(f"/appointments/{appt['id']}/status", json={"status": "completed"})
    assert ikinci.status_code == 400