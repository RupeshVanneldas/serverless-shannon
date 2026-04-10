from __future__ import annotations

from dataclasses import dataclass

from daytona import CreateSnapshotParams, Daytona, DaytonaConfig

from .models import DaytonaSettings


@dataclass(slots=True)
class SnapshotResult:
    name: str
    image_name: str
    state: str


def create_snapshot(daytona_settings: DaytonaSettings) -> SnapshotResult:
    if not daytona_settings.image:
        raise ValueError("DAYTONA_IMAGE is required to create a snapshot from a registry image.")

    snapshot_name = daytona_settings.snapshot_name or "shannon-runner"
    config = DaytonaConfig(
        api_key=daytona_settings.api_key,
        api_url=daytona_settings.api_url,
        target=daytona_settings.target,
    )
    client = Daytona(config)
    snapshot = client.snapshot.create(
        CreateSnapshotParams(
            name=snapshot_name,
            image=daytona_settings.image,
        ),
        on_logs=lambda chunk: print(chunk, end=""),
        timeout=0,
    )
    return SnapshotResult(
        name=snapshot.name,
        image_name=snapshot.image_name,
        state=snapshot.state,
    )
