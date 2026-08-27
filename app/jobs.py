"""Controle de jobs e idempotencia."""

import hashlib
import time
from dataclasses import dataclass, field
from enum import Enum


class JobStatus(str, Enum):
    ACCEPTED = "accepted"
    ERROR = "error"


@dataclass
class JobResult:
    job_id: str
    status: JobStatus
    transport: str
    timestamp: float
    payload_hash: str
    error_code: str | None = None
    error_message: str | None = None


class JobStore:
    """Armazena resultados de jobs em memoria para idempotencia."""

    def __init__(self):
        self._jobs: dict[str, JobResult] = {}
        self._lock: bool = False

    def is_locked(self) -> bool:
        return self._lock

    def acquire_lock(self) -> bool:
        if self._lock:
            return False
        self._lock = True
        return True

    def release_lock(self):
        self._lock = False

    def get(self, job_id: str) -> JobResult | None:
        return self._jobs.get(job_id)

    def register(
        self,
        job_id: str,
        status: JobStatus,
        transport: str,
        payload_hash: str,
        error_code: str | None = None,
        error_message: str | None = None,
    ) -> JobResult:
        result = JobResult(
            job_id=job_id,
            status=status,
            transport=transport,
            timestamp=time.time(),
            payload_hash=payload_hash,
            error_code=error_code,
            error_message=error_message,
        )
        self._jobs[job_id] = result
        return result

    def check_idempotency(self, job_id: str, payload_hash: str) -> tuple[bool, str | None]:
        """
        Retorna (pode_prosseguir, motivo).

        Se o job_id ja existe com mesmo hash -> duplicata, pode retornar resultado anterior.
        Se o job_id ja existe com hash diferente -> conflito.
        """
        existing = self._jobs.get(job_id)
        if existing is None:
            return True, None

        if existing.payload_hash == payload_hash:
            return False, "duplicate"

        return False, "mismatch"

    @staticmethod
    def compute_hash(data: bytes) -> str:
        return hashlib.sha256(data).hexdigest()


job_store = JobStore()
