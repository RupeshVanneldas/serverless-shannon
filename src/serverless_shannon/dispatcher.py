from __future__ import annotations

from .backend import RemoteJobSpec, RemoteJobResult, ServerlessBackend
from .config import request_to_env
from .job_script import build_job_script
from .models import ScanRequest


def dispatch_scan(request: ScanRequest, backend: ServerlessBackend) -> RemoteJobResult:
    spec = RemoteJobSpec(
        script_path="/tmp/serverless-shannon-job.sh",
        script_contents=build_job_script(request),
        env=request_to_env(request),
    )
    return backend.run_job(spec)
