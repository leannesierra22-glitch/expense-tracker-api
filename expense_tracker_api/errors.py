from flask import jsonify

def error_response(status: int, code: str, message: str, fields: dict | None = None):
    return jsonify({
        "code": code,
        "message": message,
        "fields": fields or {},
    }), status
