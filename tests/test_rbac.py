import pytest

def test_endpoint_requires_authentication(client):
    response = client.get("/api/v1/log-sources")

    assert response.status_code == 401


def test_viewer_can_read_log_sources(role_client):
    viewer = role_client("viewer")

    response = viewer.get("/api/v1/log-sources")

    assert response.status_code == 200


def test_viewer_cannot_create_log_source(role_client):
    viewer = role_client("viewer")

    response = viewer.post("/api/v1/log-sources", json={
        "name": "Viewer Source",
        "source_type": "linux_syslog",
        "host": "viewer.local"
    })

    assert response.status_code == 403


def test_analyst_can_create_log_source(role_client):
    analyst = role_client("analyst")

    response = analyst.post("/api/v1/log-sources", json={
        "name": "Analyst Source",
        "source_type": "linux_syslog",
        "host": "analyst.local"
    })

    assert response.status_code == 201


def test_analyst_cannot_delete_log_source(role_client):
    analyst = role_client("analyst")

    # Buat data terlebih dahulu
    create_response = analyst.post("/api/v1/log-sources", json={
        "name": "Protected Source",
        "source_type": "linux_syslog",
        "host": "protected.local"
    })

    source_id = create_response.get_json()["data"]["id"]

    response = analyst.delete(
        f"/api/v1/log-sources/{source_id}"
    )

    assert response.status_code == 403


def test_admin_can_create_log_source(admin_client):
    response = admin_client.post("/api/v1/log-sources", json={
        "name": "Admin Source",
        "source_type": "linux_syslog",
        "host": "admin.local"
    })

    assert response.status_code == 201

@pytest.mark.parametrize("endpoint", [
    "/api/v1/security-events",
    "/api/v1/detection-rules",
    "/api/v1/alerts",
    "/api/v1/investigations",
])
def test_viewer_can_read_other_resources(role_client, endpoint):
    viewer = role_client("viewer")

    response = viewer.get(endpoint)

    assert response.status_code == 200


# Viewer tidak boleh membuat data pada resource SOC.
@pytest.mark.parametrize("endpoint", [
    "/api/v1/security-events",
    "/api/v1/detection-rules",
    "/api/v1/alerts",
    "/api/v1/investigations",
])
def test_viewer_cannot_create_other_resources(role_client, endpoint):
    viewer = role_client("viewer")

    response = viewer.post(endpoint, json={})

    assert response.status_code == 403


# Viewer tidak boleh mengubah data pada resource SOC.
@pytest.mark.parametrize("endpoint", [
    "/api/v1/log-sources/1",
    "/api/v1/detection-rules/1",
    "/api/v1/alerts/1",
    "/api/v1/investigations/1",
])
def test_viewer_cannot_update_resources(role_client, endpoint):
    viewer = role_client("viewer")

    response = viewer.patch(endpoint, json={})

    assert response.status_code == 403


# Analyst diizinkan mencapai validasi endpoint create.
@pytest.mark.parametrize("endpoint", [
    "/api/v1/security-events",
    "/api/v1/detection-rules",
    "/api/v1/alerts",
    "/api/v1/investigations",
])
def test_analyst_can_access_create_permission(role_client, endpoint):
    analyst = role_client("analyst")

    response = analyst.post(endpoint, json={})

    # 422 berarti permission lolos dan validasi payload dijalankan.
    assert response.status_code == 422


# Analyst diizinkan mencapai handler update.
@pytest.mark.parametrize("endpoint", [
    "/api/v1/log-sources/999",
    "/api/v1/detection-rules/999",
    "/api/v1/alerts/999",
    "/api/v1/investigations/999",
])
def test_analyst_can_access_update_permission(role_client, endpoint):
    analyst = role_client("analyst")

    response = analyst.patch(endpoint, json={})

    # 404 berarti permission lolos, tetapi data tidak ditemukan.
    assert response.status_code == 404