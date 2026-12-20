import os
from flask import Flask
from .config import DevelopmentConfig, config_map
from .extensions import db, migrate


def create_app(config_name: str | None = None) -> Flask:
    app = Flask(__name__)

    selected_env = (config_name or os.getenv("FLASK_ENV", "development")).lower()
    config_class = config_map.get(selected_env, DevelopmentConfig)
    app.config.from_object(config_class)

    db.init_app(app)
    from . import models  # noqa: F401
    migrate.init_app(app, db)

    from .api import api_bp, health
    app.register_blueprint(api_bp, url_prefix="/api")

    @app.get("/health")
    def root_health():
        return health()

    from .auth import auth_bp
    from .errors import error_response
    app.register_blueprint(auth_bp, url_prefix="/auth")

    @app.errorhandler(400)
    def handle_bad_request(err):
        return error_response(400, "bad_request", "Bad request")

    @app.errorhandler(401)
    def handle_unauthorized(err):
        return error_response(401, "unauthorized", "Authentication required")

    @app.errorhandler(403)
    def handle_forbidden(err):
        return error_response(403, "forbidden", "Forbidden")

    @app.errorhandler(404)
    def handle_not_found(err):
        return error_response(404, "not_found", "Resource not found")

    @app.errorhandler(405)
    def handle_method_not_allowed(err):
        return error_response(405, "method_not_allowed", "Method not allowed")

    @app.errorhandler(500)
    def handle_internal_server_error(err):
        db.session.rollback()
        return error_response(500, "internal_server_error", "Internal server error")

    return app
