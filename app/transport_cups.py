"""Stub para transporte CUPS - implementacao futura."""

from app.config import Settings
from app.errors import PrinterUnavailableError, TransportError


class CUPSTransport:
    """Transporte via CUPS. Implementar quando necessario."""

    def __init__(self, settings: Settings):
        self._settings = settings

    @property
    def is_available(self) -> bool:
        return False

    def send(self, data: bytes) -> None:
        raise TransportError("Transporte CUPS nao implementado")

    def close(self):
        pass
