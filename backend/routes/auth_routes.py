import re
from datetime import datetime
from flask import Blueprint, jsonify, request
from backend.services.db_service import get_db
from backend.middleware.security import hash_secret, verify_secret, generate_token, token_required

auth_bp = Blueprint("auth_bp", __name__)


def _profile_for_email(db, email):
    """Return the canonical user document for an account email without exposing credentials."""
    user = db["users"].find_one({"email": email})
    if user:
        return user

    for collection_name in ("consignors", "delivery_boy_schemas", "admins"):
        profile = db[collection_name].find_one({"email": email})
        if not profile:
            continue
        user_id = profile.get("user_id")
        if user_id:
            try:
                from bson import ObjectId
                user = db["users"].find_one({"_id": ObjectId(str(user_id))})
            except Exception:
                user = None
            if user:
                return user
        if profile.get("phone"):
            user = db["users"].find_one({"phone": str(profile["phone"])})
            if user:
                return user
    return None


def _login_response(user, name="User", email=""):
    role = str(user.get("role", "SENDER")).upper()
    token = generate_token(str(user["_id"]), role, str(user.get("phone", "")))
    return jsonify({
        "message": "Login successful",
        "token": token,
        "role": role,
        "name": name,
        "email": email,
    }), 200

@auth_bp.route("/api/auth/signup", methods=["POST"], endpoint="signup")
def signup():
    db = get_db()
    if db is None:
        return jsonify({"error": "Database not connected"}), 500
    data = request.get_json(force=True, silent=True) or {}
    phone = str(data.get("phone", "")).strip()
    name = str(data.get("name", "")).strip()
    password = str(data.get("password", "")).strip()
    email = str(data.get("email", "")).strip()
    role = str(data.get("role", "SENDER")).upper()

    if not phone or not name or not password:
        return jsonify({"error": "Missing required fields (name, phone, password)"}), 400

    if len(phone) != 10:
        return jsonify({"error": "Phone number must be exactly 10 digits"}), 400

    if email:
        if not re.match(r"[^@]+@[^@]+\.[^@]+", email):
            return jsonify({"error": "Invalid email format"}), 400

    if role not in ["SENDER", "PARTNER", "ADMIN"]:
        role = "SENDER"

    users_collection = db["users"]
    user = users_collection.find_one({"phone": phone})

    if user:
        return jsonify({"error": "User with this phone number already exists. Please login."}), 400

    hashed_pw = hash_secret(password)
    user_doc = {
        "phone": phone,
        "password": hashed_pw,
        "role": role,
        "status": "active",
        "created_at": datetime.utcnow()
    }
    result = users_collection.insert_one(user_doc)
    user_id = str(result.inserted_id)

    # Store profile in role-specific collection
    if role == "SENDER":
        consignor_doc = {
            "user_id": user_id,
            "name": name,
            "phone": phone,
            "email": email,
            "created_at": datetime.utcnow()
        }
        db["consignors"].insert_one(consignor_doc)
    elif role == "PARTNER":
        partner_doc = {
            "user_id": user_id,
            "name": name,
            "phone": phone,
            "email": email,
            "vehicle_type": data.get("vehicle_type", "Motorcycle"),
            "vehicle_number": data.get("vehicle_number", ""),
            "license_number": data.get("license_number", ""),
            "aadhaar": data.get("aadhaar", ""),
            "photo_verified": True,
            "is_online": True,
            "created_at": datetime.utcnow()
        }
        db["delivery_boy_schemas"].insert_one(partner_doc)

    token = generate_token(user_id, role, phone)

    return jsonify({
        "message": "User registered successfully",
        "token": token,
        "role": role,
        "name": name,
        "email": email
    }), 201

@auth_bp.route("/api/auth/login", methods=["POST"], endpoint="login")
def login():
    db = get_db()
    if db is None:
        return jsonify({"error": "Database not connected"}), 500
    data = request.get_json(force=True, silent=True) or {}
    phone = str(data.get("phone", "")).strip()
    password = str(data.get("password", "")).strip()

    if not phone or not password:
        return jsonify({"error": "Invalid credentials"}), 401

    if len(phone) != 10:
        return jsonify({"error": "Phone number must be exactly 10 digits"}), 400

    users_collection = db["users"]
    user = users_collection.find_one({"phone": phone})

    if not user or not verify_secret(password, user.get("password", "")):
        return jsonify({"error": "Invalid credentials"}), 401

    user_id = str(user["_id"])
    role = user.get("role", "SENDER")

    # Fetch name and email from profile collection
    name = "User"
    email = ""
    if role == "SENDER":
        profile = db["consignors"].find_one({"$or": [{"user_id": user_id}, {"phone": phone}]})
        if profile:
            name = profile.get("name", "User")
            email = profile.get("email", "")
    elif role == "PARTNER":
        profile = db["delivery_boy_schemas"].find_one({"$or": [{"user_id": user_id}, {"phone": phone}]})
        if profile:
            name = profile.get("name", "Partner")
            email = profile.get("email", "")

    return _login_response(user, name, email)


@auth_bp.route("/api/login", methods=["POST"], endpoint="admin_login")
def admin_login():
    """Website admin login. Android continues to use /api/auth/login by phone."""
    db = get_db()
    if db is None:
        return jsonify({"error": "Database not connected"}), 500

    data = request.get_json(force=True, silent=True) or {}
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))
    if not email or not password:
        return jsonify({"error": "Invalid credentials"}), 401

    user = _profile_for_email(db, email)
    # Existing application accounts store bcrypt in password; password_hash is
    # accepted only for a previously migrated account. Plaintext is rejected.
    stored_hash = (user or {}).get("password") or (user or {}).get("password_hash")
    if not user or not stored_hash or not verify_secret(password, stored_hash):
        return jsonify({"error": "Invalid credentials"}), 401
    if str(user.get("role", "")).upper() != "ADMIN":
        return jsonify({"error": "Admin access required"}), 403

    return _login_response(user, user.get("name", "Admin"), email)

@auth_bp.route("/api/user/profile", methods=["GET"], endpoint="get_user_profile")
@token_required
def get_user_profile():
    db = get_db()
    if db is None:
        return jsonify({"error": "Database not connected"}), 500
    phone = request.user.get("phone")
    role = request.user.get("role", "SENDER")
    user = db["users"].find_one({"phone": phone})
    if not user:
        return jsonify({"error": "User not found"}), 404

    user_id = str(user["_id"])
    name = "User"
    email = ""
    is_online = True

    if role == "SENDER":
        profile = db["consignors"].find_one({"$or": [{"user_id": user_id}, {"phone": phone}]})
        if profile:
            name = profile.get("name", "User")
            email = profile.get("email", "")
    elif role == "PARTNER":
        profile = db["delivery_boy_schemas"].find_one({"$or": [{"user_id": user_id}, {"phone": phone}]})
        if profile:
            name = profile.get("name", "Partner")
            email = profile.get("email", "")
            is_online = profile.get("is_online", True)

    resp = {
        "name": name,
        "phone": phone,
        "email": email,
        "role": role,
        "is_online": is_online
    }
    if role == "PARTNER" and profile:
        resp["vehicle_type"] = profile.get("vehicle_type", "Motorcycle")
        resp["vehicle_number"] = profile.get("vehicle_number", "")
        resp["license_number"] = profile.get("license_number", "")
        resp["aadhaar"] = profile.get("aadhaar", "")
    return jsonify(resp), 200

@auth_bp.route("/api/user/profile", methods=["PUT", "POST"], endpoint="update_user_profile")
@token_required
def update_user_profile():
    db = get_db()
    if db is None:
        return jsonify({"error": "Database not connected"}), 500
    phone = request.user.get("phone")
    role = request.user.get("role", "SENDER")
    user = db["users"].find_one({"phone": phone})
    if not user:
        return jsonify({"error": "User not found"}), 404

    user_id = str(user["_id"])
    data = request.get_json(force=True, silent=True) or {}
    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip()

    update_fields = {}
    if name:
        update_fields["name"] = name
    if email:
        if not re.match(r"[^@]+@[^@]+\.[^@]+", email):
            return jsonify({"error": "Invalid email format"}), 400
        update_fields["email"] = email
    else:
        update_fields["email"] = ""

    if role == "SENDER":
        db["consignors"].update_one(
            {"$or": [{"user_id": user_id}, {"phone": phone}]},
            {"$set": update_fields},
            upsert=True
        )
    elif role == "PARTNER":
        db["delivery_boy_schemas"].update_one(
            {"$or": [{"user_id": user_id}, {"phone": phone}]},
            {"$set": update_fields},
            upsert=True
        )

    return jsonify({
        "message": "Profile updated successfully",
        "name": name if name else "User",
        "phone": phone,
        "email": email,
        "role": role
    }), 200
