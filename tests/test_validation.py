"""Testes de validacao de requisicoes."""

from fastapi.testclient import TestClient


def test_missing_content_type(test_client):
    response = test_client.post(
        "/imprimir",
        content=b"test data",
        headers={"X-Print-Job-Id": "job-001"},
    )
    assert response.status_code == 400
    data = response.json()
    assert data["code"] == "INVALID_CONTENT_TYPE"


def test_wrong_content_type(test_client):
    response = test_client.post(
        "/imprimir",
        content=b"test data",
        headers={
            "Content-Type": "application/json",
            "X-Print-Job-Id": "job-001",
        },
    )
    assert response.status_code == 400
    data = response.json()
    assert data["code"] == "INVALID_CONTENT_TYPE"


def test_missing_job_id(test_client):
    response = test_client.post(
        "/imprimir",
        content=b"test data",
        headers={"Content-Type": "application/octet-stream"},
    )
    assert response.status_code == 400
    data = response.json()
    assert data["code"] == "MISSING_JOB_ID"


def test_empty_payload(test_client):
    response = test_client.post(
        "/imprimir",
        content=b"",
        headers={
            "Content-Type": "application/octet-stream",
            "X-Print-Job-Id": "job-001",
        },
    )
    assert response.status_code == 400
    data = response.json()
    assert data["code"] == "PAYLOAD_EMPTY"


def test_payload_too_large(test_client):
    large_payload = b"x" * 600000
    response = test_client.post(
        "/imprimir",
        content=large_payload,
        headers={
            "Content-Type": "application/octet-stream",
            "X-Print-Job-Id": "job-001",
        },
    )
    assert response.status_code == 413
    data = response.json()
    assert data["code"] == "PAYLOAD_TOO_LARGE"


def test_get_nonexistent_job(test_client):
    response = test_client.get("/jobs/nonexistent-job")
    assert response.status_code == 404
    data = response.json()
    assert data["ok"] is False


def test_method_not_allowed(test_client):
    response = test_client.put(
        "/imprimir",
        content=b"test",
        headers={
            "Content-Type": "application/octet-stream",
            "X-Print-Job-Id": "job-001",
        },
    )
    assert response.status_code == 405


def test_get_imprimir_not_allowed(test_client):
    response = test_client.get("/imprimir")
    assert response.status_code == 405


def test_delete_health_not_allowed(test_client):
    response = test_client.delete("/health")
    assert response.status_code == 405
