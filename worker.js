/**
 * QuickDrop's free Cloudflare edge gateway.
 *
 * Static website assets stay on Cloudflare. API and tracking requests are
 * forwarded to the HTTPS Flask service configured by the BACKEND_ORIGIN secret.
 * The Worker never receives the MongoDB URI or JWT signing secret.
 */

function backendUnavailable(message) {
  return Response.json({ error: message }, {
    status: 503,
    headers: { "cache-control": "no-store" },
  });
}

function isBackendPath(pathname) {
  return pathname === "/api" ||
    pathname.startsWith("/api/") ||
    pathname === "/health" ||
    pathname === "/test-db" ||
    pathname === "/track" ||
    pathname.startsWith("/track/");
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);

    if (isBackendPath(url.pathname)) {
      if (!env.BACKEND_ORIGIN) {
        return backendUnavailable("QuickDrop backend is not configured.");
      }

      let origin;
      try {
        origin = new URL(env.BACKEND_ORIGIN);
      } catch {
        return backendUnavailable("QuickDrop backend configuration is invalid.");
      }
      if (origin.protocol !== "https:") {
        return backendUnavailable("QuickDrop backend must use HTTPS.");
      }

      const upstreamUrl = new URL(url.pathname + url.search, origin);
      const headers = new Headers(request.headers);
      headers.set("X-Forwarded-Host", url.host);
      headers.set("X-Forwarded-Proto", url.protocol.replace(":", ""));
      return fetch(upstreamUrl, new Request(request, { headers }));
    }

    if (url.pathname === "/") {
      return Response.redirect(new URL("/admin.html", url), 302);
    }

    // Static Assets preserves content types and supports direct URL refreshes.
    return env.ASSETS.fetch(request);
  },
};
