from datetime import datetime, time, timedelta

from flask import Flask, jsonify, redirect, render_template, request, session, url_for

from database import get_db_connection, init_db


def create_app(db_path="beauty_center.db"):
    app = Flask(__name__)
    app.config["DB_PATH"] = db_path
    init_db(db_path)

    
    @app.route("/", methods=["GET"])
    def home():
        conn = get_db_connection(app.config["DB_PATH"])
        services = conn.execute("""
            SELECT 
                s.id,
                s.name,
                s.price,
                s.duration_minutes AS duration,
                ROUND(AVG(r.rating), 1) AS avg_rating,
                COUNT(r.id) AS review_count
            FROM services s
            LEFT JOIN reviews r ON s.id = r.service_id
            WHERE s.is_active = 1
            GROUP BY s.id
        """).fetchall()

        reviews = conn.execute("""
            SELECT r.id, r.rating, r.comment, r.created_at, s.name AS service_name
            FROM reviews r
            JOIN services s ON r.service_id = s.id
            ORDER BY r.created_at DESC
        """).fetchall()
        conn.close()

        return render_template("index.html", services=services, reviews=reviews)

    @app.route("/api/reviews", methods=["GET"])
    def list_reviews():
        conn = get_db_connection(app.config["DB_PATH"])
        rows = conn.execute("""
            SELECT id, user_id, service_id, rating, comment, created_at
            FROM reviews
            ORDER BY created_at DESC
        """).fetchall()
        conn.close()
        return jsonify([dict(row) for row in rows]), 200

    @app.route("/api/reviews", methods=["POST"])
    def create_review():
        data = request.get_json() or {}
        service_id = data.get("service_id")
        rating = data.get("rating")
        comment = data.get("comment", "").strip()
        user_id = data.get("user_id")

        if not service_id or rating is None:
            return jsonify({"error": "service_id ve rating zorunludur"}), 400

        if not isinstance(rating, int) or not (1 <= rating <= 5):
            return jsonify({"error": "rating 1 ile 5 arasinda tam sayi olmalidir"}), 400

        conn = get_db_connection(app.config["DB_PATH"])
        service = conn.execute(
            "SELECT id FROM services WHERE id = ?", (service_id,)
        ).fetchone()
        if not service:
            conn.close()
            return jsonify({"error": "Hizmet bulunamadi"}), 404

        cursor = conn.execute(
            "INSERT INTO reviews (user_id, service_id, rating, comment) VALUES (?, ?, ?, ?)",
            (user_id, service_id, rating, comment),
        )
        conn.commit()
        new_id = cursor.lastrowid
        conn.close()

        return jsonify({"id": new_id, "message": "Yorum eklendi"}), 201

    @app.route("/services", methods=["GET"])
    def get_services():
        conn = get_db_connection(app.config["DB_PATH"])
        cur = conn.cursor()
        cur.execute("SELECT id, name, duration_minutes, price, is_active FROM services WHERE is_active = 1")
        rows = [dict(row) for row in cur.fetchall()]
        conn.close()
        return jsonify(rows), 200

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

    @app.route("/services/<int:service_id>", methods=["PUT"])
    def update_service(service_id):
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
        cur.execute("SELECT id FROM services WHERE id = ?", (service_id,))
        if not cur.fetchone():
            conn.close()
            return jsonify({"error": "Hizmet bulunamadi"}), 404

        cur.execute(
            "UPDATE services SET name = ?, duration_minutes = ?, price = ? WHERE id = ?",
            (name, duration, price, service_id),
        )
        conn.commit()
        conn.close()
        return jsonify({"id": service_id, "name": name, "duration_minutes": duration, "price": price}), 200

    @app.route("/services/<int:service_id>", methods=["DELETE"])
    def delete_service(service_id):
        conn = get_db_connection(app.config["DB_PATH"])
        cur = conn.cursor()
        cur.execute("SELECT id FROM services WHERE id = ?", (service_id,))
        if not cur.fetchone():
            conn.close()
            return jsonify({"error": "Hizmet bulunamadi"}), 404

        cur.execute("UPDATE services SET is_active = 0 WHERE id = ?", (service_id,))
        conn.commit()
        conn.close()
        return jsonify({"message": "Hizmet pasife alindi"}), 200

    @app.route("/packages", methods=["POST"])
    def create_package():
        data = request.get_json()
        customer_id = data.get("customer_id")
        service_id = data.get("service_id")
        total_sessions = data.get("total_sessions")

        if not customer_id or not service_id or total_sessions is None:
            return jsonify({"error": "Eksik paket bilgisi"}), 400
        if total_sessions <= 0:
            return jsonify({"error": "Seans sayisi en az 1 olmali"}), 400

        conn = get_db_connection(app.config["DB_PATH"])
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO customer_packages (customer_id, service_id, total_sessions, remaining_sessions)
            VALUES (?, ?, ?, ?)
            """,
            (customer_id, service_id, total_sessions, total_sessions),
        )
        conn.commit()
        pkg_id = cur.lastrowid
        conn.close()

        return jsonify({
            "id": pkg_id,
            "customer_id": customer_id,
            "service_id": service_id,
            "total_sessions": total_sessions,
            "remaining_sessions": total_sessions,
        }), 201

    @app.route("/customers/<int:customer_id>/packages", methods=["GET"])
    def get_customer_packages(customer_id):
        conn = get_db_connection(app.config["DB_PATH"])
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id, customer_id, service_id, total_sessions, remaining_sessions
            FROM customer_packages
            WHERE customer_id = ?
            """,
            (customer_id,),
        )
        rows = [dict(row) for row in cur.fetchall()]
        conn.close()
        return jsonify(rows), 200

    @app.route("/appointments", methods=["POST"])
    def create_appointment():
        data = request.get_json()
        customer_id = data.get("customer_id")
        staff_id = data.get("staff_id")
        service_id = data.get("service_id")
        package_id = data.get("package_id")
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

        if package_id is not None:
            cur.execute(
                "SELECT * FROM customer_packages WHERE id = ? AND customer_id = ?",
                (package_id, customer_id),
            )
            pkg = cur.fetchone()
            if not pkg:
                conn.close()
                return jsonify({"error": "Paket bulunamadi"}), 404
            if pkg["remaining_sessions"] <= 0:
                conn.close()
                return jsonify({"error": "Pakette kalan seans hakki kalmamis"}), 400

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
            INSERT INTO appointments (customer_id, staff_id, service_id, package_id, start_time, end_time)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (customer_id, staff_id, service_id, package_id, start_str, end_str),
        )
        conn.commit()
        new_id = cur.lastrowid
        conn.close()

        return jsonify({
            "id": new_id,
            "staff_id": staff_id,
            "package_id": package_id,
            "start_time": start_str,
            "end_time": end_str,
            "status": "pending",
        }), 201

    @app.route("/appointments/<int:appointment_id>/status", methods=["PATCH"])
    def update_appointment_status(appointment_id):
        data = request.get_json()
        new_status = data.get("status")

        if new_status not in ("pending", "completed", "cancelled"):
            return jsonify({"error": "Gecersiz randevu durumu"}), 400

        conn = get_db_connection(app.config["DB_PATH"])
        cur = conn.cursor()

        cur.execute("SELECT * FROM appointments WHERE id = ?", (appointment_id,))
        appt = cur.fetchone()
        if not appt:
            conn.close()
            return jsonify({"error": "Randevu bulunamadi"}), 404

        if appt["status"] == "completed":
            conn.close()
            return jsonify({"error": "Tamamlanmis randevu tekrar guncellenemez"}), 400

        cur.execute("UPDATE appointments SET status = ? WHERE id = ?", (new_status, appointment_id))

        remaining = None
        if new_status == "completed":
            if appt["package_id"] is not None:
                cur.execute(
                    "SELECT id, remaining_sessions FROM customer_packages WHERE id = ? AND remaining_sessions > 0",
                    (appt["package_id"],),
                )
            else:
                cur.execute(
                    """
                    SELECT id, remaining_sessions FROM customer_packages
                    WHERE customer_id = ? AND service_id = ? AND remaining_sessions > 0
                    ORDER BY id ASC LIMIT 1
                    """,
                    (appt["customer_id"], appt["service_id"]),
                )
            pkg = cur.fetchone()
            if pkg:
                remaining = pkg["remaining_sessions"] - 1
                cur.execute(
                    "UPDATE customer_packages SET remaining_sessions = ? WHERE id = ?",
                    (remaining, pkg["id"]),
                )

        conn.commit()
        conn.close()

        return jsonify({
            "id": appointment_id,
            "status": new_status,
            "remaining_sessions": remaining,
        }), 200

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
    app.secret_key = "gizli-anahtar-guzellik-merkezi"

    @app.route("/login", methods=["GET", "POST"])
    def login_page():
        next_url = request.args.get("next") or url_for("home")
        error = None

        if request.method == "POST":
            email = request.form.get("email", "").strip()
            password = request.form.get("password", "").strip()
            next_url = request.form.get("next") or url_for("home")

            conn = get_db_connection(app.config["DB_PATH"])
            user = conn.execute(
                "SELECT id, email, password FROM users WHERE email = ?",
                (email,),
            ).fetchone()
            conn.close()

            if user and user["password"] == password:
                session["user_id"] = user["id"]
                return redirect(next_url)
            error = "E-posta veya şifre hatalı."

        return render_template("login.html", next_url=next_url, error=error)

    @app.route("/logout", methods=["GET"])
    def logout():
        session.clear()
        return redirect(url_for("home"))

    @app.route("/randevu-al/<int:service_id>", methods=["GET"])
    def randevu_al_page(service_id):
        if "user_id" not in session:
            return redirect(url_for("login_page", next=request.path))

        conn = get_db_connection(app.config["DB_PATH"])
        service = conn.execute(
            "SELECT id, name, duration_minutes AS duration, price FROM services WHERE id = ?",
            (service_id,),
        ).fetchone()
        conn.close()

        if not service:
            return "Hizmet bulunamadı", 404

        return render_template("randevu.html", service=service)
    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=True)