from __future__ import annotations

import shlex

from daytona import Daytona, DaytonaConfig
from daytona import CreateSandboxFromImageParams, CreateSandboxFromSnapshotParams

from .backend import RemoteJobResult, RemoteJobSpec
from .models import DaytonaSettings


class DaytonaBackend:
    name = "daytona"

    def __init__(self, settings: DaytonaSettings) -> None:
        self.settings = settings

    def run_job(self, spec: RemoteJobSpec) -> RemoteJobResult:
        config = DaytonaConfig(
            api_key=self.settings.api_key,
            api_url=self.settings.api_url,
            target=self.settings.target,
        )
        client = Daytona(config)
        sandbox = _create_sandbox(client, self.settings)
        try:
            remote_script = spec.script_path
            script = spec.script_contents
            env = spec.env
            create_command = (
                f"cat > {shlex.quote(remote_script)} <<'EOF'\n"
                f"{script}\nEOF\n"
                f"chmod +x {shlex.quote(remote_script)}"
            )
            response = sandbox.process.exec(create_command, env=env, timeout=120)
            if response.exit_code != 0:
                raise RuntimeError(f"Failed to stage job script:\n{response.result}")

            run = sandbox.process.exec(
                shlex.quote(remote_script),
                env=env,
                timeout=0,
            )
            return RemoteJobResult(
                backend=self.name,
                worker_id=sandbox.id,
                worker_name=getattr(sandbox, "name", None),
                exit_code=run.exit_code,
                output=run.result,
            )
        finally:
            cleanup = env.get("CLEANUP_SANDBOX", "true").lower() == "true"
            if cleanup:
                sandbox.delete()


def create_daytona_backend(settings: DaytonaSettings) -> DaytonaBackend:
    return DaytonaBackend(settings)


def _create_sandbox(client: Daytona, settings: DaytonaSettings):
    if settings.snapshot:
        params = CreateSandboxFromSnapshotParams(
            snapshot=settings.snapshot,
            language="python",
        )
        return client.create(params, timeout=300)

    if settings.image:
        params = CreateSandboxFromImageParams(
            image=settings.image,
            language="python",
        )
        return client.create(params, timeout=900)

    raise ValueError(
        "Configure either DAYTONA_SNAPSHOT or DAYTONA_IMAGE before dispatching a scan."
    )
