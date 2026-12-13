"""Configuracao da ponte via variaveis de ambiente."""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    host: str = "127.0.0.1"
    port: int = 5000
    printer_transport: str = "usb_raw"
    usb_vendor_id: int | None = None
    usb_product_id: int | None = None
    usb_device_path: str = ""
    max_payload_bytes: int = 524288
    allowed_origins: str = ""
    local_print_token: str = ""
    log_level: str = "INFO"
    log_file: str = ""


def _parse_int(value: str | None, default: int | None = None) -> int | None:
    if not value:
        return default
    try:
        return int(value, 0)
    except (ValueError, TypeError):
        return default


def load_settings() -> Settings:
    from dotenv import load_dotenv

    load_dotenv(override=True)
    return Settings(
        host=os.getenv("BRIDGE_HOST", "127.0.0.1"),
        port=int(os.getenv("BRIDGE_PORT", "5000")),
        printer_transport=os.getenv("PRINTER_TRANSPORT", "usb_raw"),
        usb_vendor_id=_parse_int(os.getenv("PRINTER_USB_VENDOR_ID")),
        usb_product_id=_parse_int(os.getenv("PRINTER_USB_PRODUCT_ID")),
        usb_device_path=os.getenv("PRINTER_USB_DEVICE_PATH", ""),
        max_payload_bytes=int(os.getenv("MAX_PAYLOAD_BYTES", "524288")),
        allowed_origins=os.getenv("ALLOWED_ORIGINS", ""),
        local_print_token=os.getenv("LOCAL_PRINT_TOKEN", ""),
        log_level=os.getenv("LOG_LEVEL", "INFO"),
        log_file=os.getenv("LOG_FILE", ""),
    )
