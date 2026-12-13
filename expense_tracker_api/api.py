from flask import Blueprint, g, jsonify
from .models import User
from .security import admin_required, token_required

api_bp = Blueprint("api", __name__)

@api_bp.get("/health")
def health():
    return jsonify({"status": "ok"}), 200

@api_bp.get("/admin/ping")
@token_required
def admin_ping():
    if g.role != "admin":
        return jsonify({
            "code": "forbidden",
            "message": "Admin privileges required",
            "fields": {},
        }), 403

    return jsonify({
        "status": "ok",
        "message": "Welcome, admin",
        "user_id": g.user_id,
        "role": g.role,
    }), 200

@api_bp.get("/admin/stats")
@admin_required
def admin_stats():
    total_users = User.query.count()
    return jsonify({
        "status": "ok",
        "total_users": total_users,
    }), 200
