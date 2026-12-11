# QuickDrop

QuickDrop is a local delivery platform featuring an Android client (Sender & Partner), a Flask API backend (`backend/app.py`), MongoDB Atlas storage, and direct HTTPS production communication. Payments and refunds are simulated; no real money is collected or returned.

## Architecture

`Android client -> Flask on Render (https://quickdrop-3id3.onrender.com) -> MongoDB Atlas`

Flask remains the authority for the complete API: registration/login, bcrypt password verification, JWTs, CORS, rate limits, delivery lifecycle, MongoDB indexes, and the existing tracking pages.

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

## Android Backend Configuration

The Android client connects directly to the verified production backend URL:
- **Production URL:** `https://quickdrop-3id3.onrender.com`
- Configured in [`ApiClient.java`](file:///C:/Users/ItsBo/AndroidStudioProjects/Quick_Drop/app/src/main/java/com/example/quick_drop/utils/ApiClient.java).

## Troubleshooting

- **HTTP 503 / DuplicateKeyError on startup**: MongoDB index creation failed due to conflicting unique index specifications. The backend automatically handles and drops obsolete conflicting indexes on startup (`partialFilterExpression` with `$type`).
- **HTTP 401 Unauthorized**: The authentication token in `UserSession` has expired or is invalid. Log in again via the mobile app.

See [PROJECT_AI_RULES.md](PROJECT_AI_RULES.md) and [BACKEND_CONFIGURATION.md](BACKEND_CONFIGURATION.md) for detailed AI development rules and backend configuration standards.
