from flask import Blueprint, request
from flask_jwt_extended import (
    create_access_token,
    create_refresh_token,
    jwt_required,
    current_user,
    get_jwt_identity,
)
from app.extensions import db, limiter
from app.models import User, Role, AuditLog
from app.services.common import success, failure, body_json, missing_fields


auth_bp = Blueprint("auth", __name__)


def record_audit(user_id, action, details=None):
    """Record authentication-related activity."""

    log = AuditLog(
        user_id=user_id,
        action=action,
        resource="authentication",
        details=details,
        ip_address=request.remote_addr
    )

    db.session.add(log)


@auth_bp.post("/register")
@limiter.limit("3 per hour")
def register():
    payload, error = body_json()
    if error:
        return error

    missing = missing_fields(
        payload,
        ["username", "email", "password"]
    )

    if missing:
        return failure(
            "Required fields are missing",
            422,
            details={"fields": missing}
        )

    username = payload["username"]
    email = payload["email"]
    password = payload["password"]

    if not isinstance(username, str):
        return failure("Invalid username", 422)

    if not isinstance(email, str):
        return failure("Invalid email address", 422)

    if not isinstance(password, str):
        return failure("Invalid password", 422)

    username = username.strip()
    email = email.strip().lower()

    if not username or not email:
        return failure("Username and email cannot be empty", 422)

    existing = User.query.filter(
        (User.username == username) |
        (User.email == email)
    ).first()

    if existing:
        return failure(
            "Username or email already exists",
            409,
            "DUPLICATE_RESOURCE"
        )

    # Registrasi publik selalu mendapatkan role viewer.
    viewer_role = Role.query.filter_by(name="viewer").first()

    if not viewer_role:
        return failure(
            "Default viewer role is not configured",
            503,
            "AUTH_CONFIGURATION_ERROR"
        )

    user = User(
        username=username,
        email=email,
        role_id=viewer_role.id,
        is_active=True
    )

    user.set_password(password)

    db.session.add(user)
    db.session.flush()

    record_audit(
        user.id,
        "user.register",
        "Public user registration"
    )

    db.session.commit()

    return success(
        user.to_dict(),
        "User registered successfully",
        201
    )


@auth_bp.post("/login")
@limiter.limit("5 per minute")
def login():
    payload, error = body_json()
    if error:
        return error

    missing = missing_fields(payload, ["email", "password"])

    if missing:
        return failure(
            "Required fields are missing",
            422,
            details={"fields": missing}
        )

    email = payload["email"]
    password = payload["password"]

    if not isinstance(email, str) or not isinstance(password, str):
        return failure("Invalid email or password", 422)

    email = email.strip().lower()

    if not email or not password:
        return failure("Email and password cannot be empty", 422)

    user = User.query.filter_by(email=email).first()

    if not user or not user.check_password(password):
        record_audit(
            user.id if user else None,
            "user.login_failed",
            "Invalid email or password"
        )
        db.session.commit()

        return failure(
            "Invalid email or password",
            401,
            "INVALID_CREDENTIALS"
        )

    if not user.is_active:
        record_audit(
            user.id,
            "user.login_blocked",
            "Inactive account attempted login"
        )
        db.session.commit()

        return failure(
            "Account is inactive",
            403,
            "ACCOUNT_INACTIVE"
        )

    access_token = create_access_token(
        identity=str(user.id)
    )

    refresh_token = create_refresh_token(
        identity=str(user.id)
    )

    record_audit(
        user.id,
        "user.login",
        "Successful login"
    )

    db.session.commit()

    return success(
        {
            "user": user.to_dict(),
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "Bearer"
        },
        "Login successful"
    )


@auth_bp.post("/refresh")
@jwt_required(refresh=True)
def refresh():
    user_id = get_jwt_identity()

    access_token = create_access_token(
        identity=user_id
    )

    record_audit(
        int(user_id),
        "user.token_refreshed",
        "Access token refreshed"
    )

    db.session.commit()

    return success(
        {"access_token": access_token},
        "Access token refreshed"
    )


@auth_bp.get("/me")
@jwt_required()
def me():
    return success(
        current_user.to_dict(),
        "Authenticated user profile"
    )
