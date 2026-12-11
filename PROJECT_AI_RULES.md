# QuickDrop Project AI Rules & Configuration Standards

**Single Source of Truth for Production Backend:**
- **Production API Base URL:** `https://quickdrop-3id3.onrender.com`
- **Database:** MongoDB Atlas (`quick_dropDB`)
- **Android Network Client:** [`ApiClient.java`](file:///C:/Users/ItsBo/AndroidStudioProjects/Quick_Drop/app/src/main/java/com/example/quick_drop/utils/ApiClient.java) must use `https://quickdrop-3id3.onrender.com` as its `PRODUCTION_URL`.

## Architectural Guidelines
1. **Direct Backend Connection:** The Android application connects directly to the verified live Render Flask backend (`https://quickdrop-3id3.onrender.com`), eliminating Cloudflare Worker 503 proxy configuration blockers.
2. **Security:** Never hardcode credentials, secrets, or database passwords in source code. Use environment variables (`MONGO_URI`, `JWT_SECRET_KEY`) on the server.
3. **Build & Test:** Always verify Android compilation (`:app:assembleDebug`) and test API integration.
