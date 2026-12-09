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

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=True)