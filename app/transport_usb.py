"""Transporte USB direto via pyusb."""

import logging
import time
import usb.core
import usb.util

from app.config import Settings
from app.errors import PrinterUnavailableError, TransportError
from app.usb_backend import find_devices

logger = logging.getLogger(__name__)

MAX_RETRIES = 3
RETRY_DELAY = 2.0


class USBPrinterTransport:
    def __init__(self, settings: Settings):
        self._settings = settings
        self._device = None

    def _find_device(self):
        if self._settings.usb_vendor_id and self._settings.usb_product_id:
            dev = find_devices(
                idVendor=self._settings.usb_vendor_id,
                idProduct=self._settings.usb_product_id,
            )
        else:
            dev = find_devices(enumerator="usb")

        if dev is None:
            return None

        try:
            if dev.is_kernel_driver_active(0):
                dev.detach_kernel_driver(0)
        except (usb.core.USBError, NotImplementedError):
            pass

        try:
            dev.set_configuration()
        except usb.core.USBError as e:
            logger.warning("Nao foi possivel configurar USB: %s", e)

        return dev

    def _get_device(self):
        if self._device is not None:
            try:
                _ = self._device_product_id
                return self._device
            except Exception:
                self._device = None

        self._device = self._find_device()
        if self._device is None:
            raise PrinterUnavailableError("Impressora USB nao detectada")

        self._device_product_id = self._device.idProduct
        return self._device

    @property
    def is_available(self) -> bool:
        try:
            self._release_device()
            dev = self._find_device()
            if dev is None:
                return False
            self._device = dev
            self._device_product_id = dev.idProduct
            return True
        except Exception:
            return False

    def send(self, data: bytes) -> None:
        if not data:
            return

        last_error = None
        for attempt in range(MAX_RETRIES):
            try:
                self._release_device()
                dev = self._get_device()
            except PrinterUnavailableError:
                raise
            except Exception as e:
                raise TransportError(f"Falha ao acessar dispositivo USB: {e}")

            try:
                endpoint = self._get_write_endpoint(dev)
                endpoint.write(b"\x1b\x40")
                time.sleep(0.1)
                endpoint.write(data)
                logger.info("Enviados %d bytes para USB", len(data))
                return
            except usb.core.USBError as e:
                last_error = e
                self._device = None
                if "busy" in str(e).lower() and attempt < MAX_RETRIES - 1:
                    logger.warning(
                        "USB busy (tentativa %d/%d), aguardando %.1fs...",
                        attempt + 1,
                        MAX_RETRIES,
                        RETRY_DELAY,
                    )
                    time.sleep(RETRY_DELAY)
                    continue
                raise TransportError(f"Erro USB ao enviar dados: {e}")
            except Exception as e:
                self._device = None
                raise TransportError(f"Erro inesperado ao enviar dados: {e}")

        raise TransportError(f"Erro USB ao enviar dados: {last_error}")

    def _get_write_endpoint(self, dev):
        cfg = dev.get_active_configuration()
        for interface in cfg:
            for ep in interface:
                if usb.util.endpoint_direction(ep.bEndpointAddress) == usb.util.ENDPOINT_OUT:
                    return ep

        interface = cfg[(0, 0)]
        return usb.util.find_descriptor(
            interface,
            custom_match=lambda e: usb.util.endpoint_direction(e.bEndpointAddress)
            == usb.util.ENDPOINT_OUT,
        )

    def close(self):
        self._release_device()

    def _release_device(self):
        if self._device is not None:
            try:
                usb.util.dispose_resources(self._device)
            except Exception:
                pass
            self._device = None
