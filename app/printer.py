"""Orquestracao de impressao."""

import logging
from app.config import Settings
from app.errors import (
    PrinterBusyError,
    PrinterUnavailableError,
    TransportError,
)
from app.jobs import JobResult, JobStatus, job_store
from app.transport_usb import USBPrinterTransport

logger = logging.getLogger(__name__)


class PrinterBridge:
    def __init__(self, settings: Settings):
        self._settings = settings
        self._transport = USBPrinterTransport(settings)

    @property
    def is_printer_available(self) -> bool:
        return self._transport.is_available

    @property
    def has_active_job(self) -> bool:
        return job_store.is_locked()

    def print_job(self, job_id: str, payload: bytes) -> JobResult:
        payload_hash = job_store.compute_hash(payload)

        pode, motivo = job_store.check_idempotency(job_id, payload_hash)
        if not pode:
            if motivo == "duplicate":
                existing = job_store.get(job_id)
                return existing
            from app.errors import JobIdMismatchError

            raise JobIdMismatchError(job_id)

        if not job_store.acquire_lock():
            raise PrinterBusyError()

        try:
            if not self._transport.is_available:
                raise PrinterUnavailableError()

            self._transport.send(payload)

            result = job_store.register(
                job_id=job_id,
                status=JobStatus.ACCEPTED,
                transport="usb_raw",
                payload_hash=payload_hash,
            )
            logger.info(
                "Job %s aceito - %d bytes enviados", job_id, len(payload)
            )
            return result

        except (PrinterUnavailableError, TransportError):
            raise
        except Exception as e:
            result = job_store.register(
                job_id=job_id,
                status=JobStatus.ERROR,
                transport="usb_raw",
                payload_hash=payload_hash,
                error_code="UNKNOWN",
                error_message=str(e),
            )
            raise
        finally:
            job_store.release_lock()

    def get_job(self, job_id: str) -> JobResult | None:
        return job_store.get(job_id)

    def close(self):
        self._transport.close()


printer_bridge: PrinterBridge | None = None


def get_bridge() -> PrinterBridge:
    global printer_bridge
    if printer_bridge is None:
        from app.config import load_settings

        settings = load_settings()
        printer_bridge = PrinterBridge(settings)
    return printer_bridge
