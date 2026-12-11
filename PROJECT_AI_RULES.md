# QuickDrop Project AI Rules & Configuration Standards

**CRITICAL MANDATE FOR FUTURE AI DEVELOPERS:**
*Always inspect [`PROJECT_AI_RULES.md`](file:///C:/Users/ItsBo/AndroidStudioProjects/Quick_Drop/PROJECT_AI_RULES.md) and [`BACKEND_CONFIGURATION.md`](file:///C:/Users/ItsBo/AndroidStudioProjects/Quick_Drop/BACKEND_CONFIGURATION.md) before starting any coding, debugging, or deployment task.*

---

## 1. Single Source of Truth for Production Backend
- **Production API Base URL:** `https://quickdrop-3id3.onrender.com`
- **Database:** MongoDB Atlas (`quick_dropDB`)
- **Android Network Client:** [`ApiClient.java`](file:///C:/Users/ItsBo/AndroidStudioProjects/Quick_Drop/app/src/main/java/com/example/quick_drop/utils/ApiClient.java) (and nested copies) must use `https://quickdrop-3id3.onrender.com` as its `PRODUCTION_URL`.

---

## 2. Permanent Architectural & Development Rules
1. **Direct Backend Architecture:** The Android application connects **directly** to the verified live Render Flask backend (`https://quickdrop-3id3.onrender.com`), eliminating intermediate Cloudflare Worker 503 proxy configuration blockers.
2. **No Conflicting Configurations:** Never introduce a second conflicting backend configuration source or overwrite working configuration with placeholder URLs.
3. **No Hardcoded Secrets:** Never hardcode credentials, tokens, API keys, or database passwords in source code or documentation. Use server environment variables (`MONGO_URI`, `JWT_SECRET_KEY`).
4. **Mandatory Inspection:** Always inspect `PROJECT_AI_RULES.md` and `BACKEND_CONFIGURATION.md` before modifying backend, API, or deployment settings.
5. **Testing & Verification:** Always verify Android compilation (`:app:assembleDebug`) and test actual deployed API responses (e.g., `/health`), not just successful builds.
