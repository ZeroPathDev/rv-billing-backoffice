# Billing Back-office

Internal staff console API for customer and invoice operations. Python 3.11+, Flask, SQLite.

    pip install -r requirements.txt
    export SESSION_SECRET=... ADMIN_PASSWORD=... SUPPORT_PASSWORD=...
    python app.py        # http://127.0.0.1:5000

## Accounts

There is no self-registration. Three staff accounts are provisioned at startup from the
environment:

| Username | Role | Region | Password variable |
|---|---|---|---|
| `admin` | admin | all | `ADMIN_PASSWORD` |
| `support-emea` | support | EMEA | `SUPPORT_PASSWORD` |
| `support-amer` | support | AMER | `SUPPORT_PASSWORD` |

`POST /login` with JSON `{"username", "password"}` sets a signed session cookie.

## API

| Route | Role | Purpose |
|---|---|---|
| `GET /api/me` | any staff | current account |
| `GET /api/customers` | any staff | customers in the agent's region (all for admin) |
| `GET /api/customers/search?q=` | any staff | search by name |
| `GET /api/invoices/<id>` | any staff | invoice detail for the agent's region |
| `POST /api/invoices/<id>/refund` | any staff | record a refund |
| `GET /api/admin/staff`, `POST /api/admin/staff` | admin | staff directory and provisioning |
| `GET /api/admin/reports/download?name=` | admin | monthly report export |
