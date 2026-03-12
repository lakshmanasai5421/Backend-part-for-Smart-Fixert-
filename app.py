"""
SmartFixers-BEapp  —  Pure REST API Backend
Flask app that serves JSON only. Deploy to Azure Web App (Python 3.12).
Frontend (SmartFixers-FEapp) calls these endpoints via fetch().
"""

from flask import Flask, request, jsonify, session
from flask_cors import CORS
from config import Config
from database import get_connection, hash_password, init_db
from functools import wraps
import re

app = Flask(__name__)
app.config.from_object(Config)

# Allow the FE app origin — update with your actual FE URL after deploy
CORS(app, supports_credentials=True, origins=[
    "https://smartfixers-feapp.azurewebsites.net",
    "http://localhost:5001",   # local FE dev
    "http://127.0.0.1:5001",
])

# ── Decorators ────────────────────────────────────────────────────────────────

def login_required(f):
    @wraps(f)
    def dec(*a, **kw):
        if "user_id" not in session:
            return jsonify({"error": "Unauthorized", "code": 401}), 401
        return f(*a, **kw)
    return dec

def admin_required(f):
    @wraps(f)
    def dec(*a, **kw):
        if session.get("role") != "admin":
            return jsonify({"error": "Forbidden", "code": 403}), 403
        return f(*a, **kw)
    return dec

def ok(data=None, msg="success", **kw):
    payload = {"status": "ok", "message": msg}
    if data is not None:
        payload["data"] = data
    payload.update(kw)
    return jsonify(payload)

def err(msg, code=400):
    return jsonify({"status": "error", "message": msg}), code

# ── Health ────────────────────────────────────────────────────────────────────

@app.route("/api/health")
def health():
    return ok(msg="SmartFixers API is running 🚀")

# ── Auth ──────────────────────────────────────────────────────────────────────

@app.route("/api/auth/signup", methods=["POST"])
def signup():
    d = request.get_json() or {}
    name     = (d.get("name")     or "").strip()
    email    = (d.get("email")    or "").strip().lower()
    phone    = (d.get("phone")    or "").strip()
    password = d.get("password")  or ""
    if not all([name, email, phone, password]):
        return err("All fields are required.")
    if not re.match(r"[^@]+@[^@]+\.[^@]+", email):
        return err("Invalid email format.")
    if len(password) < 6:
        return err("Password must be at least 6 characters.")
    try:
        conn = get_connection(); cur = conn.cursor()
        cur.execute("SELECT id FROM Users WHERE email=?", (email,))
        if cur.fetchone():
            conn.close(); return err("Email already registered.")
        cur.execute(
            "INSERT INTO Users (name,email,password,phone,role) VALUES (?,?,?,?,?)",
            (name, email, hash_password(password), phone, "user"))
        conn.commit(); conn.close()
        return ok(msg="Account created successfully.")
    except Exception as e:
        return err(f"DB error: {e}", 500)

@app.route("/api/auth/login", methods=["POST"])
def login():
    d = request.get_json() or {}
    email    = (d.get("email")    or "").strip().lower()
    password = d.get("password")  or ""
    if not email or not password:
        return err("Email and password are required.")
    try:
        conn = get_connection(); cur = conn.cursor()
        cur.execute(
            "SELECT id,name,email,role FROM Users WHERE email=? AND password=? AND active=1",
            (email, hash_password(password)))
        user = cur.fetchone(); conn.close()
        if not user:
            return err("Invalid credentials.", 401)
        session["user_id"] = user[0]
        session["name"]    = user[1]
        session["email"]   = user[2]
        session["role"]    = user[3]
        return ok({"id":user[0],"name":user[1],"email":user[2],"role":user[3]},
                  msg="Logged in successfully.")
    except Exception as e:
        return err(f"DB error: {e}", 500)

@app.route("/api/auth/logout", methods=["POST"])
def logout():
    session.clear()
    return ok(msg="Logged out.")

@app.route("/api/auth/me")
@login_required
def me():
    return ok({"user_id": session["user_id"], "name": session["name"],
               "email": session["email"], "role": session["role"]})

# ── Profile ───────────────────────────────────────────────────────────────────

@app.route("/api/profile", methods=["GET","PUT"])
@login_required
def profile():
    if request.method == "GET":
        try:
            conn = get_connection(); cur = conn.cursor()
            cur.execute("SELECT name,email,phone,created FROM Users WHERE id=?",
                        (session["user_id"],))
            r = cur.fetchone(); conn.close()
            return ok({"name":r[0],"email":r[1],"phone":r[2],"created":str(r[3])})
        except Exception as e:
            return err(str(e), 500)
    d = request.get_json() or {}
    try:
        conn = get_connection(); cur = conn.cursor()
        cur.execute("UPDATE Users SET name=?,phone=? WHERE id=?",
                    (d.get("name"), d.get("phone"), session["user_id"]))
        conn.commit(); conn.close()
        session["name"] = d.get("name", session["name"])
        return ok(msg="Profile updated.")
    except Exception as e:
        return err(str(e), 500)

# ── Car brands & models ───────────────────────────────────────────────────────

@app.route("/api/car/brands")
@login_required
def car_brands():
    try:
        conn = get_connection(); cur = conn.cursor()
        cur.execute("SELECT id,brand_name FROM CarBrands ORDER BY brand_name")
        brands = [{"id":r[0],"name":r[1]} for r in cur.fetchall()]
        conn.close()
        return ok(brands)
    except Exception as e:
        return err(str(e), 500)

@app.route("/api/car/models/<int:brand_id>")
@login_required
def car_models(brand_id):
    try:
        conn = get_connection(); cur = conn.cursor()
        cur.execute("SELECT id,model_name FROM CarModels WHERE brand_id=?", (brand_id,))
        models = [{"id":r[0],"name":r[1]} for r in cur.fetchall()]
        conn.close()
        return ok(models)
    except Exception as e:
        return err(str(e), 500)

# ── Bike brands & models ──────────────────────────────────────────────────────

@app.route("/api/bike/brands")
@login_required
def bike_brands():
    try:
        conn = get_connection(); cur = conn.cursor()
        cur.execute("SELECT id,brand_name FROM BikeBrands ORDER BY brand_name")
        brands = [{"id":r[0],"name":r[1]} for r in cur.fetchall()]
        conn.close()
        return ok(brands)
    except Exception as e:
        return err(str(e), 500)

@app.route("/api/bike/models/<int:brand_id>")
@login_required
def bike_models(brand_id):
    try:
        conn = get_connection(); cur = conn.cursor()
        cur.execute("SELECT id,model_name FROM BikeModels WHERE brand_id=?", (brand_id,))
        models = [{"id":r[0],"name":r[1]} for r in cur.fetchall()]
        conn.close()
        return ok(models)
    except Exception as e:
        return err(str(e), 500)

# ── Services ──────────────────────────────────────────────────────────────────

@app.route("/api/services/<vehicle_type>")
@login_required
def services(vehicle_type):
    if vehicle_type not in ("car","bike"):
        return err("Invalid vehicle type.")
    try:
        conn = get_connection(); cur = conn.cursor()
        cur.execute("SELECT id,service_name,price FROM Services WHERE vehicle_type=?",
                    (vehicle_type,))
        svcs = [{"id":r[0],"name":r[1],"price":float(r[2])} for r in cur.fetchall()]
        conn.close()
        return ok(svcs)
    except Exception as e:
        return err(str(e), 500)

# ── Drivers ───────────────────────────────────────────────────────────────────

@app.route("/api/drivers")
@login_required
def drivers():
    try:
        conn = get_connection(); cur = conn.cursor()
        cur.execute("""SELECT id,name,experience,rating,price_per_hour,languages
                       FROM Drivers WHERE availability=1""")
        drivers = [{"id":r[0],"name":r[1],"experience":r[2],"rating":float(r[3]),
                    "price_per_hour":float(r[4]),"languages":r[5]}
                   for r in cur.fetchall()]
        conn.close()
        return ok(drivers)
    except Exception as e:
        return err(str(e), 500)

# ── Bookings ──────────────────────────────────────────────────────────────────

@app.route("/api/bookings", methods=["GET","POST"])
@login_required
def bookings():
    if request.method == "GET":
        try:
            conn = get_connection(); cur = conn.cursor()
            cur.execute("""
                SELECT id,service_type,vehicle_brand,vehicle_model,service_name,
                       booking_date,booking_time,status,price,visit_type,notes,created
                FROM Bookings WHERE user_id=? ORDER BY created DESC
            """, (session["user_id"],))
            rows = cur.fetchall()
            conn.close()
            return ok([{
                "id":r[0],"service_type":r[1],"vehicle_brand":r[2],"vehicle_model":r[3],
                "service_name":r[4],"booking_date":str(r[5]) if r[5] else "",
                "booking_time":str(r[6]) if r[6] else "","status":r[7],
                "price":float(r[8]) if r[8] else 0,"visit_type":r[9],
                "notes":r[10],"created":str(r[11])
            } for r in rows])
        except Exception as e:
            return err(str(e), 500)

    # POST — create booking
    d = request.get_json() or {}
    try:
        conn = get_connection(); cur = conn.cursor()
        cur.execute("""
            INSERT INTO Bookings
              (user_id,service_type,vehicle_brand,vehicle_model,service_name,
               booking_date,booking_time,visit_type,pickup_location,drop_location,
               status,price,notes)
            VALUES (?,?,?,?,?,?,?,?,?,?,'pending',?,?)
        """, (
            session["user_id"],
            d.get("service_type"),  d.get("vehicle_brand"), d.get("vehicle_model"),
            d.get("service_name"),  d.get("booking_date"),  d.get("booking_time"),
            d.get("visit_type"),    d.get("pickup_location"), d.get("drop_location"),
            d.get("price",0),       d.get("notes","")
        ))
        conn.commit(); conn.close()
        return ok(msg="Booking created successfully.", code=201), 201
    except Exception as e:
        return err(str(e), 500)

@app.route("/api/bookings/<int:bid>/cancel", methods=["POST"])
@login_required
def cancel_booking(bid):
    try:
        conn = get_connection(); cur = conn.cursor()
        cur.execute(
            "UPDATE Bookings SET status='cancelled' WHERE id=? AND user_id=? AND status='pending'",
            (bid, session["user_id"]))
        if cur.rowcount == 0:
            conn.close(); return err("Cannot cancel this booking.")
        conn.commit(); conn.close()
        return ok(msg="Booking cancelled.")
    except Exception as e:
        return err(str(e), 500)

@app.route("/api/bookings/stats")
@login_required
def booking_stats():
    try:
        conn = get_connection(); cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM Bookings WHERE user_id=?", (session["user_id"],))
        total = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM Bookings WHERE user_id=? AND status='completed'", (session["user_id"],))
        completed = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM Bookings WHERE user_id=? AND status='pending'", (session["user_id"],))
        pending = cur.fetchone()[0]
        conn.close()
        return ok({"total":total,"completed":completed,"pending":pending})
    except Exception as e:
        return err(str(e), 500)

# ── AI / Smart ────────────────────────────────────────────────────────────────

@app.route("/api/ai/detect", methods=["POST"])
@login_required
def ai_detect():
    d = request.get_json() or {}
    problem = (d.get("problem") or "").lower()
    rules = {
        "noise": "Brake Service or Engine Inspection",
        "brake": "Brake Service",
        "engine": "Engine Repair",
        "oil": "Oil Change",
        "battery": "Battery Replacement",
        "ac": "AC Repair",
        "air": "AC Repair",
        "tyre": "Tyre Replacement",
        "flat": "Tyre Replacement",
        "wheel": "Wheel Alignment",
        "transmission": "Transmission Repair",
        "clutch": "Clutch Replacement",
        "chain": "Chain Adjustment",
        "start": "Battery Replacement or Engine Inspection",
        "smoke": "Engine Repair — urgent",
        "overheat": "Radiator / Coolant Service",
        "leak": "Engine Inspection — fluid leak",
        "wiper": "Electrical Service",
        "light": "Electrical Service",
        "vibration": "Wheel Balancing & Alignment",
        "suspension": "Suspension Check",
    }
    suggestions = list({v for k, v in rules.items() if k in problem})
    if not suggestions:
        suggestions = ["General Inspection — describe more details for a precise suggestion"]
    return ok(suggestions)

@app.route("/api/ai/chat", methods=["POST"])
@login_required
def ai_chat():
    d = request.get_json() or {}
    msg = (d.get("message") or "").lower().strip()
    responses = {
        "hello": "Hi! I'm FixBot 🤖 — your Smart Fixers assistant. Ask me anything!",
        "hi": "Hello! How can I help you today? Try asking about services, prices, or bookings.",
        "book": "Go to Car, Bike, or Driver booking from the menu. I'll help you pick the right service!",
        "price": "Prices start from ₹300 for bike oil change, ₹500 for car inspection. Want a specific estimate?",
        "cost": "Tell me which service you need and I'll give you an instant cost estimate!",
        "mechanic": "We have 5★ certified mechanics with 4–10 years experience. All verified!",
        "driver": "Drivers available from ₹130/hr. Hourly, daily, or weekly options!",
        "cancel": "Cancel any pending booking from the Bookings page. It's free to cancel!",
        "home": "Yes! We offer home visits. Select 'Home Visit' when booking.",
        "emergency": "For emergency drivers, choose 'Emergency Driver' in the Driver Booking page.",
        "time": "Most services are available same-day or next-day. Select your preferred date when booking.",
        "warranty": "All services come with a 30-day service warranty. Contact us if issues arise.",
        "payment": "Payment is collected at the time of service — cash or online.",
    }
    reply = "I'm not sure about that. Try asking about bookings, pricing, mechanics, or drivers! 😊"
    for key, resp in responses.items():
        if key in msg:
            reply = resp; break
    return ok({"reply": reply})

# ── Admin ─────────────────────────────────────────────────────────────────────

@app.route("/api/admin/stats")
@admin_required
def admin_stats():
    try:
        conn = get_connection(); cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM Bookings"); total_b = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM Users WHERE role='user'"); total_u = cur.fetchone()[0]
        cur.execute("SELECT ISNULL(SUM(price),0) FROM Bookings WHERE status='completed'")
        revenue = float(cur.fetchone()[0])
        cur.execute("SELECT COUNT(*) FROM Mechanics WHERE availability=1"); mech_a = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM Drivers WHERE availability=1"); driv_a = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM Bookings WHERE status='pending'"); pending = cur.fetchone()[0]
        conn.close()
        return ok({"total_bookings":total_b,"total_users":total_u,"revenue":revenue,
                   "mechanics_available":mech_a,"drivers_available":driv_a,
                   "pending_bookings":pending})
    except Exception as e:
        return err(str(e), 500)

@app.route("/api/admin/bookings")
@admin_required
def admin_bookings():
    try:
        conn = get_connection(); cur = conn.cursor()
        cur.execute("""
            SELECT b.id,u.name,b.service_type,b.vehicle_brand,b.vehicle_model,
                   b.service_name,b.booking_date,b.booking_time,b.status,b.price,
                   b.visit_type,b.created
            FROM Bookings b JOIN Users u ON b.user_id=u.id
            ORDER BY b.created DESC
        """)
        rows = cur.fetchall(); conn.close()
        return ok([{"id":r[0],"user":r[1],"service_type":r[2],"vehicle_brand":r[3],
                    "vehicle_model":r[4],"service_name":r[5],
                    "booking_date":str(r[6]) if r[6] else "",
                    "booking_time":str(r[7]) if r[7] else "",
                    "status":r[8],"price":float(r[9]) if r[9] else 0,
                    "visit_type":r[10],"created":str(r[11])} for r in rows])
    except Exception as e:
        return err(str(e), 500)

@app.route("/api/admin/bookings/<int:bid>/status", methods=["PUT"])
@admin_required
def admin_update_booking(bid):
    d = request.get_json() or {}
    status = d.get("status")
    if status not in ("pending","confirmed","completed","cancelled"):
        return err("Invalid status.")
    try:
        conn = get_connection(); cur = conn.cursor()
        cur.execute("UPDATE Bookings SET status=? WHERE id=?", (status, bid))
        conn.commit(); conn.close()
        return ok(msg="Status updated.")
    except Exception as e:
        return err(str(e), 500)

@app.route("/api/admin/users")
@admin_required
def admin_users():
    try:
        conn = get_connection(); cur = conn.cursor()
        cur.execute("SELECT id,name,email,phone,role,created,active FROM Users ORDER BY created DESC")
        users = [{"id":r[0],"name":r[1],"email":r[2],"phone":r[3],"role":r[4],
                  "created":str(r[5]),"active":bool(r[6])} for r in cur.fetchall()]
        conn.close()
        return ok(users)
    except Exception as e:
        return err(str(e), 500)

@app.route("/api/admin/users/<int:uid>/toggle", methods=["PUT"])
@admin_required
def admin_toggle_user(uid):
    try:
        conn = get_connection(); cur = conn.cursor()
        cur.execute("UPDATE Users SET active=1-active WHERE id=?", (uid,))
        conn.commit(); conn.close()
        return ok(msg="User status toggled.")
    except Exception as e:
        return err(str(e), 500)

@app.route("/api/admin/mechanics", methods=["GET","POST"])
@admin_required
def admin_mechanics():
    if request.method == "GET":
        try:
            conn = get_connection(); cur = conn.cursor()
            cur.execute("SELECT id,name,specialization,rating,availability,phone,experience FROM Mechanics")
            mech = [{"id":r[0],"name":r[1],"specialization":r[2],"rating":float(r[3]),
                     "availability":bool(r[4]),"phone":r[5],"experience":r[6]}
                    for r in cur.fetchall()]
            conn.close()
            return ok(mech)
        except Exception as e:
            return err(str(e), 500)
    d = request.get_json() or {}
    try:
        conn = get_connection(); cur = conn.cursor()
        cur.execute(
            "INSERT INTO Mechanics (name,specialization,rating,availability,phone,experience) VALUES (?,?,?,?,?,?)",
            (d.get("name"), d.get("specialization"), d.get("rating",4.5),
             1 if d.get("availability", True) else 0,
             d.get("phone"), d.get("experience",1)))
        conn.commit(); conn.close()
        return ok(msg="Mechanic added.")
    except Exception as e:
        return err(str(e), 500)

@app.route("/api/admin/mechanics/<int:mid>", methods=["DELETE"])
@admin_required
def admin_delete_mechanic(mid):
    try:
        conn = get_connection(); cur = conn.cursor()
        cur.execute("DELETE FROM Mechanics WHERE id=?", (mid,))
        conn.commit(); conn.close()
        return ok(msg="Mechanic deleted.")
    except Exception as e:
        return err(str(e), 500)

@app.route("/api/admin/drivers", methods=["GET","POST"])
@admin_required
def admin_drivers():
    if request.method == "GET":
        try:
            conn = get_connection(); cur = conn.cursor()
            cur.execute("SELECT id,name,experience,rating,price_per_hour,availability,phone,languages FROM Drivers")
            drvs = [{"id":r[0],"name":r[1],"experience":r[2],"rating":float(r[3]),
                     "price_per_hour":float(r[4]),"availability":bool(r[5]),
                     "phone":r[6],"languages":r[7]} for r in cur.fetchall()]
            conn.close()
            return ok(drvs)
        except Exception as e:
            return err(str(e), 500)
    d = request.get_json() or {}
    try:
        conn = get_connection(); cur = conn.cursor()
        cur.execute(
            "INSERT INTO Drivers (name,experience,rating,price_per_hour,availability,phone,languages) VALUES (?,?,?,?,?,?,?)",
            (d.get("name"), d.get("experience",1), d.get("rating",4.5),
             d.get("price_per_hour",150), 1, d.get("phone"),
             d.get("languages","English, Hindi")))
        conn.commit(); conn.close()
        return ok(msg="Driver added.")
    except Exception as e:
        return err(str(e), 500)

@app.route("/api/admin/drivers/<int:did>", methods=["DELETE"])
@admin_required
def admin_delete_driver(did):
    try:
        conn = get_connection(); cur = conn.cursor()
        cur.execute("DELETE FROM Drivers WHERE id=?", (did,))
        conn.commit(); conn.close()
        return ok(msg="Driver deleted.")
    except Exception as e:
        return err(str(e), 500)

@app.route("/api/admin/services")
@admin_required
def admin_services():
    try:
        conn = get_connection(); cur = conn.cursor()
        cur.execute("SELECT id,vehicle_type,service_name,price FROM Services ORDER BY vehicle_type")
        svcs = [{"id":r[0],"vehicle_type":r[1],"service_name":r[2],"price":float(r[3])}
                for r in cur.fetchall()]
        conn.close()
        return ok(svcs)
    except Exception as e:
        return err(str(e), 500)

@app.route("/api/admin/services/<int:sid>", methods=["PUT"])
@admin_required
def admin_update_service(sid):
    d = request.get_json() or {}
    try:
        conn = get_connection(); cur = conn.cursor()
        cur.execute("UPDATE Services SET price=? WHERE id=?", (d.get("price"), sid))
        conn.commit(); conn.close()
        return ok(msg="Price updated.")
    except Exception as e:
        return err(str(e), 500)

# ── Entry ─────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    try:
        init_db()
    except Exception as e:
        print(f"⚠️  DB init skipped: {e}")
    app.run(debug=False, host="0.0.0.0", port=5000)
