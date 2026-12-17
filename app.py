from datetime import datetime, time, timedelta

from flask import Flask, jsonify, request

from database import get_db_connection, init_db


def create_app(db_path="beauty_center.db"):
    app = Flask(__name__)
    app.config["DB_PATH"] = db_path
    init_db(db_path)

    @app.route("/")
    def index():
        return jsonify({"mesaj": "Guzellik Merkezi Sistemi Calisiyor"}), 200


    @app.route("/services", methods=["GET"])
    def get_services():
        conn = get_db_connection(app.config["DB_PATH"])
        cursor = conn.cursor()
        cursor.execute("SELECT id, name, duration_minutes, price FROM services WHERE is_active = 1")
        rows = cursor.fetchall()
        conn.close()

        hizmet_listesi = []
        for row in rows:
            hizmet_listesi.append({
                "id": row["id"],
                "name": row["name"],
                "duration_minutes": row["duration_minutes"],
                "price": row["price"]
            })
        return jsonify(hizmet_listesi), 200

    @app.route("/services", methods=["POST"])
    def add_service():
        data = request.get_json()
        if not data:
            return jsonify({"hata": "JSON verisi gonderilmedi"}), 400

        name = data.get("name")
        duration = data.get("duration_minutes")
        price = data.get("price")

        if not name or duration is None or price is None:
            return jsonify({"hata": "Tum alanlar zorunludur"}), 400
        if duration <= 0 or price < 0:
            return jsonify({"hata": "Sure 0'dan buyuk, fiyat en az 0 olmalidir"}), 400

        conn = get_db_connection(app.config["DB_PATH"])
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO services (name, duration_minutes, price) VALUES (?, ?, ?)",
            (name, duration, price),
        )
        conn.commit()
        yeni_id = cursor.lastrowid
        conn.close()

        return jsonify({"id": yeni_id, "name": name, "mesaj": "Hizmet eklendi"}), 201

    @app.route("/services/<int:service_id>", methods=["PUT"])
    def update_service(service_id):
        data = request.get_json()
        if not data:
            return jsonify({"hata": "JSON verisi gonderilmedi"}), 400

        name = data.get("name")
        duration = data.get("duration_minutes")
        price = data.get("price")

        if not name or duration is None or price is None:
            return jsonify({"hata": "Tum alanlar zorunludur"}), 400
        if duration <= 0 or price < 0:
            return jsonify({"hata": "Sure 0'dan buyuk, fiyat en az 0 olmalidir"}), 400

        conn = get_db_connection(app.config["DB_PATH"])
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE services SET name = ?, duration_minutes = ?, price = ? WHERE id = ? AND is_active = 1",
            (name, duration, price, service_id),
        )
        conn.commit()
        etkilenen_satir = cursor.rowcount
        conn.close()

        if etkilenen_satir == 0:
            return jsonify({"hata": "Guncellenecek hizmet bulunamadi"}), 404
        return jsonify({"id": service_id, "name": name, "mesaj": "Hizmet guncellendi"}), 200

    @app.route("/services/<int:service_id>", methods=["DELETE"])
    def delete_service(service_id):
        conn = get_db_connection(app.config["DB_PATH"])
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE services SET is_active = 0 WHERE id = ? AND is_active = 1",
            (service_id,),
        )
        conn.commit()
        etkilenen_satir = cursor.rowcount
        conn.close()

        if etkilenen_satir == 0:
            return jsonify({"hata": "Silinecek hizmet bulunamadi"}), 404
        return jsonify({"mesaj": "Hizmet pasife alindi"}), 200

    
    @app.route("/appointments", methods=["POST"])
    def create_appointment():
        data = request.get_json()
        customer_id = data.get("customer_id")
        staff_id = data.get("staff_id")
        service_id = data.get("service_id")
        start_str = data.get("start_time")

        if not customer_id or not staff_id or not service_id or not start_str:
            return jsonify({"error": "Eksik randevu bilgisi"}), 400

        try:
            start_dt = datetime.strptime(start_str, "%Y-%m-%d %H:%M")
        except ValueError:
            return jsonify({"error": "Tarih formati YYYY-MM-DD HH:MM olmali"}), 400

        if start_dt <= datetime.now():
            return jsonify({"error": "Gecmis tarihe randevu alinamaz"}), 400

        conn = get_db_connection(app.config["DB_PATH"])
        cur = conn.cursor()

        cur.execute("SELECT duration_minutes FROM services WHERE id = ? AND is_active = 1", (service_id,))
        service = cur.fetchone()
        if not service:
            conn.close()
            return jsonify({"error": "Hizmet bulunamadi"}), 404

        end_dt = start_dt + timedelta(minutes=service["duration_minutes"])
        end_str = end_dt.strftime("%Y-%m-%d %H:%M")

        if start_dt.date() != end_dt.date() or start_dt.time() < time(9, 0) or end_dt.time() > time(18, 0):
            conn.close()
            return jsonify({"error": "Randevular 09:00 ile 18:00 arasinda olmali"}), 400

        cur.execute(
            """
            SELECT id FROM appointments
            WHERE staff_id = ? AND status != 'cancelled'
            AND start_time < ? AND end_time > ?
            """,
            (staff_id, end_str, start_str),
        )
        if cur.fetchone():
            conn.close()
            return jsonify({"error": "Uzman bu saatte dolu"}), 409

        cur.execute(
            """
            INSERT INTO appointments (customer_id, staff_id, service_id, start_time, end_time)
            VALUES (?, ?, ?, ?, ?)
            """,
            (customer_id, staff_id, service_id, start_str, end_str),
        )
        conn.commit()
        new_id = cur.lastrowid
        conn.close()

        return jsonify({
            "id": new_id,
            "staff_id": staff_id,
            "start_time": start_str,
            "end_time": end_str,
            "status": "pending",
        }), 201

    @app.route("/staff", methods=["GET"])
    def get_staff():
        conn = get_db_connection(app.config["DB_PATH"])
        cursor = conn.cursor()
        cursor.execute("SELECT id, full_name, specialty FROM staff WHERE is_active = 1")
        rows = cursor.fetchall()
        conn.close()

        personel_listesi = []
        for row in rows:
            personel_listesi.append({
                "id": row["id"],
                "full_name": row["full_name"],
                "specialty": row["specialty"]
            })
        return jsonify(personel_listesi), 200

    @app.route("/staff", methods=["POST"])
    def add_staff():
        data = request.get_json()
        if not data:
            return jsonify({"hata": "JSON verisi gonderilmedi"}), 400

        full_name = data.get("full_name")
        specialty = data.get("specialty")

        if not full_name or not specialty:
            return jsonify({"hata": "Ad soyad ve uzmanlik alani zorunludur"}), 400

        conn = get_db_connection(app.config["DB_PATH"])
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO staff (full_name, specialty) VALUES (?, ?)",
            (full_name, specialty),
        )
        conn.commit()
        yeni_id = cursor.lastrowid
        conn.close()

        return jsonify({
            "id": yeni_id,
            "full_name": full_name,
            "specialty": specialty,
            "mesaj": "Personel eklendi"
        }), 201
    
    @app.route("/staff/<int:staff_id>/services", methods=["POST"])
    def assign_service_to_staff(staff_id):
        data = request.get_json()
        if not data or not data.get("service_id"):
            return jsonify({"hata": "service_id zorunludur"}), 400

        service_id = data.get("service_id")
        conn = get_db_connection(app.config["DB_PATH"])
        cursor = conn.cursor()

        
        cursor.execute("SELECT specialty FROM staff WHERE id = ? AND is_active = 1", (staff_id,))
        staff = cursor.fetchone()
        if not staff:
            conn.close()
            return jsonify({"hata": "Personel bulunamadi"}), 404

        
        cursor.execute("SELECT name FROM services WHERE id = ? AND is_active = 1", (service_id,))
        service = cursor.fetchone()
        if not service:
            conn.close()
            return jsonify({"hata": "Hizmet bulunamadi"}), 404

        
        if staff["specialty"].lower() not in service["name"].lower():
            conn.close()
            return jsonify({"hata": "Personelin uzmanlik alani bu hizmet icin uygun degil"}), 400

        
        cursor.execute(
            "INSERT OR IGNORE INTO staff_services (staff_id, service_id) VALUES (?, ?)",
            (staff_id, service_id),
        )
        conn.commit()
        conn.close()

        return jsonify({"mesaj": "Hizmet personele basariyla atandi"}), 201
    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=True)