"""Glow Beauty Salon - small booking app used for a LOCAL security test.

All data is generated sample data. Run on 127.0.0.1 only.

The booking detail route is intentionally vulnerable (IDOR) by default so the
test can demonstrate it. Set SECURE=1 to enable the ownership check (the fix).
"""
import os
import sqlite3
from flask import Flask, g, redirect, render_template, request, session, url_for, abort
from werkzeug.security import check_password_hash

app = Flask(__name__)
app.secret_key = "local-test-only-not-a-real-secret"
DB = os.path.join(os.path.dirname(__file__), "glow.db")
SECURE = os.environ.get("SECURE") == "1"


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


def login_required(f):
    from functools import wraps

    @wraps(f)
    def wrapper(*a, **kw):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return f(*a, **kw)

    return wrapper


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
            return redirect(url_for("bookings"))
        error = "Invalid username or password"
    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/bookings")
@login_required
def bookings():
    if session["role"] == "staff":
        rows = db().execute(
            "SELECT b.*, u.full_name FROM bookings b JOIN users u ON u.id=b.customer_id "
            "ORDER BY b.slot").fetchall()
    else:
        rows = db().execute(
            "SELECT b.*, u.full_name FROM bookings b JOIN users u ON u.id=b.customer_id "
            "WHERE b.customer_id = ? ORDER BY b.slot", (session["user_id"],)).fetchall()
    return render_template("bookings.html", rows=rows)


@app.route("/bookings/<int:booking_id>")
@login_required
def booking_detail(booking_id):
    row = db().execute(
        "SELECT b.*, u.full_name, u.phone, u.email FROM bookings b "
        "JOIN users u ON u.id=b.customer_id WHERE b.id = ?", (booking_id,)).fetchone()
    if row is None:
        abort(404)
    # FIX (only when SECURE=1): customers may only open their own bookings.
    if SECURE and session["role"] == "customer" and row["customer_id"] != session["user_id"]:
        abort(403)
    # VULNERABLE by default: any logged-in user can open any booking id.
    return render_template("detail.html", b=row)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
