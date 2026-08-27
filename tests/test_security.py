"""Testes de seguranca e protecoes."""

from fastapi.testclient import TestClient


def test_health_no_sensitive_data(test_client):
    response = test_client.get("/health")
    data = response.json()
    dump = str(data).lower()
    assert "token" not in dump
    assert "password" not in dump
    assert "secret" not in dump
    assert "vendor" not in dump
    assert "product" not in dump


def test_imprimir_requires_octet_stream(test_client):
    for ct in ["text/plain", "application/json", "multipart/form-data", ""]:
        response = test_client.post(
            "/imprimir",
            content=b"test",
            headers={
                "Content-Type": ct,
                "X-Print-Job-Id": "job-sec-001",
            },
        )
        assert response.status_code == 400


def test_imprimir_rejects_unknown_methods(test_client):
    for method in ["PUT", "PATCH"]:
        func = getattr(test_client, method.lower())
        response = func(
            "/imprimir",
            content=b"test",
            headers={
                "Content-Type": "application/octet-stream",
                "X-Print-Job-Id": "job-sec-002",
            },
        )
        assert response.status_code == 405

    response = test_client.delete("/imprimir")
    assert response.status_code == 405
