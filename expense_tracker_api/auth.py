import re
from flask import Blueprint, jsonify, request
from werkzeug.security import generate_password_hash
from .extensions import db
from .models import User

auth_bp = Blueprint("auth", __name__)

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def error_response(status: int, code: str, message: str, fields: dict | None = None):
    return jsonify({
        "code": code,
        "message": message,
        "fields": fields or {},
    }), status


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
