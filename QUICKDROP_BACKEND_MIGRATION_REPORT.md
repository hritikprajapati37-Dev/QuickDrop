# QuickDrop Backend Migration Report

Date: 2026-12-09

## Status

**Cloudflare Container deployment configuration is implemented but not
deployed.** The public Worker currently has no running Flask Container, no
Worker secret configuration verified, and no tested Atlas network path. This
report does not claim that production login or MongoDB connectivity works.

## 1. Actual root cause

The original `worker.js` was replaced by a static-assets Worker. It serves the
website but deliberately returned HTTP 503 for `/api/*`; no Flask process,
MongoDB driver, MongoDB URI binding, or database connection existed in that
runtime. Consequently production `/api/health` returned 503 and `/test-db`
was not routed to Flask.

The repository contains two incompatible Flask applications:

- `backend/app.py` is the Android API, with PyMongo, bcrypt, JWT, order and
  delivery blueprints.
- `website/admin_reciver/backend/app.py` is a separate dashboard prototype with
  a different API and data shape.

A proxy or asset binding cannot join those applications or create a database
connection.

## 2. Selected Cloudflare architecture

Cloudflare Containers is selected. It preserves the real Linux Flask/PyMongo/
bcrypt runtime rather than pretending Python-WASM has been validated for this
application.

```
Browser / Android -> Worker public URL -> Durable Object -> Cloudflare Container
                                                    -> Flask / Gunicorn -> Atlas
```

`container-worker.js` sends `/api/*`, `/health`, `/test-db`, and `/track/*` to one named
Durable Object (`primary`). The Durable Object starts the Flask image, waits for
its port-8080 health endpoint, then forwards the original request and body.
All other paths are served from Workers Static Assets.

The Container receives `MONGO_URI` and `JWT_SECRET_KEY` at start time from
Worker secrets. They are not stored in `wrangler.jsonc`, frontend code, or the
image.

Cloudflare Containers requires a Workers Paid plan and Docker-compatible image
build tooling for a normal `wrangler deploy` workflow.

## 3. Files modified

- `Dockerfile`: Python 3.11/Gunicorn image running `backend.app:app` on 8080.
- `.dockerignore`: prevents credentials, Android artifacts, and unrelated trees
  from entering the container build context.
- `container-worker.js`: Container lifecycle, readiness wait, request routing,
  static asset serving, and secret injection.
- `wrangler.jsonc`: Container, Durable Object, export, and Worker entry-point
  configuration.
- `backend/app.py`: public database-aware health endpoint and admin-protected
  database health endpoint.
- `backend/routes/auth_routes.py`: email/password admin endpoint at
  `POST /api/login`, while retaining Android's phone/password
  `POST /api/auth/login` contract.

## 4. MongoDB connection test

No Atlas connection was made. No Atlas URI, approved Container egress path, or
deployment credential was available, and no database records were read or
changed.

Implemented probes:

- `GET /api/health`: returns `200` only after an Atlas `ping` succeeds; it
  returns only `database: connected|unavailable` and latency, never credentials
  or driver errors.
- `GET /api/internal/db-health`: performs a real `ping` and is restricted to a
  valid `ADMIN` bearer token.
- `/test-db` now uses the same protected diagnostic implementation.

The existing unit test harness uses an in-memory mock database; it cannot prove
Atlas connectivity.

## 5. Admin password storage findings

The production Flask source creates users with bcrypt hashes in `users.password`
via `hash_secret()` and verifies with `bcrypt.checkpw()`. It has never accepted
plaintext passwords. The new website endpoint accepts either the existing
`password` field or a future `password_hash` field, but both must be a valid
bcrypt hash; a plaintext value is rejected.

The manually created Atlas admin account was not inspected because no database
access was provided. Its stored format is therefore **unknown**. No account was
created, duplicated, modified, or disabled.

Safe reset procedure after deployment: authenticate an operator through Atlas,
identify the existing account by its email and `role: ADMIN`, generate a bcrypt
hash with the application `hash_secret()` function, atomically set the password
field on that single account, and remove any verified plaintext field in the
same reviewed maintenance operation. Never place a password or bcrypt hash in
source control, browser JavaScript, or this report.

## 6. APIs implemented/preserved

The Container runs the existing Flask blueprint routes unchanged, including:

- Android authentication: `POST /api/auth/signup`, `POST /api/auth/login`
- website admin authentication: `POST /api/login`
- profiles, orders, payment, tracking, OTP and delivery-partner routes
- admin oversight: `/api/admin/orders`, `/api/admin/users`,
  `/api/admin/feedbacks`, `/api/admin/assign-partner`
- health: `GET /api/health`; protected database diagnostic:
  `GET /api/internal/db-health`

The dashboard prototype's `/api/bootstrap`, `/api/users`, and `/api/orders`
contract remains incompatible with the Android backend schema. It has not been
silently mapped to fabricated records. A real admin-adapter implementation and
browser regression test remain required before claiming the current dashboard
buttons operate on the authoritative collections.

## 7. Tests performed

| Test | Result |
| --- | --- |
| `node --check container-worker.js` | Passed |
| Python compile of changed Flask modules | Passed |
| Existing backend unit suite | 22 passed; 1 pre-existing failure in delivery-OTP visibility test |
| Wrangler Container dry run | Blocked because Docker CLI is not installed; image cannot be built locally |
| Deployed `/api/health` before Container deployment | HTTP 503; no backend existed |
| Deployed MongoDB ping, admin login, sender login, partner login, CRUD | Not run; no deployment or permitted Atlas connection exists |

## 8. Render dependencies remaining

The Container configuration has no Render URL or `BACKEND_ORIGIN` fallback.
Legacy Render references may remain in historical reports or duplicate Android
source trees and must be removed only after the Container deployment succeeds
and Android endpoint tests pass.

## 9. Deployment requirements and commands

### No-local-Docker remote build

Do not run `wrangler deploy` on this computer: its Dockerfile build requires a
local Docker-compatible engine. Use either the GitHub-hosted workflow at
`.github/workflows/cloudflare-container-deploy.yml` or Cloudflare Workers
Builds. Both run `npx wrangler deploy` remotely and can build the existing
Dockerfile without Docker installed on the developer computer. Detailed setup
is in `CLOUDFLARE_REMOTE_BUILD_DEPLOYMENT.md`; configure exactly one automatic
production deploy mechanism to avoid concurrent rollouts.

Prerequisites:

1. Workers Paid plan with Containers enabled.
2. Docker Desktop/compatible Docker CLI running locally, or an approved CI
   environment that can build `linux/amd64` images.
3. A Cloudflare API token with **Workers Editor** and **Containers Edit**
   (`Workers Containers Write`) authorized to deploy this Worker and Container.
4. Worker secrets `MONGO_URI` and `JWT_SECRET_KEY`.
5. A MongoDB Atlas data-plane network path that permits the Container's actual
   outbound address. Do not change existing Atlas entries as part of this work.
   Standard Workers TCP egress does not supply a stable public source IP; Atlas
   allowlisting must be designed and approved before deployment.

Commands, run only in an authorised deployment environment:

```powershell
$env:CLOUDFLARE_API_TOKEN = "<deploy-token>"
npx wrangler secret put MONGO_URI
npx wrangler secret put JWT_SECRET_KEY
npx wrangler deploy
```

Then test with role-specific non-production accounts:

```powershell
curl.exe -i https://quickdrop.hritikprajapati37.workers.dev/api/health
curl.exe -i -X POST https://quickdrop.hritikprajapati37.workers.dev/api/login -H "Content-Type: application/json" -d '{"email":"<admin-email>","password":"<password>"}'
curl.exe -i -H "Authorization: Bearer <admin-token>" https://quickdrop.hritikprajapati37.workers.dev/api/internal/db-health
```

## 10. Remaining blockers

1. Docker is unavailable in this workspace; image build and Container dry-run
   validation could not run.
2. No deploy-authorised Cloudflare token/session is available.
3. Atlas network authorization and a real Container-to-Atlas ping are not
   verified. The Atlas access list was not changed.
4. The existing admin HTML targets the separate prototype API contract and
   requires an authoritative adapter/refactor before full dashboard operation.
5. The manually created admin's email, role, and bcrypt storage cannot be
   inspected without authorised Atlas access.
6. Existing test `test_05_sender_delivery_otp_is_visible_only_after_destination_arrival`
   currently fails because it receives a delivery OTP too early; this must be
   fixed before production release.
