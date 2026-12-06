from functools import wraps
from flask_jwt_extended import jwt_required, current_user
from app.services.common import failure

def require_permission(permission_name):
    """
    Memastikan pengguna sudah login dan memiliki permission
    yang dibutuhkan untuk mengakses endpoint.
    """

    def decorator(func):

        @wraps(func)
        @jwt_required()
        def wrapper(*args, **kwargs):

            # Pastikan pengguna dan role tersedia
            if current_user is None or current_user.role is None:
                return failure(
                    "Authenticated user or role not found",
                    401,
                    "INVALID_USER"
                )

            # Periksa permission pengguna
            user_permissions = {
                permission.name
                for permission in current_user.role.permissions
            }

            if permission_name not in user_permissions:
                return failure(
                    "You do not have permission to access this resource",
                    403,
                    "INSUFFICIENT_PERMISSION"
                )

            return func(*args, **kwargs)

        return wrapper

    return decorator
