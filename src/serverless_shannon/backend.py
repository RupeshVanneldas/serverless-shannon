from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(slots=True)
class RemoteJobSpec:
    script_path: str
    script_contents: str
    env: dict[str, str]


@dataclass(slots=True)
class RemoteJobResult:
    backend: str
    worker_id: str
    worker_name: str | None
    exit_code: int
    output: str


class ServerlessBackend(Protocol):
    name: str

    def run_job(self, spec: RemoteJobSpec) -> RemoteJobResult:
        """Execute a shell job in a remote serverless worker."""

