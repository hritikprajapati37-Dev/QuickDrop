/**
 * QuickDrop website static-asset Worker.
 *
 * API routes deliberately are not proxied to an external host. The previous
 * gateway required BACKEND_ORIGIN and made the whole site return a 503 when no
 * Render/Flask host had been configured. A Cloudflare-only API migration must
 * be deployed before /api routes can return live data.
 */
const API_MIGRATION_RESPONSE = {
  error: "QuickDrop API migration is not deployed.",
  detail: "This Worker serves the website without an external backend. Live API requests require the Cloudflare MongoDB/Workers migration described in WEBSITE_CLOUDFLARE_DEPLOYMENT_REPORT.md.",
};

export default {
  async fetch(request, env) {
    const url = new URL(request.url);

    if (url.pathname === "/") {
      return Response.redirect(new URL("/admin.html", url), 302);
    }

    if (url.pathname === "/api" || url.pathname.startsWith("/api/")) {
      return Response.json(API_MIGRATION_RESPONSE, {
        status: 503,
        headers: { "cache-control": "no-store" },
      });
    }

    // Static Assets preserves content types and supports direct URL refreshes.
    return env.ASSETS.fetch(request);
  },
};
