"""Escaneamento de dispositivos USB e impressoras conhecidas."""

import logging
import usb.core

from app.usb_backend import find_devices

logger = logging.getLogger(__name__)

KNOWN_PRINTERS: dict[tuple[int, int], str] = {
    (0x0416, 0x5011): "Tomate TP-2100",
    (0x0416, 0x5015): "Tomate TP-2100II",
    (0x0456, 0x0808): "Bematech MP-4200 TH",
    (0x0456, 0x0809): "Bematech MP-2500 TH",
    (0x1FC9, 0x2016): "Elgin N9",
    (0x1FC9, 0x2020): "Elgin N10",
    (0x0FE6, 0x811E): "Xprinter XP-N160II",
    (0x0FE6, 0x811D): "Xprinter XP-80C",
    (0x0FE6, 0x811F): "Xprinter XP-370BI",
    (0x0493, 0x0002): "Star Micronics TSP143",
    (0x0493, 0x0003): "Star Micronics TSP654",
}


def _vendor_name(vendor_id: int) -> str:
    names = {
        0x0416: "Tomate",
        0x0456: "Bematech",
        0x1FC9: "Elgin",
        0x0FE6: "Xprinter",
        0x0493: "Star Micronics",
        0x067B: "Prolific",
        0x1A86: "QinHeng",
        0x0403: "FTDI",
    }
    return names.get(vendor_id, "Desconhecido")


def scan_usb_devices() -> list[dict]:
    devices = find_devices(find_all=True)
    result = []
    seen = set()

    for dev in devices:
        key = (dev.idVendor, dev.idProduct)
        if key in seen:
            continue
        seen.add(key)

        known = KNOWN_PRINTERS.get(key)
        vendor = _vendor_name(dev.idVendor)

        if known:
            name = known
        else:
            try:
                product = getattr(dev, "product", None)
            except (ValueError, usb.core.USBError, UnicodeDecodeError):
                product = None
            name = f"{vendor} ({product or 'USB Device'})"

        result.append({
            "vendor_id": dev.idVendor,
            "product_id": dev.idProduct,
            "vendor_name": vendor,
            "product_name": name,
            "known_printer": known is not None,
        })

    result.sort(key=lambda d: (not d["known_printer"], d["vendor_name"]))
    return result
