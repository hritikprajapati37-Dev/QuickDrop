# Admin and Receiver Dashboard Audit Report

Status: blocked before implementation because the deployed API is unavailable
and the only dashboard-specific backend is a demo implementation that does not
meet the authorization or real-data requirements.

| Page | Element / Feature | Test Result | Issue |
| --- | --- | --- | --- |
| Admin | Deployed page / login | FAIL | `https://quickdrop.hritikprajapati37.workers.dev/` returned HTTP 503 on 2026-12-09 because the Worker has no `BACKEND_ORIGIN`. |
| Admin | Dashboard data | FAIL | `website/admin_reciver/admin.html` reads `qd_users` and `qd_orders` from browser localStorage and falls back to hard-coded `DEFAULT_USERS` and `DEFAULT_ORDERS`. |
| Admin | Authorization | FAIL | `website/admin_reciver/backend/app.py` exposes bootstrap, reset, users, orders, delete, and status endpoints with no JWT or role verification. |
| Admin | Every button | FAIL | Buttons target the unauthenticated demo endpoints and several actions create, reset, or delete demo records. They cannot be certified against the production Flask API. |
| Receiver | Login | FAIL | The receiver page has no authentication flow or JWT handling. |
| Receiver | Dashboard data | FAIL | It reads a caller-controlled order ID and uses an unauthenticated lookup endpoint. |
| Receiver | Authorization | FAIL | The dashboard-specific lookup endpoint returns any order by ID; it does not establish that the receiver owns the delivery. |
| Receiver | Every button | FAIL | Current interactions are local UI/browser actions and cannot be validated against authorized production data. |

## Source inventory

- Production candidate: `backend/app.py`, with JWT, bcrypt, PyMongo, and
  routes under `backend/routes/`.
- Dashboard demo: `website/admin_reciver/backend/app.py`; it has independent
  collections and seeds `DEFAULT_USERS` / `DEFAULT_ORDERS` when empty.
- Pages: `website/admin_reciver/admin.html` and
  `website/admin_reciver/receiver.html`.

## APIs available in the production candidate

- Auth: signup, login, and authenticated profile endpoints.
- Admin: list users, orders, and feedbacks; assign a partner.
- Orders/deliveries: sender and partner lifecycle APIs, tracking, OTPs, and
  payment simulation.

The production API does not currently expose authorized endpoints for dashboard
statistics, receiver accounts/profiles, receiver-owned deliveries, payment
records, notifications, complaints, administrative pagination/filtering, or
the administrative mutations expected by the demo HTML.

## Actual checks performed

- Inspected both HTML pages, every existing dashboard JavaScript function, the
  demo Flask API, and the production Flask routes/data service.
- Sent read-only HTTPS requests to the deployed `/` and `/api/health` URLs;
  both returned HTTP 503.
- No MongoDB database mutation, login, or real-data operation was attempted:
  no live Flask origin or authorized test account is configured.

## Required decision before implementation

The secure path is to use `backend/app.py` as the only backend, add missing
admin/receiver APIs with its JWT decorators, and replace the demo page's
localStorage logic. This requires an HTTPS deployment of that backend and
authorized admin and receiver test accounts. The separate demo backend must
not be deployed or used as a source of production data.
