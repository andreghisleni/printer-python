"""Testes para a selecao do backend libusb (app/usb_backend.py)."""

import sys
import types
from unittest.mock import MagicMock

import pytest
import usb.core
from usb.backend import libusb1

from app import usb_backend
from app.usb_backend import backend_name, find_devices
from app.usb_scanner import scan_usb_devices


@pytest.fixture(autouse=True)
def reset_backend_cache():
    """Cada teste comeca com o cache do backend vazio."""
    usb_backend._BACKEND = None
    usb_backend._LOADED = False
    usb_backend._NAME = "missing"
    yield
    usb_backend._BACKEND = None
    usb_backend._LOADED = False
    usb_backend._NAME = "missing"


@pytest.fixture
def no_libusb_package(monkeypatch):
    """Simula ambiente sem libusb-package (caso do Linux sem o pacote)."""
    monkeypatch.delitem(sys.modules, "libusb_package", raising=False)


def test_uses_libusb_package_when_available(monkeypatch):
    sentinel = object()
    fake = types.SimpleNamespace(get_libusb1_backend=lambda: sentinel)
    monkeypatch.setitem(sys.modules, "libusb_package", fake)
    monkeypatch.setattr(libusb1, "get_backend", lambda *a, **k: pytest.fail("nao deveria usar o sistema"))

    assert backend_name() == "libusb-package"
    assert usb_backend._load() is sentinel


def test_falls_back_to_system_backend(monkeypatch, no_libusb_package):
    sentinel = object()
    monkeypatch.setattr(libusb1, "get_backend", lambda *a, **k: sentinel)

    assert backend_name() == "system"
    assert usb_backend._load() is sentinel


def test_missing_backend_is_reported(monkeypatch, no_libusb_package):
    monkeypatch.setattr(libusb1, "get_backend", lambda *a, **k: None)

    assert backend_name() == "missing"


def test_libusb_dll_env_is_honored(monkeypatch):
    sentinel = object()
    calls = []

    def fake_get_backend(find_library=None):
        calls.append(find_library)
        return sentinel

    monkeypatch.setenv("LIBUSB_DLL", r"C:\libusb\libusb-1.0.dll")
    monkeypatch.setattr(libusb1, "get_backend", fake_get_backend)

    assert backend_name() == "LIBUSB_DLL"
    assert calls[0]("libusb-1.0.dll") == r"C:\libusb\libusb-1.0.dll"


def test_invalid_libusb_dll_is_reported(monkeypatch):
    monkeypatch.setenv("LIBUSB_DLL", r"C:\nao\existe.dll")
    monkeypatch.setattr(libusb1, "get_backend", lambda *a, **k: None)

    assert backend_name() == "missing"


def test_backend_name_is_cached(monkeypatch, no_libusb_package):
    calls = []

    def fake_get_backend(*a, **k):
        calls.append(1)
        return object()

    monkeypatch.setattr(libusb1, "get_backend", fake_get_backend)

    backend_name()
    backend_name()
    assert len(calls) == 1


def test_find_devices_returns_none_on_no_backend(monkeypatch):
    monkeypatch.setattr(usb_backend.usb.core, "find", MagicMock(side_effect=usb.core.NoBackendError()))

    assert find_devices() is None
    assert find_devices(find_all=True) == []


def test_find_devices_returns_empty_list_on_usb_error(monkeypatch):
    monkeypatch.setattr(usb_backend.usb.core, "find", MagicMock(side_effect=usb.core.USBError("boom")))

    assert find_devices() is None
    assert find_devices(find_all=True) == []


def test_find_devices_returns_device(monkeypatch):
    device = object()
    find = MagicMock(return_value=device)
    monkeypatch.setattr(usb_backend.usb.core, "find", find)

    assert find_devices(idVendor=0x0416) is device
    assert find.call_args.kwargs["idVendor"] == 0x0416


def test_find_devices_converts_generator_when_find_all(monkeypatch):
    monkeypatch.setattr(
        usb_backend.usb.core,
        "find",
        MagicMock(return_value=iter([object(), object()])),
    )

    devices = find_devices(find_all=True)
    assert isinstance(devices, list)
    assert len(devices) == 2


def test_scan_usb_devices_without_backend(monkeypatch):
    monkeypatch.setattr(usb_backend.usb.core, "find", MagicMock(side_effect=usb.core.NoBackendError()))

    assert scan_usb_devices() == []
