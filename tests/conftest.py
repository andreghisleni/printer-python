"""Configuracao de fixtures para testes."""

import sys
import os
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).parent.parent))

os.environ.setdefault("BRIDGE_HOST", "127.0.0.1")
os.environ.setdefault("BRIDGE_PORT", "5001")
os.environ.setdefault("MAX_PAYLOAD_BYTES", "524288")

from app.main import app
from app.jobs import job_store, JobStatus
from app.printer import PrinterBridge
from app.config import load_settings
from app.transport_usb import USBPrinterTransport


@pytest.fixture(autouse=True)
def reset_job_store():
    job_store._jobs.clear()
    job_store._lock = False
    yield
    job_store._jobs.clear()
    job_store._lock = False


@pytest.fixture
def test_client():
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client


def _make_bridge_with_mock_transport(transport_mock):
    settings = load_settings()
    bridge = PrinterBridge.__new__(PrinterBridge)
    bridge._settings = settings
    bridge._transport = transport_mock
    return bridge


@pytest.fixture
def mock_printer_ok():
    transport = MagicMock(spec=USBPrinterTransport)
    transport.is_available = True
    bridge = _make_bridge_with_mock_transport(transport)
    with patch("app.main.get_bridge", return_value=bridge):
        yield bridge


@pytest.fixture
def mock_printer_unavailable():
    from app.errors import PrinterUnavailableError

    transport = MagicMock(spec=USBPrinterTransport)
    transport.is_available = False
    bridge = _make_bridge_with_mock_transport(transport)
    with patch("app.main.get_bridge", return_value=bridge):
        yield bridge


@pytest.fixture
def mock_printer_error():
    from app.errors import TransportError

    transport = MagicMock(spec=USBPrinterTransport)
    transport.is_available = True
    transport.send.side_effect = TransportError("USB write failed")
    bridge = _make_bridge_with_mock_transport(transport)
    with patch("app.main.get_bridge", return_value=bridge):
        yield bridge


@pytest.fixture
def mock_printer_slow():
    import time

    transport = MagicMock(spec=USBPrinterTransport)
    transport.is_available = True

    def slow_send(data):
        time.sleep(0.2)

    transport.send.side_effect = slow_send
    bridge = _make_bridge_with_mock_transport(transport)
    with patch("app.main.get_bridge", return_value=bridge):
        yield bridge
