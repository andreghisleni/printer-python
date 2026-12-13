"""Selecao do backend libusb usado pelo pyusb.

No Linux/macOS o pyusb encontra a libusb do sistema sozinho. No Windows a DLL
nao fica no PATH, entao usamos o pacote ``libusb-package`` (que embute a DLL)
ou um caminho explicito na variavel ``LIBUSB_DLL``.

Lembrando que no Windows o dispositivo precisa estar ligado ao driver WinUSB
(instalado pelo Zadig) para o libusb conseguir abrir a impressora.
"""

import logging
import os

import usb.core

logger = logging.getLogger(__name__)

_WINDOWS_HELP = (
    "Backend libusb nao encontrado. No Windows: "
    "1) instale a libusb com 'pip install libusb-package' ou defina "
    "LIBUSB_DLL=C:\\caminho\\libusb-1.0.dll; "
    "2) ligue a impressora ao driver WinUSB com o Zadig "
    "(Options > List All Devices > selecione a impressora > WinUSB > Replace Driver)."
)

_BACKEND = None
_LOADED = False
_NAME = "missing"


def _load():
    global _BACKEND, _LOADED, _NAME

    if _LOADED:
        return _BACKEND
    _LOADED = True

    from usb.backend import libusb1

    dll_path = os.getenv("LIBUSB_DLL", "").strip()
    if dll_path:
        _BACKEND = libusb1.get_backend(
            find_library=lambda _candidate: dll_path,
        )
        _NAME = "LIBUSB_DLL" if _BACKEND is not None else "missing"
        if _BACKEND is None:
            logger.error("LIBUSB_DLL invalido: %s", dll_path)
        return _BACKEND

    try:
        import libusb_package
    except ImportError:
        libusb_package = None

    if libusb_package is not None:
        try:
            _BACKEND = libusb_package.get_libusb1_backend()
        except Exception as e:  # pragma: no cover - depende do ambiente
            logger.warning("Falha ao carregar libusb-package: %s", e)
        if _BACKEND is not None:
            _NAME = "libusb-package"
            return _BACKEND

    _BACKEND = libusb1.get_backend()
    _NAME = "system" if _BACKEND is not None else "missing"
    return _BACKEND


def backend_name() -> str:
    """Nome curto do backend em uso (para logs e /health)."""
    _load()
    return _NAME


def find_devices(find_all: bool = False, **kwargs):
    """``usb.core.find`` com o backend certo e sem derrubar o processo.

    Retorna ``[]`` (find_all) ou ``None`` quando nao ha backend/dispositivo,
    em vez de propagar ``NoBackendError``.
    """
    backend = _load()
    try:
        found = usb.core.find(find_all=find_all, backend=backend, **kwargs)
        return list(found) if find_all else found
    except usb.core.NoBackendError:
        logger.error(
            _WINDOWS_HELP
            if os.name == "nt"
            else "Backend libusb nao encontrado (instale a libusb-1.0)."
        )
        return [] if find_all else None
    except usb.core.USBError as e:
        logger.warning("Erro ao enumerar dispositivos USB: %s", e)
        return [] if find_all else None
