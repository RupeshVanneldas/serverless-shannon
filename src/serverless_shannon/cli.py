from __future__ import annotations

import argparse
import json
import sys

from .config import load_daytona_settings, load_scan_request, load_serverless_settings
from .job_script import build_job_script


def main() -> None:
    parser = argparse.ArgumentParser(prog="serverless-shannon")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser(
        "dispatch",
        help="Create a Daytona sandbox and run the configured Shannon scan job.",
    )
    subparsers.add_parser(
        "create-snapshot",
        help="Create a Daytona snapshot from DAYTONA_IMAGE and print the result.",
    )
    subparsers.add_parser(
        "print-job-script",
        help="Render the sandbox shell script for inspection without executing it.",
    )
    subparsers.add_parser(
        "print-env",
        help="Print the non-secret runtime settings that will be used.",
    )

    args = parser.parse_args()

    if args.command == "dispatch":
        from .daytona_runner import create_daytona_backend
        from .dispatcher import dispatch_scan

        serverless_settings = load_serverless_settings()
        request = load_scan_request()
        if serverless_settings.backend != "daytona":
            raise ValueError(
                f"SERVERLESS_BACKEND={serverless_settings.backend} is not implemented yet. "
                "The repo is now adapter-based, but Daytona is the only live backend today."
            )
        backend = create_daytona_backend(load_daytona_settings())
        result = dispatch_scan(request, backend)
        print(
            json.dumps(
                {
                    "backend": result.backend,
                    "worker_id": result.worker_id,
                    "worker_name": result.worker_name,
                    "exit_code": result.exit_code,
                    "output": result.output,
                },
                indent=2,
            )
        )
        sys.exit(result.exit_code)

    if args.command == "create-snapshot":
        from .snapshot import create_snapshot

        serverless_settings = load_serverless_settings()
        if serverless_settings.backend != "daytona":
            raise ValueError("Snapshot creation is currently only implemented for Daytona.")
        daytona_settings = load_daytona_settings()
        result = create_snapshot(daytona_settings)
        print(
            json.dumps(
                {
                    "name": result.name,
                    "image_name": result.image_name,
                    "state": result.state,
                },
                indent=2,
            )
        )
        return

    if args.command == "print-job-script":
        request = load_scan_request()
        print(build_job_script(request))
        return

    if args.command == "print-env":
        serverless_settings = load_serverless_settings()
        daytona_settings = load_daytona_settings()
        request = load_scan_request()
        payload = {
            "serverless_backend": serverless_settings.backend,
            "daytona_api_url": daytona_settings.api_url,
            "daytona_target": daytona_settings.target,
            "daytona_snapshot": daytona_settings.snapshot,
            "daytona_snapshot_name": daytona_settings.snapshot_name,
            "daytona_image": daytona_settings.image,
            "repo_url": request.repo_url,
            "repo_ref": request.repo_ref,
            "target_url": request.target_url,
            "output_branch": request.output_branch,
            "output_dir": request.output_dir,
            "source_subdir": request.source_subdir,
            "provider": request.provider,
            "router_default": request.router_default,
            "shannon_runtime": request.shannon_runtime,
            "shannon_workspace_name": request.shannon_workspace_name,
            "shannon_lite_extra_args": request.shannon_lite_extra_args,
            "temporal_address": request.temporal_address,
            "shannon_task_queue_prefix": request.shannon_task_queue_prefix,
            "shannon_pipeline_testing": request.shannon_pipeline_testing,
            "cleanup_sandbox": request.cleanup_sandbox,
        }
        print(json.dumps(payload, indent=2))
        return

    raise AssertionError(f"Unhandled command: {args.command}")


if __name__ == "__main__":
    main()
