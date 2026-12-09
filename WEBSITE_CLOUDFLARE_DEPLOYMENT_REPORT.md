# QuickDrop Cloudflare Website Deployment Report

Date: 2026-12-09

## Status

**Static-website fix prepared and bundle-validated; not deployed.** The required
production URL still returns HTTP 503 because this checkout has no Cloudflare
API token/session and therefore cannot publish a Worker. The current production
service cannot provide live admin or receiver data.

## 1. Root cause

`worker.js` was an HTTPS reverse proxy, not an application or static-assets
Worker. It returned `QuickDrop Worker is not configured. Set BACKEND_ORIGIN.`
whenever its only required binding was absent. `wrangler.jsonc` had no `assets`
configuration, so neither `admin.html` nor `receiver.html` was deployable from
the actual `website/admin_reciver` directory.

The old proxy required an external Flask host. That is not a Cloudflare-only
architecture and must not be pointed at Render.

## 2. Files modified

- `worker.js`: removed the `BACKEND_ORIGIN`/external-proxy behavior; redirects
  `/` to `/admin.html`, serves static assets, and returns an explicit no-store
  migration response for `/api/*`.
- `wrangler.jsonc`: adds Workers Static Assets from
  `./website/admin_reciver`, bound as `ASSETS`, with the Worker first so API
  routing is not accidentally served as a file.
- `WEBSITE_CLOUDFLARE_DEPLOYMENT_REPORT.md`: this report.

No production database, credentials, or UI layout was changed. In particular,
no fake MongoDB records or Render fallback were introduced.

## 3. Website URLs

- Admin: `https://quickdrop.hritikprajapati37.workers.dev/admin.html`
- Receiver: `https://quickdrop.hritikprajapati37.workers.dev/receiver.html`

After deployment of this revision, both are static assets and support direct
refresh. `/` redirects to the admin URL.

## 4. API inventory and current compatibility

The Android-compatible Flask app is `backend/app.py`; it registers these route
groups:

- auth/profile: `/api/auth/signup`, `/api/auth/login`, `/api/user/profile`
- sender/orders/tracking: `/api/categories`, `/api/orders`,
  `/api/orders/<id>/pay`, `/api/orders/<id>/otps`, `/api/orders/list`,
  `/api/orders/<id>`, `/api/user/dashboard`, `/api/track/<token>`,
  `/api/feedbacks`
- partner/delivery: `/api/partner/status`, `/api/partner/location`,
  `/api/partner/active-delivery`, `/api/partner/available`,
  `/api/partner/earnings`, `/api/delivery/arrived-pickup`,
  `/api/delivery/arrived-destination`, `/api/delivery/verify-pickup`,
  `/api/delivery/verify-delivery`, `/api/delivery/accept`
- administrator: `/api/admin/orders`, `/api/admin/users`,
  `/api/admin/feedbacks`, `/api/admin/assign-partner`

`website/admin_reciver/backend/app.py` is a second, incompatible Flask app. It
uses `/api/login`, `/api/bootstrap`, `/api/users`, `/api/orders`, and related
mutating endpoints, with document fields such as `consignee_name` and
`delivery_boy_id`. The real Flask backend instead uses Android-oriented
authentication and different collection schemas. The two cannot be connected
by setting a URL; an adapter/rewrite is required.

The current Worker returns a clear HTTP 503 JSON response for `/api/*` rather
than proxying to Render or serving fabricated data. This is intentionally not a
claim that login or dashboard data works.

## 5. MongoDB connectivity

MongoDB Atlas was not contacted in this run: no MongoDB URI or authorised test
account was supplied, and secrets were not read or exposed. Thus Atlas
connectivity, live records, login, dashboard statistics, mutations, and role
permissions are **unverified**.

The production backend uses PyMongo, and the dashboard Flask app independently
uses PyMongo as well. Neither database path is currently configured in the
Worker.

## 6. Render dependencies removed

The new Worker source contains no `BACKEND_ORIGIN`, Render URL, or proxy
fallback. The static deployment does not use Render.

The repository still contains legacy Render references in Android/source and
historic reports; those must be removed only as part of the selected API
migration and Android regression test, rather than hidden by this website
change.

## 7. Cloudflare architecture assessment

Workers Static Assets is suitable for the two real HTML files and their direct
refreshes.

Cloudflare Python Workers now support Flask through WSGI, but the existing
application is not directly portable as-is: PyMongo maintains native MongoDB
connections/topology state and the current Python Worker runtime is Pyodide
(WebAssembly). The app also depends on native `bcrypt`. This has not been
validated as compatible, so deploying it as a Python Worker would be unsafe.

Choose one of these Cloudflare-only architectures before enabling `/api/*`:

1. **Recommended for preserving the Flask API:** Cloudflare Container running
   `gunicorn backend.app:app`, behind a Worker that serves assets and proxies
   only to the Container. Store `MONGO_URI` and `JWT_SECRET_KEY` as Worker/
   Container secrets. This removes Render while retaining Flask, PyMongo,
   bcrypt, existing Android routes, and database schema.
2. **Largest change:** port every Flask route and its authorization checks to a
   JavaScript Worker. Use the official `mongodb` Node driver (with
   `nodejs_compat`) and a Durable Object for connection reuse; use a
   Workers-compatible bcrypt verifier for existing password hashes. Port and
   test every endpoint before switch-over.

The admin/receiver UI also needs a secure backend adapter. The receiver page is
currently a public order-detail mock with localStorage/default-order fallback;
the production Flask API defines no `RECEIVER` role or receiver session. Real
receiver authentication, private profile data, assigned deliveries and history
therefore require an explicit data-model/API design. They cannot honestly be
claimed from the present sources.

## 8. Tests performed

| Test | Result |
| --- | --- |
| Inspected Worker, Wrangler, both Flask entry points, all route modules, database services, admin/receiver JavaScript | Completed |
| Production `GET /admin.html` before deployment | HTTP 503 on 2026-12-09; confirms the missing-binding root cause |
| `npx wrangler deploy --dry-run` after static-assets change | Passed; Wrangler read 9 asset files and exposed `env.ASSETS` |
| Local `GET /admin.html` and `GET /receiver.html` with `wrangler dev --local` | Both HTTP 200 `text/html; charset=utf-8`; direct `.html` paths are preserved (`html_handling: none`) |
| Local `GET /` with `wrangler dev --local` | HTTP 302 to `/admin.html` |
| Local `GET /api/health` with `wrangler dev --local` | Explicit HTTP 503 JSON migration response; no external fallback was called |
| Production deployment/history inspection | Blocked: Wrangler reports `CLOUDFLARE_API_TOKEN` is required in this non-interactive environment |
| Production `/admin.html`, `/receiver.html` after change | Not run; no deployment occurred |
| Live MongoDB/login/admin dashboard/receiver APIs | Not run; no live Cloudflare API implementation or authorised database credentials |

## 9. Remaining blockers

1. An authorised Cloudflare API token/account with access to the Worker named
   by the required `quickdrop.hritikprajapati37.workers.dev` route is needed to
   deploy and verify production.
2. A deliberate API architecture must be selected (Container or complete
   JavaScript Worker port). Static assets alone cannot run Flask routes.
3. The two Flask applications have incompatible API contracts and database
   fields; the dashboard must be adapted to the authoritative backend instead
   of its demo API/localStorage behavior.
4. Receiver identity/authorization endpoints and data model do not exist in
   the current Flask source.
5. A MongoDB Atlas URI, JWT signing secret, and non-production role-specific
   test accounts are required for safe end-to-end testing.

## 10. Exact deployment commands

Run these from the repository root only after configuring a least-privilege
Cloudflare API token in the deployment environment (do not commit it):

```powershell
$env:CLOUDFLARE_API_TOKEN = "<Cloudflare Worker deploy token>"
npx wrangler deploy
curl.exe -i https://quickdrop.hritikprajapati37.workers.dev/admin.html
curl.exe -i https://quickdrop.hritikprajapati37.workers.dev/receiver.html
```

The final two commands verify static HTML delivery only. Do not mark the
application migration complete until the selected API architecture is deployed,
Atlas connectivity is tested, and authenticated admin/receiver flows have been
tested against real records.
