"""Testes com printer mock para validar fluxo de impressao."""

from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

from app.jobs import job_store


def test_successful_print(test_client, mock_printer_ok):
    response = test_client.post(
        "/imprimir",
        content=b"ESC/POS ticket content",
        headers={
            "Content-Type": "application/octet-stream",
            "X-Print-Job-Id": "job-mock-001",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["ok"] is True
    assert data["jobId"] == "job-mock-001"
    assert data["status"] == "accepted"
    assert data["transport"] == "usb_raw"


def test_printer_unavailable_returns_503(test_client, mock_printer_unavailable):
    response = test_client.post(
        "/imprimir",
        content=b"test",
        headers={
            "Content-Type": "application/octet-stream",
            "X-Print-Job-Id": "job-mock-002",
        },
    )
    assert response.status_code == 503
    data = response.json()
    assert data["code"] == "PRINTER_UNAVAILABLE"


def test_printer_busy_returns_409(test_client, mock_printer_ok):
    from app.jobs import job_store

    job_store._lock = True
    try:
        response = test_client.post(
            "/imprimir",
            content=b"test",
            headers={
                "Content-Type": "application/octet-stream",
                "X-Print-Job-Id": "job-mock-003",
            },
        )
        assert response.status_code == 409
        data = response.json()
        assert data["code"] == "PRINTER_BUSY"
    finally:
        job_store._lock = False


def test_printer_busy_rejects_second_job(test_client, mock_printer_ok):
    job_store._lock = True
    try:
        response = test_client.post(
            "/imprimir",
            content=b"test",
            headers={
                "Content-Type": "application/octet-stream",
                "X-Print-Job-Id": "job-conc-1",
            },
        )
        assert response.status_code == 409
        data = response.json()
        assert data["code"] == "PRINTER_BUSY"
    finally:
        job_store._lock = False

    response = test_client.post(
        "/imprimir",
        content=b"test",
        headers={
            "Content-Type": "application/octet-stream",
            "X-Print-Job-Id": "job-conc-2",
        },
    )
    assert response.status_code == 200


def test_transport_error_returns_500(test_client, mock_printer_error):
    response = test_client.post(
        "/imprimir",
        content=b"test",
        headers={
            "Content-Type": "application/octet-stream",
            "X-Print-Job-Id": "job-mock-004",
        },
    )
    assert response.status_code == 500
    data = response.json()
    assert data["code"] == "TRANSPORT_ERROR"
