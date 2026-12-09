import { DurableObject } from "cloudflare:workers";

const API_PREFIX = "/api";
const PORT = 8080;
const INACTIVITY_TIMEOUT_MS = 10 * 60 * 1000;

function jsonError(status, error) {
  return Response.json({ error }, {
    status,
    headers: { "cache-control": "no-store" },
  });
}

export class QuickDropBackend extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env);
    this.starting = undefined;
  }

  async fetch(request) {
    this.starting ??= this.startAndWaitForPort().finally(() => {
      this.starting = undefined;
    });

    try {
      await this.starting;
      const url = new URL(request.url);
      url.protocol = "http:";
      url.host = "container";
      const forwarded = new Request(url, request);
      forwarded.headers.delete("host");
      return this.ctx.container.getTcpPort(PORT).fetch(forwarded);
    } catch (error) {
      console.error("QuickDrop backend container is unavailable", error);
      return jsonError(503, "QuickDrop backend is temporarily unavailable.");
    }
  }

  async startAndWaitForPort() {
    if (!this.env.MONGO_URI || !this.env.JWT_SECRET_KEY) {
      throw new Error("MONGO_URI and JWT_SECRET_KEY must be configured as Worker secrets.");
    }

    const container = this.ctx.container;
    if (!container.running) {
      container.start({
        image: container.images.base,
        instance: "lite",
        // The Flask/PyMongo process needs direct TLS access to MongoDB Atlas.
        enableInternet: true,
        env: {
          MONGO_URI: this.env.MONGO_URI,
          JWT_SECRET_KEY: this.env.JWT_SECRET_KEY,
          ...(this.env.MONGO_DB_NAME ? { MONGO_DB_NAME: this.env.MONGO_DB_NAME } : {}),
        },
      });
    }

    await container.setInactivityTimeout(INACTIVITY_TIMEOUT_MS);
    const port = container.getTcpPort(PORT);
    let lastError;
    for (let attempt = 0; attempt < 100; attempt += 1) {
      try {
        const response = await port.fetch("http://container/health", {
          signal: AbortSignal.timeout(1000),
        });
        await response.body?.cancel();
        if (response.ok) return;
        lastError = new Error(`Container health returned ${response.status}`);
      } catch (error) {
        lastError = error;
      }
      await scheduler.wait(200);
    }
    throw new Error("QuickDrop backend container did not become ready", { cause: lastError });
  }
}

export default {
  fetch(request, env) {
    const pathname = new URL(request.url).pathname;
    if (
      pathname === API_PREFIX ||
      pathname.startsWith(`${API_PREFIX}/`) ||
      pathname === "/health" ||
      pathname === "/test-db" ||
      pathname === "/track" ||
      pathname.startsWith("/track/")
    ) {
      return env.QUICKDROP_BACKEND.getByName("primary").fetch(request);
    }
    if (pathname === "/") {
      return Response.redirect(new URL("/admin.html", request.url), 302);
    }
    return env.ASSETS.fetch(request);
  },
};
