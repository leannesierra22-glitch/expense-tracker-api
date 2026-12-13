from datetime import datetime, timedelta, timezone
import re
import jwt
from flask import Blueprint, current_app, g, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash
from .extensions import db
from .models import User
from .security import token_required

auth_bp = Blueprint("auth", __name__)

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

def error_response(status: int, code: str, message: str, fields: dict | None = None):
    return jsonify({
        "code": code,
        "message": message,
        "fields": fields or {},
    }), status

def create_access_token(user: User) -> str:
    now = datetime.now(timezone.utc)
    lifetime_seconds = current_app.config["JWT_ACCESS_TOKEN_LIFETIME_SECONDS"]
    payload = {
        "sub": str(user.id),
        "role": user.role,
        "iat": now,
        "exp": now + timedelta(seconds=lifetime_seconds),
    }
    return jwt.encode(
        payload,
        current_app.config["JWT_SECRET_KEY"],
        algorithm="HS256",
    )

@auth_bp.post("/register")
def register():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response(400, "validation_error", "Invalid input", {"body": "Request body must be JSON"})

    fields = {}
    raw_email = data.get("email")
    raw_password = data.get("password")
    email = ""

    if not isinstance(raw_email, str) or not raw_email.strip():
        fields["email"] = "Email is required"
    else:
        email = raw_email.strip().lower()
        if len(email) > 255 or not EMAIL_REGEX.match(email):
            fields["email"] = "Must be a valid email address"

    if not isinstance(raw_password, str) or not raw_password:
        fields["password"] = "Password is required"
    elif len(raw_password) < 8:
        fields["password"] = "Password must be at least 8 characters long"
    elif len(raw_password) > 128:
        fields["password"] = "Password must be at most 128 characters long"

    if fields:
        return error_response(400, "validation_error", "Invalid input", fields)

    existing_user = User.query.filter_by(email=email).first()
    if existing_user:
        return error_response(
            409,
            "conflict",
            "Email is already in use",
            {"email": "Email is already in use"},
        )

    user = User(
        email=email,
        password_hash=generate_password_hash(raw_password),
    )
    db.session.add(user)
    db.session.commit()

    return jsonify(user.to_dict()), 201

@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response(400, "validation_error", "Invalid input", {"body": "Request body must be JSON"})

    fields = {}
    raw_email = data.get("email")
    raw_password = data.get("password")
    email = ""

    if not isinstance(raw_email, str) or not raw_email.strip():
        fields["email"] = "Email is required"
    else:
        email = raw_email.strip().lower()

    if not isinstance(raw_password, str) or not raw_password:
        fields["password"] = "Password is required"

    if fields:
        return error_response(400, "validation_error", "Invalid input", fields)

    user = User.query.filter_by(email=email).first()
    if not user or not check_password_hash(user.password_hash, raw_password):
        return error_response(401, "unauthorized", "Invalid email or password")

    access_token = create_access_token(user)
    return jsonify({
        "access_token": access_token,
        "token_type": "Bearer",
        "user": user.to_dict(),
    }), 200

@auth_bp.get("/me")
@token_required
def me():
    user = db.session.get(User, g.user_id)
    if not user:
        return error_response(401, "unauthorized", "User not found")
    return jsonify(user.to_dict()), 200

@auth_bp.patch("/me")
@token_required
def update_me():
    user = db.session.get(User, g.user_id)
    if not user:
        return error_response(401, "unauthorized", "User not found")

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response(400, "validation_error", "Invalid input", {"body": "Request body must be JSON"})

    allowed_fields = {"email"}
    disallowed = set(data.keys()) - allowed_fields
    if disallowed:
        fields = {key: "Field cannot be modified" for key in sorted(disallowed)}
        return error_response(400, "validation_error", "Invalid input", fields)

    raw_email = data.get("email")
    if not isinstance(raw_email, str) or not raw_email.strip():
        return error_response(400, "validation_error", "Invalid input", {"email": "Email is required"})

    email = raw_email.strip().lower()
    if len(email) > 255 or not EMAIL_REGEX.match(email):
        return error_response(400, "validation_error", "Invalid input", {"email": "Must be a valid email address"})

    if email != user.email:
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            return error_response(
                409,
                "conflict",
                "Email is already in use",
                {"email": "Email is already in use"},
            )
        user.email = email
        db.session.commit()

    return jsonify(user.to_dict()), 200

@auth_bp.post("/change-password")
@token_required
def change_password():
    user = db.session.get(User, g.user_id)
    if not user:
        return error_response(401, "unauthorized", "User not found")

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response(400, "validation_error", "Invalid input", {"body": "Request body must be JSON"})

    allowed_fields = {"current_password", "new_password"}
    disallowed = set(data.keys()) - allowed_fields
    if disallowed:
        fields = {key: "Field is not allowed" for key in sorted(disallowed)}
        return error_response(400, "validation_error", "Invalid input", fields)

    fields = {}
    current_password = data.get("current_password")
    new_password = data.get("new_password")

    if not isinstance(current_password, str) or not current_password:
        fields["current_password"] = "Current password is required"

    if not isinstance(new_password, str) or not new_password:
        fields["new_password"] = "New password is required"
    elif len(new_password) < 8:
        fields["new_password"] = "New password must be at least 8 characters long"
    elif len(new_password) > 128:
        fields["new_password"] = "New password must be at most 128 characters long"
    elif isinstance(current_password, str) and new_password == current_password:
        fields["new_password"] = "New password must be different from current password"

    if fields:
        return error_response(400, "validation_error", "Invalid input", fields)

    if not check_password_hash(user.password_hash, current_password):
        return error_response(401, "unauthorized", "Current password is incorrect")

    user.password_hash = generate_password_hash(new_password)
    db.session.commit()

    return jsonify({"message": "Password updated successfully"}), 200
