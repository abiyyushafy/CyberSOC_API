import pytest
from app import create_app
from app.extensions import db
from app.models import Role, Permission, User
from flask_jwt_extended import create_access_token


PERMISSIONS = [
    "log_sources:read",
    "log_sources:create",
    "log_sources:update",
    "log_sources:delete",

    "security_events:read",
    "security_events:create",

    "detection_rules:read",
    "detection_rules:create",
    "detection_rules:update",
    "detection_rules:delete",

    "alerts:read",
    "alerts:create",
    "alerts:update",
    "alerts:delete",

    "investigations:read",
    "investigations:create",
    "investigations:update",
    "investigations:delete",

    "users:manage",
    "roles:manage",
    "audit_logs:read",
]


@pytest.fixture()
def app():
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite://",
        "SECRET_KEY": "test-secret-key-for-cybersoc-api-2026",
        "JWT_SECRET_KEY": "test-jwt-secret-for-cybersoc-api-2026",
        "RATELIMIT_ENABLED": False
    })

    with app.app_context():
        db.create_all()

        # Membuat seluruh permission
        permission_objects = {}

        for permission_name in PERMISSIONS:
            permission = Permission(
                name=permission_name,
                description=f"Permission for {permission_name}"
            )
            db.session.add(permission)
            permission_objects[permission_name] = permission

        # Membuat role
        admin_role = Role(
            name="admin",
            description="Full system access"
        )

        analyst_role = Role(
            name="analyst",
            description="SOC operational access"
        )

        viewer_role = Role(
            name="viewer",
            description="Read-only access"
        )

        db.session.add_all([
            admin_role,
            analyst_role,
            viewer_role
        ])

        db.session.flush()

        # Admin mendapatkan seluruh permission
        admin_role.permissions = list(permission_objects.values())

        # Analyst tidak mendapatkan permission administratif
        analyst_permissions = [
            name for name in PERMISSIONS
            if name not in {
                "users:manage",
                "roles:manage",
                "audit_logs:read",
                "log_sources:delete",
                "detection_rules:delete",
                "alerts:delete",
                "investigations:delete"
            }
        ]

        analyst_role.permissions = [
            permission_objects[name]
            for name in analyst_permissions
        ]

        # Viewer hanya mendapatkan permission membaca
        viewer_permissions = [
            "log_sources:read",
            "security_events:read",
            "detection_rules:read",
            "alerts:read",
            "investigations:read"
        ]

        viewer_role.permissions = [
            permission_objects[name]
            for name in viewer_permissions
        ]

        db.session.commit()

        yield app

        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def admin_client(app):
    client = app.test_client()

    with app.app_context():
        admin_role = Role.query.filter_by(name="admin").first()

        admin = User(
            username="testadmin",
            email="admin@example.com",
            role_id=admin_role.id,
            is_active=True
        )

        admin.set_password("AdminPassword123!")

        db.session.add(admin)
        db.session.commit()

        access_token = create_access_token(
            identity=str(admin.id)
        )

    client.environ_base["HTTP_AUTHORIZATION"] = (
        f"Bearer {access_token}"
    )

    return client


@pytest.fixture()
def role_client(app):
    def create_client(role_name):
        client = app.test_client()

        with app.app_context():
            role = Role.query.filter_by(name=role_name).first()

            if role is None:
                raise ValueError(f"Role {role_name} not found")

            user = User(
                username=f"test_{role_name}",
                email=f"{role_name}@example.com",
                role_id=role.id,
                is_active=True
            )

            user.set_password("TestPassword123!")

            db.session.add(user)
            db.session.commit()

            token = create_access_token(
                identity=str(user.id)
            )

        client.environ_base["HTTP_AUTHORIZATION"] = (
            f"Bearer {token}"
        )

        return client

    return create_client
