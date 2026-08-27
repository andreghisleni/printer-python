"""Testes de idempotencia de jobs."""

from fastapi.testclient import TestClient


def test_duplicate_job_same_payload_returns_cached(test_client, mock_printer_ok):
    headers = {
        "Content-Type": "application/octet-stream",
        "X-Print-Job-Id": "job-idem-001",
    }
    payload = b"ticket data 123"

    resp1 = test_client.post("/imprimir", content=payload, headers=headers)
    assert resp1.status_code == 200

    resp2 = test_client.post("/imprimir", content=payload, headers=headers)
    assert resp2.status_code == 200

    data1 = resp1.json()
    data2 = resp2.json()
    assert data1["jobId"] == data2["jobId"]
    assert data1["status"] == "accepted"


def test_duplicate_job_different_payload_rejected(test_client, mock_printer_ok):
    headers = {
        "Content-Type": "application/octet-stream",
        "X-Print-Job-Id": "job-idem-002",
    }

    resp1 = test_client.post(
        "/imprimir", content=b"payload version A", headers=headers
    )
    assert resp1.status_code == 200

    resp2 = test_client.post(
        "/imprimir", content=b"payload version B", headers=headers
    )
    assert resp2.status_code == 409
    data = resp2.json()
    assert data["code"] == "JOB_ID_MISMATCH"


def test_different_job_ids_same_payload_accepted(test_client, mock_printer_ok):
    payload = b"same ticket content"

    resp1 = test_client.post(
        "/imprimir",
        content=payload,
        headers={
            "Content-Type": "application/octet-stream",
            "X-Print-Job-Id": "job-001",
        },
    )
    assert resp1.status_code == 200

    resp2 = test_client.post(
        "/imprimir",
        content=payload,
        headers={
            "Content-Type": "application/octet-stream",
            "X-Print-Job-Id": "job-002",
        },
    )
    assert resp2.status_code == 200


def test_job_result_available_via_get(test_client, mock_printer_ok):
    job_id = "job-idem-003"
    headers = {
        "Content-Type": "application/octet-stream",
        "X-Print-Job-Id": job_id,
    }

    test_client.post("/imprimir", content=b"test", headers=headers)

    resp = test_client.get(f"/jobs/{job_id}")
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is True
    assert data["jobId"] == job_id
    assert data["status"] == "accepted"
