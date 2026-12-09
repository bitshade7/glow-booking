"""Glow Beauty Salon - small booking app used for LOCAL security testing only.
All data is generated sample data. Runs on 127.0.0.1 only.

Default mode is INTENTIONALLY VULNERABLE so findings can be demonstrated.
Run with SECURE=1 to enable the fixes (used for the retest).
"""
import os
import secrets
import sqlite3
from functools import wraps

from flask import Flask, abort, g, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

app = Flask(__name__)
app.secret_key = "local-test-only-not-a-real-secret"
DB = os.path.join(os.path.dirname(__file__), "glow.db")
SECURE = os.environ.get("SECURE") == "1"
if SECURE:  # cookie hardening (Secure flag needs HTTPS, so it is opt-in: COOKIE_SECURE=1)
    app.config.update(SESSION_COOKIE_SAMESITE="Lax",
                      SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE") == "1")


def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_):
    d = g.pop("db", None)
    if d:
        d.close()


@app.before_request
def server_side_session_check():
    # FIX (SECURE only): the cookie is only valid while its token exists in the database.
    if SECURE and "user_id" in session:
        ok = db().execute("SELECT 1 FROM active_sessions WHERE token=? AND user_id=?",
                          (session.get("token"), session["user_id"])).fetchone()
        if not ok:
            session.clear()


def login_required(f):
    @wraps(f)
    def wrapper(*a, **kw):
        if "user_id" not in session:
            if request.path.startswith("/api/"):
                return jsonify(error="login required"), 401
            return redirect(url_for("login"))
        return f(*a, **kw)
    return wrapper


def own_or_abort(owner_id):
    """FIX (SECURE only): customers may only open their own records. 404 (not 403) so
    the app does not confirm that someone else's ID exists. Denials are logged."""
    if SECURE and session["role"] == "customer" and owner_id != session["user_id"]:
        app.logger.warning("DENIED user=%s tried %s", session["user_id"], request.path)
        abort(404)


@app.route("/")
def index():
    return redirect(url_for("bookings"))


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        u = db().execute("SELECT * FROM users WHERE username = ?",
                         (request.form["username"],)).fetchone()
        if u and check_password_hash(u["password_hash"], request.form["password"]):
            session.clear()
            session.update(user_id=u["id"], role=u["role"], name=u["full_name"])
            if SECURE:
                token = secrets.token_hex(16)
                db().execute("INSERT INTO active_sessions VALUES (?,?)", (token, u["id"]))
                db().commit()
                session["token"] = token
            return redirect(url_for("bookings"))
        error = "Invalid username or password"
    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    if SECURE and session.get("token"):
        db().execute("DELETE FROM active_sessions WHERE token=?", (session["token"],))
        db().commit()
    session.clear()
    return redirect(url_for("login"))


@app.route("/bookings")
@login_required
def bookings():
    q = ("SELECT b.*, u.full_name FROM bookings b JOIN users u ON u.id=b.customer_id ")
    if session["role"] == "customer":
        rows = db().execute(q + "WHERE b.customer_id = ? ORDER BY b.slot", (session["user_id"],)).fetchall()
    else:
        rows = db().execute(q + "ORDER BY b.slot").fetchall()
    return render_template("bookings.html", rows=rows)


def load_booking(booking_id):
    row = db().execute(
        "SELECT b.*, u.full_name, u.phone, u.email FROM bookings b "
        "JOIN users u ON u.id=b.customer_id WHERE b.id = ?", (booking_id,)).fetchone()
    if row is None:
        abort(404)
    own_or_abort(row["customer_id"])      # missing in the vulnerable version
    return row


@app.route("/bookings/<int:booking_id>")
@login_required
def booking_detail(booking_id):
    return render_template("detail.html", b=load_booking(booking_id))


@app.route("/api/bookings/<int:booking_id>")
@login_required
def api_booking(booking_id):
    return jsonify(dict(load_booking(booking_id)))


@app.route("/clients/<int:client_id>")
@login_required
def client_record(client_id):
    row = db().execute("SELECT * FROM users WHERE id=? AND role='customer'", (client_id,)).fetchone()
    if row is None:
        abort(404)
    own_or_abort(row["id"])
    return render_template("client.html", c=row)


@app.route("/staff/dashboard")
@login_required
def staff_dashboard():
    if SECURE and session["role"] not in ("staff", "owner"):   # check missing in vulnerable version
        abort(403)
    clients = db().execute("SELECT * FROM users WHERE role='customer' ORDER BY id").fetchall()
    return render_template("staff_dashboard.html", clients=clients)


@app.route("/owner/revenue")
@login_required
def owner_revenue():
    if SECURE:
        if session["role"] != "owner":
            abort(403)
    elif session["role"] == "customer":   # weak check: blocks customers but lets staff through
        abort(403)
    rows = {"Revenue this month (fake)": "PKR 1,250,000", "Top service (fake)": "Bridal Makeup",
            "Staff payroll (fake)": "PKR 410,000"}
    return render_template("kv.html", title="Owner: revenue", rows=rows)


@app.route("/owner/settings")
@login_required
def owner_settings():
    if session["role"] != "owner":        # correct check (used as a passing control)
        abort(403)
    rows = {"Payment gateway key (fake)": "FAKE-KEY-0000-DEMO", "Owner phone (fake)": "0300-9999999"}
    return render_template("kv.html", title="Owner: settings", rows=rows)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
