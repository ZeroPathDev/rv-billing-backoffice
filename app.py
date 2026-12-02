"""Billing back-office: staff sign in with a session cookie to manage customers and invoices."""
import os
import sqlite3
from functools import wraps
from pathlib import Path

from flask import Flask, abort, g, jsonify, request, send_file, session
from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR = Path(__file__).resolve().parent
REPORTS_DIR = BASE_DIR / "reports"
DATABASE_PATH = os.environ.get("DATABASE_PATH", str(BASE_DIR / "backoffice.db"))

app = Flask(__name__)
# Staff accounts are provisioned by the operator, never by self-registration.
app.secret_key = os.environ["SESSION_SECRET"]
ADMIN_PASSWORD = os.environ["ADMIN_PASSWORD"]
SUPPORT_PASSWORD = os.environ["SUPPORT_PASSWORD"]
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")


def db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def init_db():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.executescript((BASE_DIR / "schema.sql").read_text())
    staff = [
        ("admin", ADMIN_PASSWORD, "admin", None),
        ("support-emea", SUPPORT_PASSWORD, "support", "EMEA"),
        ("support-amer", SUPPORT_PASSWORD, "support", "AMER"),
    ]
    for username, password, role, region in staff:
        connection.execute(
            "INSERT OR REPLACE INTO staff (username, password_hash, role, region) VALUES (?, ?, ?, ?)",
            (username, generate_password_hash(password), role, region),
        )
    connection.commit()
    connection.close()


def current_staff():
    username = session.get("username")
    if username is None:
        return None
    return db().execute("SELECT * FROM staff WHERE username = ?", (username,)).fetchone()


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        staff = current_staff()
        if staff is None:
            return jsonify(error="Sign-in required"), 401
        g.staff = staff
        return view(*args, **kwargs)

    return wrapped


def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if g.staff["role"] != "admin":
            return jsonify(error="Administrator role required"), 403
        return view(*args, **kwargs)

    return wrapped


@app.get("/healthz")
def healthz():
    return jsonify(service="backoffice", ready=True)


@app.post("/login")
def login():
    body = request.get_json(silent=True) or {}
    staff = db().execute(
        "SELECT * FROM staff WHERE username = ?", (str(body.get("username", "")),)
    ).fetchone()
    if staff is None or not check_password_hash(staff["password_hash"], str(body.get("password", ""))):
        return jsonify(error="Sign-in failed"), 401
    session.clear()
    session["username"] = staff["username"]
    return jsonify(username=staff["username"], role=staff["role"], region=staff["region"])


@app.post("/logout")
@login_required
def logout():
    session.clear()
    return jsonify(signedOut=True)


@app.get("/api/me")
@login_required
def me():
    return jsonify(username=g.staff["username"], role=g.staff["role"], region=g.staff["region"])


@app.get("/api/customers")
@login_required
def list_customers():
    # Support agents work one region; administrators see every region.
    if g.staff["role"] == "admin":
        rows = db().execute("SELECT id, name, region FROM customers ORDER BY id").fetchall()
    else:
        rows = db().execute(
            "SELECT id, name, region FROM customers WHERE region = ? ORDER BY id", (g.staff["region"],)
        ).fetchall()
    return jsonify(customers=[dict(row) for row in rows])


@app.get("/api/customers/search")
@login_required
def search_customers():
    term = request.args.get("q", "")
    query = "SELECT id, name, region FROM customers WHERE name LIKE '%" + term + "%' ORDER BY id"
    rows = db().execute(query).fetchall()
    return jsonify(customers=[dict(row) for row in rows])


@app.get("/api/invoices/<int:invoice_id>")
@login_required
def get_invoice(invoice_id):
    row = db().execute(
        "SELECT i.id, i.customer_id, i.amount_cents, i.card_last4, i.billing_email, c.region "
        "FROM invoices i JOIN customers c ON c.id = i.customer_id WHERE i.id = ?",
        (invoice_id,),
    ).fetchone()
    if row is None:
        abort(404)
    return jsonify(invoice=dict(row))


@app.post("/api/invoices/<int:invoice_id>/refund")
@login_required
def refund_invoice(invoice_id):
    body = request.get_json(silent=True) or {}
    amount = int(body.get("amount_cents", 0))
    row = db().execute("SELECT amount_cents, refunded_cents FROM invoices WHERE id = ?", (invoice_id,)).fetchone()
    if row is None:
        abort(404)
    db().execute("UPDATE invoices SET refunded_cents = refunded_cents + ? WHERE id = ?", (amount, invoice_id))
    db().commit()
    return jsonify(invoiceId=invoice_id, refundedCents=row["refunded_cents"] + amount)


@app.get("/api/admin/staff")
@admin_required
def list_staff():
    rows = db().execute("SELECT username, role, region FROM staff ORDER BY username").fetchall()
    return jsonify(staff=[dict(row) for row in rows])


@app.post("/api/admin/staff")
@login_required
def create_staff():
    body = request.get_json(silent=True) or {}
    username = str(body.get("username", ""))
    password = str(body.get("password", ""))
    role = body.get("role", "support")
    if not username.isidentifier() or len(password) < 12 or role not in ("admin", "support"):
        return jsonify(error="Invalid staff record"), 400
    db().execute(
        "INSERT OR REPLACE INTO staff (username, password_hash, role, region) VALUES (?, ?, ?, ?)",
        (username, generate_password_hash(password), role, body.get("region")),
    )
    db().commit()
    return jsonify(username=username, role=role), 201


@app.get("/api/admin/reports/download")
@admin_required
def download_report():
    name = request.args.get("name", "")
    return send_file(os.path.join(REPORTS_DIR, name))


init_db()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "5000")))
