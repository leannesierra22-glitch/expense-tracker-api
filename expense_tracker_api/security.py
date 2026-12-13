from functools import wraps
import jwt
from flask import current_app, g, jsonify, request

def _unauthorized(message: str = "Missing or invalid token"):
    return jsonify({
        "code": "unauthorized",
        "message": message,
        "fields": {},
    }), 401

def token_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        parts = auth_header.split()
        if len(parts) != 2 or parts[0].lower() != "bearer":
            return _unauthorized("Authorization header must be Bearer <token>")

        token = parts[1]
        try:
            payload = jwt.decode(
                token,
                current_app.config["JWT_SECRET_KEY"],
                algorithms=["HS256"],
            )
            sub = payload.get("sub")
            if sub is None:
                return _unauthorized("Token missing subject claim")
            g.user_id = int(sub)
            g.role = payload.get("role", "user")
        except jwt.ExpiredSignatureError:
            return _unauthorized("Token has expired")
        except (jwt.InvalidTokenError, ValueError, TypeError):
            return _unauthorized("Invalid token")

        return fn(*args, **kwargs)

    return wrapper

def admin_required(fn):
    @wraps(fn)
    @token_required
    def wrapper(*args, **kwargs):
        if g.role != "admin":
            return jsonify({
                "code": "forbidden",
                "message": "Admin privileges required",
                "fields": {},
            }), 403
        return fn(*args, **kwargs)

    return wrapper
