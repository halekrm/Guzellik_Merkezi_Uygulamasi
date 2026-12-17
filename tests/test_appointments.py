from datetime import datetime, timedelta

import pytest

from app import create_app
from database import get_db_connection


@pytest.fixture
def client(tmp_path):
    db_file = tmp_path / "test_randevu.db"
    app = create_app(str(db_file))
    app.config["TESTING"] = True

    conn = get_db_connection(str(db_file))
    cur = conn.cursor()
    cur.execute("INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, ?)", ("Musteri Ali", "ali@mail.com", "1234", "customer"))
    cur.execute("INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, ?)", ("Uzman Selin", "selin@mail.com", "1234", "staff"))
    cur.execute("INSERT INTO services (name, duration_minutes, price) VALUES (?, ?, ?)", ("Cilt Bakimi", 60, 750.0))
    conn.commit()
    conn.close()

    with app.test_client() as client:
        yield client


def yarin():
    return (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")


def test_bitis_saati_otomatik_hesaplama(client):
    tarih = yarin()
    res = client.post("/appointments", json={
        "customer_id": 1,
        "staff_id": 2,
        "service_id": 1,
        "start_time": f"{tarih} 10:00"
    })
    assert res.status_code == 201
    assert res.get_json()["end_time"] == f"{tarih} 11:00"


def test_cakisan_randevu_engelleme(client):
    tarih = yarin()
    client.post("/appointments", json={
        "customer_id": 1,
        "staff_id": 2,
        "service_id": 1,
        "start_time": f"{tarih} 10:00"
    })

    res = client.post("/appointments", json={
        "customer_id": 1,
        "staff_id": 2,
        "service_id": 1,
        "start_time": f"{tarih} 10:30"
    })
    assert res.status_code == 409


def test_ardisik_randevu_sinir_degeri(client):
    tarih = yarin()
    client.post("/appointments", json={
        "customer_id": 1,
        "staff_id": 2,
        "service_id": 1,
        "start_time": f"{tarih} 10:00"
    })

    # 11:00'de biten randevunun hemen arkasina 11:00'e randevu alinabilmeli
    res = client.post("/appointments", json={
        "customer_id": 1,
        "staff_id": 2,
        "service_id": 1,
        "start_time": f"{tarih} 11:00"
    })
    assert res.status_code == 201


def test_gecmis_tarih_reddi(client):
    dun = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
    res = client.post("/appointments", json={
        "customer_id": 1,
        "staff_id": 2,
        "service_id": 1,
        "start_time": f"{dun} 14:00"
    })
    assert res.status_code == 400


def test_mesai_oncesi_sinir(client):
    tarih = yarin()
    res = client.post("/appointments", json={
        "customer_id": 1,
        "staff_id": 2,
        "service_id": 1,
        "start_time": f"{tarih} 08:59"
    })
    assert res.status_code == 400


def test_mesai_baslangic_siniri(client):
    tarih = yarin()
    res = client.post("/appointments", json={
        "customer_id": 1,
        "staff_id": 2,
        "service_id": 1,
        "start_time": f"{tarih} 09:00"
    })
    assert res.status_code == 201


def test_mesai_bitis_siniri_uygun(client):
    tarih = yarin()
    # 60 dk hizmet 17:00'da baslayip 18:00'da biter
    res = client.post("/appointments", json={
        "customer_id": 1,
        "staff_id": 2,
        "service_id": 1,
        "start_time": f"{tarih} 17:00"
    })
    assert res.status_code == 201


def test_mesai_bitis_siniri_asimi(client):
    tarih = yarin()
    # 17:01'de baslarsa 18:01'e sarkar, reddedilmeli
    res = client.post("/appointments", json={
        "customer_id": 1,
        "staff_id": 2,
        "service_id": 1,
        "start_time": f"{tarih} 17:01"
    })
    assert res.status_code == 400