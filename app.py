from datetime import datetime, time, timedelta
from flask import Flask, jsonify, request
from database import get_db_connection, init_db


def create_app(db_path="beauty_center.db"):
    app = Flask(__name__)
    app.config["DB_PATH"] = db_path
    init_db(db_path)

    @app.route("/")
    def index():
        return jsonify({"message": "Güzellik Merkezi Yönetim Sistemi API Çalışıyor"})

    @app.route("/services", methods=["POST"])
    def add_service():
        data = request.get_json()
        name = data.get("name")
        duration = data.get("duration_minutes")
        price = data.get("price")

        if not name or duration is None or price is None:
            return jsonify({"error": "Eksik bilgi girdiniz"}), 400
        if duration <= 0 or price < 0:
            return jsonify({"error": "Süre 0'dan büyük, fiyat 0 veya pozitif olmalıdır"}), 400

        conn = get_db_connection(app.config["DB_PATH"])
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO services (name, duration_minutes, price) VALUES (?, ?, ?)",
            (name, duration, price),
        )
        conn.commit()
        service_id = cur.lastrowid
        conn.close()

        return jsonify({"id": service_id, "name": name}), 201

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

        # Mesai saatleri kontrolu (09:00 - 18:00)
        if start_dt.date() != end_dt.date() or start_dt.time() < time(9, 0) or end_dt.time() > time(18, 0):
            conn.close()
            return jsonify({"error": "Randevular 09:00 ile 18:00 arasinda olmali"}), 400

        # Uzmanin ayni saatte baska randevusu var mi kontrol et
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

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=True)