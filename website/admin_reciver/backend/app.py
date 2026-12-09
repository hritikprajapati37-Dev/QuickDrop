import os
import uuid
import bcrypt
import jwt
from datetime import datetime, timedelta
from functools import wraps
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify, request, send_from_directory
from pymongo import MongoClient, ReturnDocument

backend_dir = Path(__file__).resolve().parent
load_dotenv(backend_dir / ".env")
load_dotenv(backend_dir.parents[2] / "backend" / ".env")
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "").strip()

if not JWT_SECRET_KEY:
    raise RuntimeError("JWT_SECRET_KEY is not configured. Set it in backend/.env")

mongo_uri = os.getenv("MONGO_URI", "").strip()
if mongo_uri and not mongo_uri.startswith(("mongodb://", "mongodb+srv://")):
    mongo_uri = "mongodb+srv://" + mongo_uri

if not mongo_uri:
    raise RuntimeError("MONGO_URI is not configured. Set it in backend/.env")

mongo_db_name = os.getenv("MONGO_DB_NAME", "quick_dropDB").strip() or "quick_dropDB"
mongo_client = MongoClient(mongo_uri, serverSelectionTimeoutMS=5000)
database = mongo_client[mongo_db_name]
users_collection = database["users"]
orders_collection = database["orders"]

web_root = backend_dir.parent
app = Flask(__name__)


DEFAULT_USERS = [
    {"id": "usr_c1", "full_name": "Alex Morgan", "email": "alex.morgan@quickdrop.io", "mobile_number": "9876543210", "role": "consignor", "address": "123 Tech Park, Sharma Heights", "profile_image": "https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=120"},
    {"id": "usr_c2", "full_name": "Riya Shah", "email": "riya.shah@quickdrop.io", "mobile_number": "9823456789", "role": "consignor", "address": "45 Galleria Mall Rd, Sector 4", "profile_image": "https://images.unsplash.com/photo-1494790108377-be9c29b29330?w=120"},
    {"id": "usr_d1", "full_name": "Rahul Sharma", "email": "rahul.rider@quickdrop.io", "mobile_number": "9898765432", "role": "delivery_boy", "address": "B-12 Courier Colony, Metro South", "vehicle": "Hero Electric Optima", "reg_number": "MH 01 AB 1234", "status": "Online"},
    {"id": "usr_d2", "full_name": "Neha Patel", "email": "neha.rider@quickdrop.io", "mobile_number": "9887654321", "role": "delivery_boy", "address": "402 Green View Apts", "vehicle": "TVS Jupiter", "reg_number": "MH 02 XY 5521", "status": "Online"},
]

DEFAULT_ORDERS = [
    {"order_id": "#QD-9284", "consignor_id": "usr_c1", "consignee_name": "Rahul Sharma", "consignee_mobile": "9822012345", "delivery_boy_id": "usr_d1", "pickup_address": "123 Tech Park, Sharma Heights", "delivery_address": "456 Elm Street, Apt 4B, Sharma Heights", "distance_km": 1.6, "delivery_charge": 115, "platform_fee": 5, "total_amount": 120, "order_status": "Picked_Up", "otp": "4829", "item": {"category": "Document Express", "sub_category": "Confidential Contract", "quantity": 1, "weight": "0.5kg"}, "payment": {"transaction_id": "TXN-QD-9284-8831", "payment_status": "Paid", "total_amount": 120}},
    {"order_id": "#QD-9287", "consignor_id": "usr_c1", "consignee_name": "Kunal Verma", "consignee_mobile": "9845019283", "delivery_boy_id": "usr_d1", "pickup_address": "123 Tech Park", "delivery_address": "456 Elm Street", "distance_km": 2.4, "delivery_charge": 115, "platform_fee": 5, "total_amount": 120, "order_status": "Delivered", "otp": "1194", "item": {"category": "Document Express", "sub_category": "Legal Papers", "quantity": 1, "weight": "0.5kg"}, "payment": {"transaction_id": "TXN-QD-9287-4102", "payment_status": "Paid", "total_amount": 120}},
    {"order_id": "#QD-9288", "consignor_id": "usr_c2", "consignee_name": "Ananya Sen", "consignee_mobile": "9833445566", "delivery_boy_id": "usr_d2", "pickup_address": "88 Innovation Hub", "delivery_address": "456 Elm Street, Apt 4B", "distance_km": 1.2, "delivery_charge": 145, "platform_fee": 5, "total_amount": 150, "order_status": "Assigned", "otp": "7743", "item": {"category": "Groceries", "sub_category": "Artisanal Coffee Beans", "quantity": 2, "weight": "1kg"}, "payment": {"transaction_id": "TXN-QD-9288-7743", "payment_status": "Pending", "total_amount": 150}},
]


def public_document(document):
    if document is None:
        return None
    document = dict(document)
    document.pop("_id", None)
    document.pop("password", None)
    document.pop("password_hash", None)
    return document


def public_documents(documents):
    return [public_document(document) for document in documents]


@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, PATCH, DELETE, OPTIONS"
    return response


@app.route("/")
def index():
    return send_from_directory(web_root, "admin.html")


@app.route("/<path:filename>")
def static_files(filename):
    requested_file = web_root / filename
    if requested_file.is_file():
        return send_from_directory(web_root, filename)
    return jsonify({"error": "Not found"}), 404



def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if request.method == "OPTIONS":
            return "", 204
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return jsonify({"error": "Admin sign-in required"}), 401
        try:
            payload = jwt.decode(auth_header[7:], JWT_SECRET_KEY, algorithms=["HS256"])
        except jwt.InvalidTokenError:
            return jsonify({"error": "Admin session expired. Sign in again."}), 401
        if payload.get("role") != "ADMIN":
            return jsonify({"error": "Admin access required"}), 403
        request.admin = payload
        return view(*args, **kwargs)
    return wrapped


@app.route("/api/login", methods=["POST", "OPTIONS"])
def admin_login():
    if request.method == "OPTIONS":
        return "", 204
    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))
    user = users_collection.find_one({"email": email}) if email else None
    stored_password = (user or {}).get("password", "")
    try:
        password_ok = bool(stored_password) and bcrypt.checkpw(password.encode("utf-8"), stored_password.encode("utf-8"))
    except (ValueError, TypeError):
        password_ok = False
    if not user or not password_ok:
        return jsonify({"error": "Invalid email or password"}), 401
    if user.get("role") != "ADMIN":
        return jsonify({"error": "This account does not have admin access"}), 403
    now = datetime.utcnow()
    token = jwt.encode({
        "sub": str(user["_id"]),
        "role": "ADMIN",
        "email": email,
        "iat": now,
        "exp": now + timedelta(hours=8),
    }, JWT_SECRET_KEY, algorithm="HS256")
    return jsonify({"token": token, "name": user.get("name", user.get("full_name", "Admin"))})

@app.route("/api/health")
def health():
    try:
        database.command("ping")
        return jsonify({"ok": True, "database": mongo_db_name})
    except Exception as exc:
        return jsonify({"ok": False, "database": mongo_db_name, "error": str(exc)}), 503


@app.route("/api/bootstrap")
@admin_required
def bootstrap():
    users = public_documents(users_collection.find({}))
    orders = public_documents(orders_collection.find({}))

    return jsonify({"users": users, "orders": orders})


@app.route("/api/reset", methods=["POST"])
@admin_required
def reset_data():
    return jsonify({"error": "Resetting live users and orders is disabled"}), 410


@app.route("/api/users", methods=["GET", "POST", "OPTIONS"])
@admin_required
def users():
    if request.method == "OPTIONS":
        return "", 204

    if request.method == "POST":
        user = request.get_json(silent=True) or {}
        if not user.get("id"):
            prefix = "usr_d_" if user.get("role") == "delivery_boy" else "usr_c_"
            user["id"] = prefix + uuid.uuid4().hex[:6]
        users_collection.insert_one(dict(user))
        return jsonify(user), 201

    return jsonify(public_documents(users_collection.find({})))


@app.route("/api/users/<id>/status", methods=["PATCH", "OPTIONS"])
@admin_required
def update_user_status(id):
    if request.method == "OPTIONS":
        return "", 204

    body = request.get_json(silent=True) or {}
    updated = users_collection.find_one_and_update(
        {"id": id},
        {"$set": {"status": body.get("status")}},
        return_document=ReturnDocument.AFTER,
    )
    if updated is None:
        return jsonify({"error": "User not found"}), 404
    return jsonify(public_document(updated))


@app.route("/api/users/<id>", methods=["DELETE", "OPTIONS"])
@admin_required
def delete_user(id):
    if request.method == "OPTIONS":
        return "", 204

    result = users_collection.delete_one({"id": id})
    if result.deleted_count == 0:
        return jsonify({"error": "User not found"}), 404
    return "", 204


@app.route("/api/orders", methods=["GET", "POST", "DELETE", "OPTIONS"])
@admin_required
def orders():
    if request.method == "OPTIONS":
        return "", 204

    if request.method == "POST":
        order = request.get_json(silent=True) or {}
        orders_collection.insert_one(dict(order))
        return jsonify(order), 201

    if request.method == "DELETE":
        order_id = request.args.get("orderId", "")
        result = orders_collection.delete_one({"order_id": order_id})
        if result.deleted_count == 0:
            return jsonify({"error": "Order not found"}), 404
        return "", 204

    return jsonify(public_documents(orders_collection.find({})))


@app.route("/api/orders/lookup")
@admin_required
def lookup_order():
    order_id = request.args.get("orderId", "#QD-9284")
    order = orders_collection.find_one({"order_id": order_id})
    if order is None:
        return jsonify({"error": "Order not found"}), 404
    return jsonify(public_document(order))


@app.route("/api/orders/status", methods=["PATCH", "OPTIONS"])
@admin_required
def update_order_status():
    if request.method == "OPTIONS":
        return "", 204

    order_id = request.args.get("orderId", "")
    body = request.get_json(silent=True) or {}
    updated = orders_collection.find_one_and_update(
        {"order_id": order_id},
        {"$set": {"order_status": body.get("status")}},
        return_document=ReturnDocument.AFTER,
    )
    if updated is None:
        return jsonify({"error": "Order not found"}), 404
    return jsonify(public_document(updated))


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5001"))
    app.run(host="localhost", port=port, debug=True)
