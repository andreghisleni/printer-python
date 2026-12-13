"""Testes do setup interativo e do comportamento sem console (pythonw)."""

import sys
from dataclasses import replace
from unittest.mock import patch

from app.config import load_settings
from app.main import _has_console
from app.printer_setup import _stdin_is_tty, interactive_setup


class _FakeTTY:
    def isatty(self):
        return True

    def write(self, _data):
        return 0

    def flush(self):
        pass


class _FakeNotTTY:
    def isatty(self):
        return False


def test_stdin_is_tty_without_console():
    """pythonw no Windows deixa sys.stdin como None."""
    with patch.object(sys, "stdin", None):
        assert _stdin_is_tty() is False


def test_stdin_is_tty_with_console():
    with patch.object(sys, "stdin", _FakeTTY()):
        assert _stdin_is_tty() is True


def test_stdin_is_tty_with_redirected_input():
    with patch.object(sys, "stdin", _FakeNotTTY()):
        assert _stdin_is_tty() is False


def test_has_console_without_stdout():
    with patch.object(sys, "stdout", None):
        assert _has_console() is False


def test_has_console_with_tty():
    with patch.object(sys, "stdout", _FakeTTY()):
        assert _has_console() is True


def test_interactive_setup_does_not_prompt_without_console():
    settings = replace(load_settings(), usb_vendor_id=0x0416, usb_product_id=0x5011)

    with patch.object(sys, "stdin", None), patch(
        "app.printer_setup._try_connect", return_value=False
    ), patch("app.printer_setup._select_printer_interactive") as select:
        result = interactive_setup(settings)

    select.assert_not_called()
    assert result is settings


def test_interactive_setup_returns_settings_when_printer_ready():
    settings = replace(load_settings(), usb_vendor_id=0x0416, usb_product_id=0x5011)

    with patch("app.printer_setup._try_connect", return_value=True), patch(
        "app.printer_setup._select_printer_interactive"
    ) as select:
        result = interactive_setup(settings)

    select.assert_not_called()
    assert result is settings
