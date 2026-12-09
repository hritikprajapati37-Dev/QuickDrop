/**
 * Cloudflare Worker edge gateway for the QuickDrop Flask service.
 *
 * Flask, PyMongo, and bcrypt remain on the Python application host. The
 * Worker proxies every request so authentication, MongoDB access, rate
 * limiting, and existing static-file handling keep their server-side behavior.
 */
export default {
  async fetch(request, env) {
    if (!env.BACKEND_ORIGIN) {
      return new Response(
        "QuickDrop Worker is not configured. Set BACKEND_ORIGIN with `wrangler secret put BACKEND_ORIGIN`.",
        { status: 503, headers: { "content-type": "text/plain; charset=utf-8" } },
      );
    }

    let origin;
    try {
      origin = new URL(env.BACKEND_ORIGIN);
    } catch {
      return new Response("BACKEND_ORIGIN must be an absolute https URL.", { status: 503 });
    }

    if (origin.protocol !== "https:") {
      return new Response("BACKEND_ORIGIN must use https.", { status: 503 });
    }

    const incoming = new URL(request.url);
    const upstreamUrl = new URL(incoming.pathname + incoming.search, origin);
    const headers = new Headers(request.headers);
    headers.set("X-Forwarded-Host", incoming.host);
    headers.set("X-Forwarded-Proto", incoming.protocol.replace(":", ""));

    return fetch(upstreamUrl, new Request(request, { headers }));
  },
};
