# Cloudflare Migration Feasibility Report

Date: 2026-12-09

## Result

A configuration-only migration of the current QuickDrop Flask application to a
direct Cloudflare Python Worker is **not safe or supportable**. No deployment
configuration was changed to falsely imply otherwise.

## Existing architecture

1. `backend/app.py` is the established Flask API. It registers JWT-protected
   auth, order, delivery, and admin blueprints.
2. `backend/services/db_service.py` creates a PyMongo `MongoClient`, performs
   an Atlas ping, and exposes Mongo collection operations throughout the route
   layer.
3. `backend/middleware/security.py` uses the native `bcrypt` package for
   password hashing and verification, and PyJWT for tokens.
4. `website/admin_reciver/` is a separate demo dashboard. Its Flask program
   seeds fake data and is not authenticated. Its HTML reads/writes localStorage.
   It is not compatible with the production backend or production security
   requirements.
5. The currently deployed `worker.js` is an edge proxy and the public URL
   returns HTTP 503 because `BACKEND_ORIGIN` is absent.

## Cloudflare compatibility findings

Cloudflare Python Workers support Flask through WSGI and can serve static assets.
Their package model supports pure-Python and PyEmscripten packages. The current
application, however, needs two incompatible runtime capabilities:

- **PyMongo** needs a MongoDB wire-protocol connection through Python sockets
  and TLS. Cloudflare documents direct MongoDB support through the JavaScript
  MongoDB driver using Workers `node:net` and `node:tls`, not PyMongo.
- **bcrypt 4.1.2** is a native extension. The package is not a pure-Python
  replacement for the bcrypt hashes stored by this application.

Adding a Python WSGI entry point and `pyproject.toml` would therefore produce a
bundle that cannot faithfully run the existing database/authentication code. It
would violate the requirement to preserve existing functionality and passwords.

## Supported Cloudflare-only alternatives

### Option A: Workers + JavaScript MongoDB adapter (largest rewrite)

- Keep MongoDB Atlas and all existing collection names/data.
- Run a JavaScript Durable Object with the official MongoDB Node.js driver.
- Replace PyMongo collection calls with an authenticated internal API/client.
- Move bcrypt verification and password creation to a Workers-compatible
  implementation that can verify existing bcrypt hashes.
- Retain Flask only if the Python Worker can call those services and all routes
  are systematically ported/tested.

This does not meet the request to preserve the existing Flask/PyMongo runtime
unchanged and requires full authentication/database regression coverage.

### Option B: Cloudflare Containers (preserves Flask/PyMongo/bcrypt)

- Package the existing Flask/Gunicorn service in a Cloudflare-managed container.
- Keep MongoDB Atlas, PyMongo, bcrypt, and existing route behavior.
- Put a Worker in front only for routing/static assets.

This removes Render but is not a direct Python WSGI Worker deployment.

## Static/dashboard findings

- There is no existing production `templates/` or `static/` tree. Root HTML
  files are verification artifacts.
- `website/admin_reciver/admin.html` and `receiver.html` need a security rewrite
  before any deployment: they use fake defaults/localStorage and target an
  unauthenticated demo API.
- The production Flask API has no receiver identity role or authorized receiver
  endpoints, so a receiver dashboard cannot be safely connected until that data
  model and API are designed and tested.

## Tests actually performed

- Inspected all Python entry points, route imports, database initialization,
  authentication middleware, Worker config, package scripts, and dashboard
  scripts.
- Read-only requests to the public Worker root and `/api/health` returned HTTP
  503 before this report.
- Earlier local validation bundled the current JavaScript Worker successfully;
  it does not validate a Python/PyMongo deployment.

## Remaining blockers

1. The request simultaneously requires direct Flask/PyMongo/bcrypt execution in
   Python Workers and no architectural change. Those constraints are
   incompatible with the Workers package/network model.
2. A Cloudflare-only target architecture must be selected: JavaScript
   Worker/Durable Object rewrite, or Cloudflare Containers.
3. The dashboard demo must not be deployed until it uses the authenticated
   production API and no fake/localStorage fallback remains.
4. Live Cloudflare credentials, a MongoDB Atlas URI, JWT secret, and authorized
   test accounts are required for real deployment/runtime validation.

## Deployment instruction status

Do **not** run a production deployment from the present code for this migration.
Doing so either leaves the current proxy 503 or creates a Python Worker that
cannot provide the required PyMongo/bcrypt behavior. After selecting Option A or
Option B, deployment configuration and end-to-end tests can be implemented for
that architecture.
