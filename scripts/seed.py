import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from run import app
from app.extensions import db
from app.models import (
    LogSource,
    SecurityEvent,
    DetectionRule,
    Alert,
    Investigation,
    Role,
    Permission,
)


# Daftar permission sistem
PERMISSIONS = {
    "log_sources:read": "Melihat sumber log",
    "log_sources:create": "Menambahkan sumber log",
    "log_sources:update": "Mengubah sumber log",
    "log_sources:delete": "Menghapus sumber log",

    "security_events:read": "Melihat security events",
    "security_events:create": "Memasukkan security events",

    "detection_rules:read": "Melihat detection rules",
    "detection_rules:create": "Membuat detection rules",
    "detection_rules:update": "Mengubah detection rules",
    "detection_rules:delete": "Menghapus detection rules",

    "alerts:read": "Melihat alerts",
    "alerts:create": "Membuat alerts",
    "alerts:update": "Mengubah alerts",
    "alerts:delete": "Menghapus alerts",

    "investigations:read": "Melihat investigations",
    "investigations:create": "Membuat investigations",
    "investigations:update": "Mengubah investigations",
    "investigations:delete": "Menghapus investigations",

    "users:manage": "Mengelola pengguna",
    "roles:manage": "Mengelola role dan permission",
    "audit_logs:read": "Melihat audit logs",
}


# Permission untuk masing-masing role
ROLE_PERMISSIONS = {
    "admin": list(PERMISSIONS.keys()),

    "analyst": [
        "log_sources:read",
        "log_sources:create",
        "log_sources:update",

        "security_events:read",
        "security_events:create",

        "detection_rules:read",
        "detection_rules:create",
        "detection_rules:update",

        "alerts:read",
        "alerts:create",
        "alerts:update",

        "investigations:read",
        "investigations:create",
        "investigations:update",
    ],

    "viewer": [
        "log_sources:read",
        "security_events:read",
        "detection_rules:read",
        "alerts:read",
        "investigations:read",
    ],
}


ROLE_DESCRIPTIONS = {
    "admin": "Administrator with full system access",
    "analyst": "Security analyst with operational access",
    "viewer": "Read-only access to SOC resources",
}


def seed_rbac():
    """Create or synchronize baseline roles and permissions."""

    permission_objects = {}

    for name, description in PERMISSIONS.items():
        permission = Permission.query.filter_by(name=name).first()

        if permission is None:
            permission = Permission(
                name=name,
                description=description
            )
            db.session.add(permission)

        permission_objects[name] = permission

    db.session.flush()

    for role_name, permission_names in ROLE_PERMISSIONS.items():
        role = Role.query.filter_by(name=role_name).first()

        if role is None:
            role = Role(
                name=role_name,
                description=ROLE_DESCRIPTIONS[role_name]
            )
            db.session.add(role)

        role.description = ROLE_DESCRIPTIONS[role_name]

        # Sinkronisasi permission role dengan konfigurasi seed
        role.permissions = [
            permission_objects[name]
            for name in permission_names
        ]

    db.session.flush()
    print("RBAC roles and permissions synchronized.")


def seed_demo_data():
    """Insert synthetic SOC demo data if it does not exist."""

    if LogSource.query.first():
        print("Seed skipped: log sources already exist.")
        return

    source = LogSource(
        name="Demo Linux Server",
        source_type="linux_syslog",
        host="demo-server.local",
        environment="staging",
        status="active"
    )

    rule = DetectionRule(
        name="Repeated Failed Login",
        description="Detects simulated repeated authentication failures.",
        event_type="authentication_failure",
        severity_threshold="high",
        is_enabled=True
    )

    db.session.add_all([source, rule])
    db.session.flush()

    event = SecurityEvent(
        source_id=source.id,
        event_type="authentication_failure",
        severity="high",
        source_ip="192.0.2.55",
        destination_ip="192.0.2.10",
        username="demo-user",
        message="Synthetic event: repeated failed login attempts."
    )

    db.session.add(event)
    db.session.flush()

    alert = Alert(
        event_id=event.id,
        rule_id=rule.id,
        title="Possible brute-force activity (simulation)",
        severity="high",
        status="new"
    )

    db.session.add(alert)
    db.session.flush()

    investigation = Investigation(
        alert_id=alert.id,
        analyst_name="SOC Analyst Demo",
        findings="Synthetic investigation record; no real host was accessed.",
        action_taken="Recorded for demonstration",
        status="open"
    )

    db.session.add(investigation)
    print("Synthetic SOC demo data inserted.")


if __name__ == "__main__":
    with app.app_context():
        try:
            db.create_all()

            seed_rbac()
            seed_demo_data()

            db.session.commit()
            print("Database seeding completed successfully.")

        except Exception:
            db.session.rollback()
            raise
