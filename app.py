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
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO services (name, duration_minutes, price) VALUES (?, ?, ?)",
            (name, duration, price),
        )
        conn.commit()
        service_id = cursor.lastrowid
        conn.close()

        return jsonify({"id": service_id, "name": name}), 201

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=True)