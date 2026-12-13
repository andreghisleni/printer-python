"""Testes para o endpoint /health."""

from unittest.mock import patch
from fastapi.testclient import TestClient


def test_health_returns_ok(test_client):
    response = test_client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["ok"] is True
    assert "version" in data
    assert "transport" in data
    assert "printer_detected" in data
    assert "active_job" in data


def test_health_shows_transport(test_client):
    response = test_client.get("/health")
    data = response.json()
    assert data["transport"] == "usb_raw"


def test_health_shows_printer_status(test_client, mock_printer_unavailable):
    response = test_client.get("/health")
    data = response.json()
    assert data["printer_detected"] is False


def test_health_shows_active_job_false(test_client):
    response = test_client.get("/health")
    data = response.json()
    assert data["active_job"] is False


def test_health_no_secrets_exposed(test_client):
    response = test_client.get("/health")
    data = response.json()
    text = str(data)
    assert "token" not in text.lower()
    assert "secret" not in text.lower()
    assert "password" not in text.lower()


def test_health_shows_usb_backend(test_client):
    response = test_client.get("/health")
    data = response.json()
    assert data["usb_backend"] in {"libusb-package", "LIBUSB_DLL", "system", "missing"}
