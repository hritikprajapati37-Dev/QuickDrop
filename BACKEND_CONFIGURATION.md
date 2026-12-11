# QuickDrop Backend Configuration & Deployment Guide

This document establishes the single source of truth for QuickDrop's backend configuration, environment variables, health checks, and deployment architecture.

---

## 1. Architecture Overview

QuickDrop uses a high-performance edge proxy combined with a scalable Python/Flask backend and MongoDB Atlas:

$$\text{Android App} \longrightarrow \text{Cloudflare Worker Gateway} \xrightarrow{\text{BACKEND\_ORIGIN}} \text{Flask Origin (Render)} \longrightarrow \text{MongoDB Atlas}$$

- **Cloudflare Worker Edge:** Acts as the public API Gateway (`https://quickdrop.hritikprajapati37.workers.dev`), handling global routing and proxying requests to the origin.
- **Flask Backend:** Hosts REST APIs (`/api/auth/...`, `/api/orders/...`, `/api/delivery/...`), authentication, and business logic.
- **Database:** MongoDB Atlas cloud cluster (`quick_dropDB`).

---

## 2. Environment Variables & Secret Management

All sensitive configuration must be kept outside source code and managed via environment variables (or `.env` locally).

### Required Environment Variables
| Variable Name | Required | Description | Example / Format |
|---|---|---|---|
| `MONGO_URI` | Yes | MongoDB Atlas connection URI | `mongodb+srv://user:pass@cluster.mongodb.net/quick_dropDB?retryWrites=true&w=majority` |
| `JWT_SECRET_KEY` | Yes | High-entropy secret key used to sign and verify JWT tokens | Random high-entropy string (e.g. `openssl rand -hex 32`) |
| `PORT` | No | Flask listener port (default: `5000` locally, `10000` on Render) | `5000` |
| `FLASK_ENV` | No | Set to `testing` only during unit tests to enable in-memory mock DB | `production` |

---

## 3. Configuration Template (`.env.example`)

Create a `.env` file in the root or `backend/` directory based on this template:

```env
# MongoDB Atlas Connection URI
MONGO_URI=mongodb+srv://<username>:<password>@<cluster>.mongodb.net/quick_dropDB?retryWrites=true&w=majority

# JWT Authentication Secret Key
JWT_SECRET_KEY=<secure-random-high-entropy-secret>

# Host Port
PORT=5000
```

---

## 4. Health Checks & Diagnostics

The backend provides built-in health monitoring endpoints:

- **`GET /health`** or **`GET /api/health`**
  - **Purpose:** Public liveness and readiness probe.
  - **Behavior:** Verifies application availability and tests MongoDB Atlas connectivity (`mongo_client.admin.command("ping")`).
  - **Responses:**
    - `HTTP 200 OK`: `{"status": "healthy", "service": "quickdrop-backend", "database": "connected", ...}`
    - `HTTP 503 Service Unavailable`: `{"status": "unhealthy", "service": "quickdrop-backend", "database": "unavailable", ...}`

---

## 5. Deployment Instructions

### A. Deploying Flask Backend (Render / VPS)
1. Set the repository root as the build root.
2. Configure **Environment Variables** in the hosting dashboard:
   - `MONGO_URI`
   - `JWT_SECRET_KEY`
3. Build Command: `pip install -r requirements.txt`
4. Start Command: `gunicorn backend.app:app`

### B. Configuring Cloudflare Worker Gateway
1. Set the production origin URL secret in Wrangler:
   ```powershell
   npx wrangler secret put BACKEND_ORIGIN
   ```
   When prompted, enter your live Flask backend URL (e.g., `https://quickdrop-3id3.onrender.com/`).
2. Deploy the worker:
   ```powershell
   npx wrangler deploy
   ```

---

## 6. Troubleshooting & Common Errors

- **HTTP 503 "QuickDrop backend is not configured."**: The Cloudflare Worker's `BACKEND_ORIGIN` secret is missing or unset. Set it via Wrangler.
- **HTTP 503 / DuplicateKeyError on startup**: MongoDB index creation failed due to conflicting unique index specifications. The backend automatically handles and drops obsolete conflicting indexes on startup (`partialFilterExpression` with `$type`).
- **HTTP 401 Unauthorized**: The authentication token in `UserSession` has expired or is invalid. Log in again via the mobile app.
