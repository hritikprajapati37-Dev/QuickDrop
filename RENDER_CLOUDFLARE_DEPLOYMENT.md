# QuickDrop Free Render + Cloudflare Deployment

## Architecture

```text
Android app / Admin website / Receiver website
                  |
                  v
https://quickdrop.hritikprajapati37.workers.dev
                  |
                  v
Cloudflare Worker: static assets + HTTPS API gateway
                  |
                  v
Render Free Flask Web Service -> MongoDB Atlas
```

Cloudflare keeps the public URL and serves `admin.html` and `receiver.html`.
The Worker forwards `/api/*`, `/health`, `/test-db`, and `/track/*` to the
Render HTTPS origin stored in the `BACKEND_ORIGIN` Worker secret. MongoDB and
JWT secrets exist only in Render.

## Render dashboard setup

1. Select **New > Web Service**.
2. Connect `hritikprajapati37-Dev/QuickDrop`, branch `main`.
3. Use these values (also supplied by `render.yaml`):
   - Runtime: **Python 3**
   - Build Command: `pip install -r backend/requirements.txt`
   - Start Command: `gunicorn backend.app:app`
   - Instance Type: **Free**
   - Health Check Path: `/api/health`
4. Add these Render environment variables as secrets:
   - `MONGO_URI`: the existing MongoDB Atlas connection string
   - `JWT_SECRET_KEY`: a new high-entropy signing key
5. Do not add `FLASK_ENV=testing` in Render. It enables the test database.
6. Deploy and copy only the Render service URL, for example
   `https://quickdrop-flask-api.onrender.com`.

## Cloudflare setup

Set the Render service URL as a Worker secret. Do not put MongoDB credentials
in Cloudflare, frontend source, or GitHub Actions.

```powershell
npx wrangler secret put BACKEND_ORIGIN
# enter: https://quickdrop-flask-api.onrender.com
npx wrangler deploy
```

The GitHub workflow deploys only the free Cloudflare Worker gateway. It does
not use Docker or Containers.

## Required verification after both deployments

```powershell
curl.exe -i https://quickdrop-flask-api.onrender.com/api/health
curl.exe -i https://quickdrop.hritikprajapati37.workers.dev/api/health
curl.exe -i https://quickdrop.hritikprajapati37.workers.dev/admin.html
curl.exe -i https://quickdrop.hritikprajapati37.workers.dev/receiver.html
```

Test Android login through the Cloudflare URL with a non-production account:

```powershell
curl.exe -i -X POST https://quickdrop.hritikprajapati37.workers.dev/api/auth/login -H "Content-Type: application/json" -d '{"phone":"<test-phone>","password":"<test-password>"}'
```

Test Admin login the same way:

```powershell
curl.exe -i -X POST https://quickdrop.hritikprajapati37.workers.dev/api/login -H "Content-Type: application/json" -d '{"email":"<admin-email>","password":"<admin-password>"}'
```

## Free-plan limitations

Render Free web services sleep after 15 minutes without requests and can take
about one minute to wake. They can also restart and have monthly usage limits.
This is suitable for testing/hobby use but not a production reliability SLA.

## Atlas networking

Atlas must permit the Render service's real outbound network address. Do not
change Atlas IP access-list entries until that address/strategy is confirmed.
Cloudflare is not the MongoDB client in this architecture.
