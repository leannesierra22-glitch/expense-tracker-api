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

    from .api import api_bp
    app.register_blueprint(api_bp, url_prefix="/api")

    from .auth import auth_bp
    app.register_blueprint(auth_bp, url_prefix="/auth")

    return app
