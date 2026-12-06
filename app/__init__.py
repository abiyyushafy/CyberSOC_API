from flask import Flask, jsonify
from config import Config
from app.extensions import db, migrate, jwt, limiter
from app.controllers.api import api_bp
from app.controllers.auth import auth_bp
from app.models import User
from app.services.common import failure


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)

    if test_config:
        app.config.update(test_config)

    # Konfigurasi JWT
    app.config.setdefault("JWT_SECRET_KEY", app.config["SECRET_KEY"])
    app.config.setdefault("JWT_ACCESS_TOKEN_EXPIRES", 900)
    app.config.setdefault("JWT_REFRESH_TOKEN_EXPIRES", 2592000)

    # Inisialisasi ekstensi
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    limiter.init_app(app)

    # Registrasi model
    from app import models

    # JWT user lookup
    @jwt.user_lookup_loader
    def user_lookup_callback(_jwt_header, jwt_data):
        try:
            user_id = int(jwt_data["sub"])
        except (ValueError, TypeError, KeyError):
            return None

        user = db.session.get(User, user_id)

        if user and user.is_active:
            return user

        return None

    @jwt.user_lookup_error_loader
    def user_lookup_error_callback(_jwt_header, _jwt_data):
        return failure(
            "User not found or account is inactive",
            401,
            "INVALID_USER"
        )

    @jwt.unauthorized_loader
    def missing_token_callback(reason):
        return failure(
            "Authentication token is required",
            401,
            "MISSING_TOKEN"
        )

    @jwt.invalid_token_loader
    def invalid_token_callback(reason):
        return failure(
            "Invalid authentication token",
            401,
            "INVALID_TOKEN"
        )

    @jwt.expired_token_loader
    def expired_token_callback(_jwt_header, _jwt_data):
        return failure(
            "Authentication token has expired",
            401,
            "TOKEN_EXPIRED"
        )

    # Registrasi blueprint API lama
    app.register_blueprint(
        api_bp,
        url_prefix="/api/v1"
    )

    # Registrasi blueprint autentikasi
    app.register_blueprint(
        auth_bp,
        url_prefix="/api/v1/auth"
    )

    @app.get("/")
    def index():
        return jsonify({
            "service": "CyberSOC API",
            "version": "1.0.0",
            "description": "Security event monitoring and incident response API"
        })

    @app.errorhandler(404)
    def not_found(_):
        return jsonify({
            "success": False,
            "error": {
                "code": "NOT_FOUND",
                "message": "Resource or endpoint not found"
            }
        }), 404

    @app.errorhandler(405)
    def method_not_allowed(_):
        return jsonify({
            "success": False,
            "error": {
                "code": "METHOD_NOT_ALLOWED",
                "message": "HTTP method not allowed"
            }
        }), 405

    @app.errorhandler(500)
    def internal_error(_):
        db.session.rollback()
        return jsonify({
            "success": False,
            "error": {
                "code": "INTERNAL_SERVER_ERROR",
                "message": "Unexpected server error"
            }
        }), 500

    return app