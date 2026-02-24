from __future__ import annotations

from flask import Flask

from .config import Config
from .extensions import cors, db, limiter
from .routes.auth import bp as auth_bp
from .routes.health import bp as health_bp
from .routes.security import bp as security_bp
from .utils.errors import register_error_handlers
from .utils.security_headers import apply_security_headers
from .utils.csrf import csrf_protect


def create_app() -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config())

    db.init_app(app)
    limiter.init_app(app)
    cors.init_app(
        app,
        resources={r"/api/*": {"origins": app.config["FRONTEND_ORIGIN"]}},
        supports_credentials=True,
    )

    register_error_handlers(app)
    apply_security_headers(app)
    csrf_protect(app)

    app.register_blueprint(health_bp)
    app.register_blueprint(security_bp)
    app.register_blueprint(auth_bp)

    return app
