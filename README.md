# QuickDrop

QuickDrop has an Android client, a Flask API (`backend/app.py`), MongoDB Atlas
storage, and a Cloudflare Worker edge gateway. Payments and refunds are
simulated; no real money is collected or returned.

## Architecture

`Android client / browser -> Cloudflare Worker -> Flask (Gunicorn) -> MongoDB Atlas`

The Worker in `worker.js` proxies every method, path, query string, body, and
authorization header to Flask. Flask remains the authority for the complete API:
registration/login, bcrypt password verification, JWTs, CORS, rate limits,
delivery lifecycle, MongoDB indexes, and the existing `tracking.html` page.

The root-level HTML files are verification artifacts; this repository has no
Flask `templates/` or `static/` directory. Flask's existing static configuration
continues to serve its existing files from the application host.

## Why Flask is not bundled into the Worker

Cloudflare Python Workers can run Flask via WSGI, but this application cannot be
ported unchanged: `bcrypt` is a native extension and PyMongo requires MongoDB
wire-protocol TCP/TLS support. Cloudflare's supported MongoDB-on-Workers path is
the JavaScript MongoDB driver (optionally in a Durable Object), not PyMongo.
Replacing those components would change authentication and every database call.
The proxy is therefore the smallest production-safe Cloudflare deployment.

Do not add a `pyproject.toml` for this deployment: Python Worker dependencies
are declared there, but the deployed Worker is intentionally JavaScript. The
existing Python dependencies remain in `requirements.txt` for the Flask host.

## Local Flask setup

Requires Python 3.11+ and a MongoDB Atlas cluster reachable from the Flask host.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python -m unittest discover -s backend/tests -p "test_*.py"
python backend/app.py
```

Set these values in `.env` (never commit the file):

```text
MONGO_URI=mongodb+srv://<username>:<password>@<cluster>.mongodb.net/quick_dropDB?retryWrites=true&w=majority
JWT_SECRET_KEY=<a-long-random-secret>
```

For production, run the Flask service with:

```powershell
gunicorn backend.app:app
```

Use an HTTPS hostname for that service. Atlas must permit the Flask host's
outbound network address; the Worker configuration never requires the MongoDB
URI.

## Cloudflare Worker deployment

Install the Worker CLI dependency, authenticate, then configure the Flask origin
as a Worker secret (it is kept secret so the deployment configuration does not
publish internal infrastructure details):

```powershell
npm install
npx wrangler login
npx wrangler secret put BACKEND_ORIGIN
# paste: https://your-flask-service.example.com
npx wrangler deploy
```

For local Worker development, copy `.dev.vars.example` to `.dev.vars`, set the
same HTTPS origin, then run:

```powershell
npm run dev:worker
```

Wrangler may load a root `.env` during local development. It is ignored and is
not uploaded by `wrangler deploy`, but do not put `MONGO_URI` in Cloudflare
Worker secrets or run untrusted Worker code in a checkout containing that file.

`wrangler.jsonc` is a Worker configuration, not a Pages/static-site
configuration. It provides the required `main` entry point, so Wrangler no
longer searches for a static-assets directory.

## Troubleshooting

- **"Could not detect a directory containing static files"**: the project was
  being deployed as a static Pages project or without a Worker entry point. Run
  `npx wrangler deploy` from this repository with `wrangler.jsonc` present.
- **Worker returns 503**: set `BACKEND_ORIGIN` with `wrangler secret put` and
  ensure it is an absolute `https://` URL.
- **502/525 from Worker**: the Flask origin is unreachable or its TLS setup is
  invalid. Check the Flask host independently at `/health`.
- **MongoDB failure**: verify the Atlas URI and network access from the Flask
  host, not from Cloudflare Workers.
- **Attempting a Python Worker port**: do not deploy the current requirements
  through Pyodide. A full rewrite to a JavaScript MongoDB adapter and a
  Workers-compatible password implementation would require an explicit,
  separately tested migration.

See [SECURITY.md](SECURITY.md) for the existing security notes.
