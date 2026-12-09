import os
import hashlib
import time
from datetime import datetime
from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_limiter import Limiter
from backend.services.db_service import init_db, get_db
from backend.routes.auth_routes import auth_bp
from backend.routes.order_routes import order_bp
from backend.routes.delivery_routes import delivery_bp
from backend.routes.admin_routes import admin_bp
from backend.middleware.security import token_required

app = Flask(__name__, static_folder='../', static_url_path='')

app.config['MAX_CONTENT_LENGTH'] = 1 * 1024 * 1024  # 1MB max request size
app.config['RATELIMIT_HEADERS_ENABLED'] = True

CORS(app, resources={r"/*": {"origins": "*"}}, supports_credentials=True)

def rate_limit_key():
    """Rate-limit authenticated callers separately when a hosting proxy shares an IP."""
    authorization = request.headers.get("Authorization", "")
    if authorization.startswith("Bearer "):
        token_fingerprint = hashlib.sha256(authorization[7:].encode("utf-8")).hexdigest()[:24]
        return "token:" + token_fingerprint
    return request.headers.get("X-Forwarded-For", request.remote_addr or "anonymous").split(",")[0].strip()

limiter = Limiter(
    app=app,
    key_func=rate_limit_key,
    default_limits=["2000 per day", "300 per hour"],
    storage_uri="memory://"
)

db = None
try:
    db = init_db()
except Exception as e:
    db = None
    print(f"Startup DB deferred initialization error: {type(e).__name__}")

@app.before_request
def disable_limiter_in_testing():
    if app.config.get("TESTING"):
        limiter.enabled = False

@app.after_request
def set_security_headers(response):
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
    response.headers['Content-Security-Policy'] = "default-src 'self' 'unsafe-inline' cdn.tailwindcss.com fonts.googleapis.com fonts.gstatic.com"
    return response

@app.errorhandler(404)
def not_found(e):
    return jsonify({"error": "Resource not found"}), 404

@app.errorhandler(500)
def internal_error(e):
    return jsonify({"error": "An internal server error occurred"}), 500

@app.errorhandler(429)
def rate_limit_exceeded(e):
    response = jsonify({"error": "Rate limit exceeded. Please try again later."})
    retry_after = getattr(e, "retry_after", None)
    if retry_after is not None:
        response.headers["Retry-After"] = str(max(1, int(retry_after)))
    return response, 429

# Register blueprints
app.register_blueprint(auth_bp)
app.register_blueprint(order_bp)
app.register_blueprint(delivery_bp)
app.register_blueprint(admin_bp)

@app.route("/")
def index():
    active_db = get_db()
    return jsonify({
        "status": "running",
        "database": "quick_dropDB",
        "connected": active_db is not None
    })

@app.route("/health")
@app.route("/api/health")
def health_check():
    """Public liveness/readiness check without leaking database details."""
    started = time.perf_counter()
    try:
        from backend.services import db_service
        database = db_service.get_db()
        if database is None or db_service.mongo_client is None:
            raise RuntimeError("Database client is unavailable")
        db_service.mongo_client.admin.command("ping")
        return jsonify({
            "status": "healthy",
            "service": "quickdrop-backend",
            "database": "connected",
            "latency_ms": round((time.perf_counter() - started) * 1000, 1),
            "timestamp": datetime.utcnow().isoformat()
        }), 200
    except Exception:
        return jsonify({
            "status": "unhealthy",
            "service": "quickdrop-backend",
            "database": "unavailable",
            "timestamp": datetime.utcnow().isoformat()
        }), 503

@app.route("/api/internal/db-health")
@app.route("/test-db")
def test_db():
    """Admin-protected database readiness probe for deployment diagnostics."""
    return _protected_db_health()

@token_required("ADMIN")
def _protected_db_health():
    from backend.services import db_service
    started = time.perf_counter()
    database = db_service.get_db()
    if database is None:
        return jsonify({
            "success": False,
            "message": "Database not connected."
        }), 500
    try:
        if db_service.mongo_client is not None:
            db_service.mongo_client.admin.command('ping')
        return jsonify({
            "success": True,
            "database": "connected",
            "latency_ms": round((time.perf_counter() - started) * 1000, 1)
        }), 200
    except Exception:
        return jsonify({
            "success": False,
            "database": "unavailable"
        }), 500

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(debug=False, host="0.0.0.0", port=port)
