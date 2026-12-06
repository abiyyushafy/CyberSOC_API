from app.models import AuditLog, User

def test_register_creates_audit_log(client, app):
    response = client.post("/api/v1/auth/register", json={
        "username": "audituser",
        "email": "audit@example.com",
        "password": "StrongPassword123!"
    })

    assert response.status_code == 201

    with app.app_context():
        log = AuditLog.query.filter_by(
            action="user.register"
        ).first()

        assert log is not None
        assert log.resource == "authentication"
        assert log.user_id is not None
        assert log.ip_address is not None


def test_successful_login_creates_audit_log(client, app):
    client.post("/api/v1/auth/register", json={
        "username": "loginuser",
        "email": "login@example.com",
        "password": "StrongPassword123!"
    })

    response = client.post("/api/v1/auth/login", json={
        "email": "login@example.com",
        "password": "StrongPassword123!"
    })

    assert response.status_code == 200

    with app.app_context():
        log = AuditLog.query.filter_by(
            action="user.login"
        ).first()

        assert log is not None
        assert log.user is not None
        assert log.user.username == "loginuser"


def test_failed_login_creates_audit_log(client, app):
    response = client.post("/api/v1/auth/login", json={
        "email": "unknown@example.com",
        "password": "WrongPassword123!"
    })

    assert response.status_code == 401

    with app.app_context():
        log = AuditLog.query.filter_by(
            action="user.login_failed"
        ).first()

        assert log is not None
        assert log.user_id is None


def test_inactive_user_login_creates_audit_log(client, app):
    client.post("/api/v1/auth/register", json={
        "username": "inactiveuser",
        "email": "inactive@example.com",
        "password": "StrongPassword123!"
    })

    with app.app_context():
        user = User.query.filter_by(
            email="inactive@example.com"
        ).first()

        user.is_active = False
        from app.extensions import db
        db.session.commit()

    response = client.post("/api/v1/auth/login", json={
        "email": "inactive@example.com",
        "password": "StrongPassword123!"
    })

    assert response.status_code == 403

    with app.app_context():
        log = AuditLog.query.filter_by(
            action="user.login_blocked"
        ).first()

        assert log is not None
        assert log.user_id is not None

def test_refresh_token_creates_audit_log(client, app):
    # Registrasi pengguna
    client.post("/api/v1/auth/register", json={
        "username": "refreshuser",
        "email": "refresh@example.com",
        "password": "StrongPassword123!"
    })

    # Login untuk memperoleh refresh token
    login_response = client.post("/api/v1/auth/login", json={
        "email": "refresh@example.com",
        "password": "StrongPassword123!"
    })

    assert login_response.status_code == 200

    refresh_token = login_response.get_json()["data"]["refresh_token"]

    # Gunakan refresh token
    response = client.post(
        "/api/v1/auth/refresh",
        headers={
            "Authorization": f"Bearer {refresh_token}"
        }
    )

    assert response.status_code == 200
    assert "access_token" in response.get_json()["data"]

    # Pastikan aktivitas refresh tercatat
    with app.app_context():
        log = AuditLog.query.filter_by(
            action="user.token_refreshed"
        ).first()

        assert log is not None
        assert log.resource == "authentication"
        assert log.user_id is not None
        assert log.user.username == "refreshuser"


def test_admin_can_access_audit_logs(admin_client):
    response = admin_client.get("/api/v1/audit-logs")

    assert response.status_code == 200

    result = response.get_json()
    assert result["success"] is True
    assert isinstance(result["data"], list)
    assert "page" in result["meta"]
    assert "per_page" in result["meta"]
    assert "total" in result["meta"]
    assert "pages" in result["meta"]


def test_viewer_cannot_access_audit_logs(role_client):
    client = role_client("viewer")

    response = client.get("/api/v1/audit-logs")

    assert response.status_code == 403
    assert response.get_json()["error"]["code"] == "INSUFFICIENT_PERMISSION"


def test_analyst_cannot_access_audit_logs(role_client):
    client = role_client("analyst")

    response = client.get("/api/v1/audit-logs")

    assert response.status_code == 403
    assert response.get_json()["error"]["code"] == "INSUFFICIENT_PERMISSION"


def test_audit_logs_filtering(admin_client, app):
    from app.extensions import db

    with app.app_context():
        db.session.add_all([
            AuditLog(
                action="log_source.created",
                resource="log_source",
                details="Created source"
            ),
            AuditLog(
                action="alert.created",
                resource="alert",
                details="Created alert"
            ),
            AuditLog(
                action="log_source.updated",
                resource="log_source",
                details="Updated source"
            )
        ])
        db.session.commit()

    response = admin_client.get(
        "/api/v1/audit-logs?action=log_source.created&resource=log_source"
    )

    assert response.status_code == 200

    result = response.get_json()
    assert result["success"] is True
    assert len(result["data"]) == 1
    assert result["data"][0]["action"] == "log_source.created"
    assert result["data"][0]["resource"] == "log_source"


def test_audit_logs_pagination(admin_client, app):
    from app.extensions import db

    with app.app_context():
        for index in range(15):
            db.session.add(
                AuditLog(
                    action=f"test.action.{index}",
                    resource="test_resource",
                    details=f"Test audit {index}"
                )
            )

        db.session.commit()

    response = admin_client.get(
        "/api/v1/audit-logs?page=1&per_page=5"
    )

    assert response.status_code == 200

    result = response.get_json()

    assert len(result["data"]) == 5
    assert result["meta"]["page"] == 1
    assert result["meta"]["per_page"] == 5
    assert result["meta"]["total"] == 15
    assert result["meta"]["pages"] == 3


def test_audit_logs_per_page_is_limited_to_100(admin_client):
    response = admin_client.get(
        "/api/v1/audit-logs?per_page=200"
    )

    assert response.status_code == 200
    assert response.get_json()["meta"]["per_page"] == 100
