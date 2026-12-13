"""Setup interativo de impressora na inicializacao."""

import logging
import os
import re
import sys

from app.config import Settings, load_settings
from app.transport_usb import USBPrinterTransport
from app.usb_backend import backend_name
from app.usb_scanner import scan_usb_devices

logger = logging.getLogger(__name__)

_ENV_PATHS = [
    os.path.join(os.path.dirname(__file__), "..", ".env"),
    os.path.join(os.getcwd(), ".env"),
]


def _find_env_path() -> str | None:
    for p in _ENV_PATHS:
        resolved = os.path.realpath(p)
        if os.path.isfile(resolved):
            return resolved
    return None


def _update_env_file(env_path: str, vendor_id: int, product_id: int) -> None:
    with open(env_path, "r") as f:
        content = f.read()

    vid_hex = f"0x{vendor_id:04X}"
    pid_hex = f"0x{product_id:04X}"

    replacements = {
        "PRINTER_USB_VENDOR_ID": vid_hex,
        "PRINTER_USB_PRODUCT_ID": pid_hex,
    }

    for key, value in replacements.items():
        pattern = rf"^{key}=.*$"
        replacement = f"{key}={value}"
        if re.search(pattern, content, re.MULTILINE):
            content = re.sub(pattern, replacement, content, flags=re.MULTILINE)
        else:
            content += f"\n{replacement}\n"

    with open(env_path, "w") as f:
        f.write(content)


def _stdin_is_tty() -> bool:
    """True quando ha um terminal interativo.

    No Windows, ao rodar com pythonw (Tarefa Agendada) sys.stdin e None.
    """
    stdin = getattr(sys, "stdin", None)
    try:
        return bool(stdin is not None and stdin.isatty())
    except (AttributeError, ValueError):
        return False


def _try_connect(settings: Settings) -> bool:
    try:
        transport = USBPrinterTransport(settings)
        available = transport.is_available
        transport.close()
        return available
    except Exception:
        return False


def _select_printer_interactive() -> tuple[int, int] | None:
    print("\nEscaneando dispositivos USB...\n")
    try:
        devices = scan_usb_devices()
    except Exception as e:  # nunca derrubar o startup por causa do scan
        print(f"Nao foi possivel escanear dispositivos USB: {e}")
        devices = []

    if not devices:
        print("Nenhum dispositivo USB encontrado.")
        if backend_name() == "missing":
            print(
                "\nO backend libusb nao esta disponivel. No Windows instale "
                "'libusb-package' (ou defina LIBUSB_DLL) e ligue a impressora "
                "ao driver WinUSB com o Zadig."
            )
        return None

    print("Dispositivos USB encontrados:\n")
    for i, dev in enumerate(devices, 1):
        marker = " *" if dev["known_printer"] else ""
        print(
            f"  {i}. {dev['product_name']}"
            f"  (VID={dev['vendor_id']:#06x} PID={dev['product_id']:#06x}){marker}"
        )

    print("\n  * impressora térmica conhecida\n")

    while True:
        try:
            choice = input("Selecione o número da impressora (0 para cancelar): ").strip()
            idx = int(choice)
            if idx == 0:
                return None
            if 1 <= idx <= len(devices):
                selected = devices[idx - 1]
                return selected["vendor_id"], selected["product_id"]
            print(f"  Opção inválida. Escolha entre 1 e {len(devices)}.")
        except (ValueError, EOFError):
            print("  Entrada inválida.")
            return None


def interactive_setup(settings: Settings) -> Settings:
    if settings.usb_vendor_id and settings.usb_product_id:
        logger.info(
            "Impressora configurada: VID=%#06x PID=%#06x",
            settings.usb_vendor_id,
            settings.usb_product_id,
        )
        if _try_connect(settings):
            logger.info("Impressora detectada e pronta")
            return settings
        logger.warning("Impressora configurada nao detectada")

    if not _stdin_is_tty():
        logger.error(
            "Nenhuma impressora detectada e terminal interativo indisponivel. "
            "Configure PRINTER_USB_VENDOR_ID e PRINTER_USB_PRODUCT_ID no .env"
        )
        return settings

    print("\n=== Configuracao de Impressora ===")
    print("Nenhuma impressora conectada ou configurada.\n")

    result = _select_printer_interactive()
    if result is None:
        print("\nNenhuma impressora selecionada. O servico iniciara sem impressora.")
        return settings

    vendor_id, product_id = result

    env_path = _find_env_path()
    if env_path:
        _update_env_file(env_path, vendor_id, product_id)
        logger.info("Configuracao salva em %s", env_path)
    else:
        logger.warning("Arquivo .env nao encontrado. Configuracao nao salva.")

    new_settings = load_settings()
    if _try_connect(new_settings):
        logger.info("Impressora conectada com sucesso")
    else:
        logger.warning("Impressora selecionada mas nao detectada agora")

    return new_settings
