"""Aplicacao FastAPI - Printer Bridge."""

import logging
import os
import sys
import time
import uuid

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import __version__
from app.config import load_settings
from app.errors import ErrorCode, PrinterError
from app.printer import get_bridge
from app.usb_backend import backend_name

settings = load_settings()

if settings.log_file:
    log_dir = os.path.dirname(os.path.abspath(settings.log_file))
    os.makedirs(log_dir, exist_ok=True)

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
    filename=settings.log_file or None,
)
logger = logging.getLogger("printer-bridge")

app = FastAPI(title="Printer Bridge", version=__version__)

origins = [o.strip() for o in settings.allowed_origins.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(PrinterError)
async def printer_error_handler(request: Request, exc: PrinterError):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "ok": False,
            "status": "error",
            "code": exc.code.value,
            "message": exc.message,
        },
    )


@app.exception_handler(Exception)
async def generic_error_handler(request: Request, exc: Exception):
    logger.exception("Erro inesperado")
    return JSONResponse(
        status_code=500,
        content={
            "ok": False,
            "status": "error",
            "code": ErrorCode.UNKNOWN.value,
            "message": "Erro interno da ponte",
        },
    )


@app.get("/health")
async def health():
    bridge = get_bridge()
    return {
        "ok": True,
        "version": __version__,
        "transport": settings.printer_transport,
        "usb_backend": backend_name(),
        "printer_detected": bridge.is_printer_available,
        "active_job": bridge.has_active_job,
    }


@app.post("/imprimir")
@app.post("/print")
async def imprimir(request: Request):
    content_type = request.headers.get("content-type", "")
    if content_type != "application/octet-stream":
        from app.errors import InvalidContentTypeError

        raise InvalidContentTypeError(content_type)

    job_id = request.headers.get("x-print-job-id", "") or str(uuid.uuid4())

    body = await request.body()
    if not body:
        from app.errors import PayloadEmptyError

        raise PayloadEmptyError()

    if len(body) > settings.max_payload_bytes:
        from app.errors import PayloadTooLargeError

        raise PayloadTooLargeError(settings.max_payload_bytes)

    bridge = get_bridge()
    result = bridge.print_job(job_id, body)

    logger.info(
        "Job %s | %d bytes | %s",
        job_id,
        len(body),
        result.status.value,
    )

    return JSONResponse(
        status_code=200,
        content={
            "ok": True,
            "jobId": result.job_id,
            "status": result.status.value,
            "transport": result.transport,
        },
    )


@app.get("/jobs/{job_id}")
async def get_job(job_id: str):
    bridge = get_bridge()
    result = bridge.get_job(job_id)
    if result is None:
        return JSONResponse(
            status_code=404,
            content={
                "ok": False,
                "status": "not_found",
                "jobId": job_id,
            },
        )
    return {
        "ok": True,
        "jobId": result.job_id,
        "status": result.status.value,
        "transport": result.transport,
        "timestamp": result.timestamp,
        "error_code": result.error_code,
        "error_message": result.error_message,
    }


@app.on_event("shutdown")
async def shutdown():
    bridge = get_bridge()
    bridge.close()
    logger.info("Printer Bridge encerrado")


def _has_console() -> bool:
    """False quando rodando sem console (pythonw / Tarefa Agendada no Windows)."""
    try:
        return sys.stdout is not None and sys.stdout.isatty()
    except (AttributeError, ValueError):
        return False


def run():
    import uvicorn

    from app.printer_setup import interactive_setup

    global settings
    try:
        settings = interactive_setup(settings)
    except Exception as e:  # nunca impedir o servidor de subir
        logger.exception("Falha no setup interativo: %s", e)

    logger.info(
        "Iniciando Printer Bridge v%s em %s:%d",
        __version__,
        settings.host,
        settings.port,
    )

    # Sem console, o log do uvicorn precisa ir para o mesmo arquivo/handler.
    uvicorn_kwargs = {}
    if settings.log_file and not _has_console():
        uvicorn_kwargs["log_config"] = None

    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        log_level=settings.log_level.lower(),
        **uvicorn_kwargs,
    )
