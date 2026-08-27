"""Excecoes e handlers de erro da ponte."""

from enum import Enum


class ErrorCode(str, Enum):
    PRINTER_UNAVAILABLE = "PRINTER_UNAVAILABLE"
    PRINTER_BUSY = "PRINTER_BUSY"
    PAYLOAD_EMPTY = "PAYLOAD_EMPTY"
    PAYLOAD_TOO_LARGE = "PAYLOAD_TOO_LARGE"
    INVALID_CONTENT_TYPE = "INVALID_CONTENT_TYPE"
    MISSING_JOB_ID = "MISSING_JOB_ID"
    DUPLICATE_JOB = "DUPLICATE_JOB"
    JOB_ID_MISMATCH = "JOB_ID_MISMATCH"
    TRANSPORT_ERROR = "TRANSPORT_ERROR"
    UNAUTHORIZED = "UNAUTHORIZED"
    UNKNOWN = "UNKNOWN"


class PrinterError(Exception):
    def __init__(self, code: ErrorCode, message: str, status_code: int = 500):
        self.code = code
        self.message = message
        self.status_code = status_code
        super().__init__(message)


class PrinterUnavailableError(PrinterError):
    def __init__(self, message: str = "Impressora USB nao disponivel"):
        super().__init__(ErrorCode.PRINTER_UNAVAILABLE, message, 503)


class PrinterBusyError(PrinterError):
    def __init__(self, message: str = "Impressora ocupada - trabalho em andamento"):
        super().__init__(ErrorCode.PRINTER_BUSY, message, 409)


class PayloadEmptyError(PrinterError):
    def __init__(self):
        super().__init__(ErrorCode.PAYLOAD_EMPTY, "Corpo da requisicao vazio", 400)


class PayloadTooLargeError(PrinterError):
    def __init__(self, limit: int):
        super().__init__(
            ErrorCode.PAYLOAD_TOO_LARGE,
            f"Payload excede o limite de {limit} bytes",
            413,
        )


class InvalidContentTypeError(PrinterError):
    def __init__(self, content_type: str):
        super().__init__(
            ErrorCode.INVALID_CONTENT_TYPE,
            f"Content-Type invalido: {content_type}. Use application/octet-stream",
            400,
        )


class MissingJobIdError(PrinterError):
    def __init__(self):
        super().__init__(
            ErrorCode.MISSING_JOB_ID,
            "Header X-Print-Job-Id obrigatorio",
            400,
        )


class DuplicateJobError(PrinterError):
    def __init__(self, job_id: str):
        super().__init__(
            ErrorCode.DUPLICATE_JOB,
            f"Trabalho {job_id} ja processado com sucesso",
            409,
        )


class JobIdMismatchError(PrinterError):
    def __init__(self, job_id: str):
        super().__init__(
            ErrorCode.JOB_ID_MISMATCH,
            f"Trabalho {job_id} ja existe com payload diferente",
            409,
        )


class TransportError(PrinterError):
    def __init__(self, message: str = "Erro na camada de transporte USB"):
        super().__init__(ErrorCode.TRANSPORT_ERROR, message, 500)


class UnauthorizedError(PrinterError):
    def __init__(self, message: str = "Credencial ou origem nao autorizada"):
        super().__init__(ErrorCode.UNAUTHORIZED, message, 403)
