from __future__ import annotations

import os
from .models import DaytonaSettings, Provider, ScanRequest, ServerlessSettings


def _require(name: str, value: str | None) -> str:
    if value:
        return value
    raise ValueError(f"Missing required value for {name}")


def _provider(value: str | None) -> Provider:
    provider = (value or "anthropic").strip().lower()
    if provider not in {"anthropic", "claude_code", "openrouter"}:
        raise ValueError(
            "MODEL_PROVIDER must be one of: anthropic, claude_code, openrouter"
        )
    return provider  # type: ignore[return-value]


def _runtime(value: str | None) -> str:
    runtime = (value or "lite").strip().lower()
    if runtime not in {"lite", "worker"}:
        raise ValueError("SHANNON_RUNTIME must be one of: lite, worker")
    return runtime


def load_daytona_settings(env: dict[str, str] | None = None) -> DaytonaSettings:
    data = env or os.environ
    return DaytonaSettings(
        api_key=data.get("DAYTONA_API_KEY"),
        api_url=data.get("DAYTONA_API_URL", "https://app.daytona.io/api"),
        target=data.get("DAYTONA_TARGET"),
        snapshot=data.get("DAYTONA_SNAPSHOT"),
        snapshot_name=data.get("DAYTONA_SNAPSHOT_NAME", "shannon-runner"),
        image=data.get("DAYTONA_IMAGE"),
        sandbox_name=data.get("DAYTONA_SANDBOX_NAME"),
    )


def load_serverless_settings(env: dict[str, str] | None = None) -> ServerlessSettings:
    data = env or os.environ
    backend = (data.get("SERVERLESS_BACKEND") or "daytona").strip().lower()
    if backend not in {"daytona", "modal", "custom"}:
        raise ValueError(
            "SERVERLESS_BACKEND must be one of: daytona, modal, custom"
        )
    return ServerlessSettings(backend=backend)  # type: ignore[arg-type]


def load_scan_request(env: dict[str, str] | None = None) -> ScanRequest:
    data = env or os.environ
    request = ScanRequest(
        repo_url=_require("TARGET_REPO_URL", data.get("TARGET_REPO_URL")),
        repo_ref=data.get("TARGET_REPO_REF", "dev"),
        target_url=_require("TARGET_APP_URL", data.get("TARGET_APP_URL")),
        github_pat=_require("GITHUB_PAT", data.get("GITHUB_PAT")),
        github_author_name=data.get("GIT_AUTHOR_NAME", "serverless-shannon[bot]"),
        github_author_email=data.get(
            "GIT_AUTHOR_EMAIL", "serverless-shannon[bot]@users.noreply.github.com"
        ),
        output_branch=data.get("REPORT_OUTPUT_BRANCH", "shannon-reports"),
        output_dir=data.get("REPORT_OUTPUT_DIR", "security-reports/shannon"),
        source_subdir=data.get("SOURCE_SUBDIR", "."),
        shannon_config_relpath=data.get("SHANNON_CONFIG_RELPATH"),
        provider=_provider(data.get("MODEL_PROVIDER")),
        anthropic_api_key=data.get("ANTHROPIC_API_KEY"),
        claude_code_oauth_token=data.get("CLAUDE_CODE_OAUTH_TOKEN"),
        openai_api_key=data.get("OPENAI_API_KEY"),
        openrouter_api_key=data.get("OPENROUTER_API_KEY"),
        openrouter_model=data.get("OPENROUTER_MODEL"),
        router_default=data.get("ROUTER_DEFAULT"),
        claude_code_max_output_tokens=data.get(
            "CLAUDE_CODE_MAX_OUTPUT_TOKENS", "64000"
        ),
        shannon_command_template=data.get(
            "SHANNON_COMMAND_TEMPLATE",
            (
                "/opt/serverless-shannon/bin/run-shannon-job.sh "
                '"{target_url}" "{repo_path}" "{config_path}" "{deliverables_dir}"'
            ),
        ),
        shannon_invoke_cmd=data.get("SHANNON_INVOKE_CMD"),
        shannon_runtime=_runtime(data.get("SHANNON_RUNTIME")),
        shannon_workspace_name=data.get("SHANNON_WORKSPACE_NAME"),
        shannon_lite_extra_args=data.get("SHANNON_LITE_EXTRA_ARGS"),
        temporal_address=data.get("TEMPORAL_ADDRESS"),
        shannon_task_queue_prefix=data.get(
            "SHANNON_TASK_QUEUE_PREFIX", "serverless-shannon"
        ),
        shannon_pipeline_testing=_to_bool(
            data.get("SHANNON_PIPELINE_TESTING", "false")
        ),
        cleanup_sandbox=_to_bool(data.get("CLEANUP_SANDBOX", "true")),
        create_pr_comment_payload=_to_bool(
            data.get("CREATE_PR_COMMENT_PAYLOAD", "true")
        ),
    )
    validate_request(request)
    return request


def validate_request(request: ScanRequest) -> None:
    if not (request.repo_url.startswith("https://") or request.repo_url.startswith("git@")):
        raise ValueError("TARGET_REPO_URL must be an https or ssh git URL")

    if request.provider == "anthropic" and not request.anthropic_api_key:
        raise ValueError("ANTHROPIC_API_KEY is required when MODEL_PROVIDER=anthropic")

    if request.provider == "claude_code" and not request.claude_code_oauth_token:
        raise ValueError(
            "CLAUDE_CODE_OAUTH_TOKEN is required when MODEL_PROVIDER=claude_code"
        )

    if request.provider == "openrouter":
        if not request.openrouter_api_key:
            raise ValueError(
                "OPENROUTER_API_KEY is required when MODEL_PROVIDER=openrouter"
            )
        if not request.openrouter_model:
            raise ValueError(
                "OPENROUTER_MODEL is required when MODEL_PROVIDER=openrouter"
            )


def request_to_env(request: ScanRequest) -> dict[str, str]:
    env = {
        "TARGET_REPO_URL": request.repo_url,
        "TARGET_REPO_REF": request.repo_ref,
        "TARGET_APP_URL": request.target_url,
        "GITHUB_PAT": request.github_pat,
        "GIT_AUTHOR_NAME": request.github_author_name,
        "GIT_AUTHOR_EMAIL": request.github_author_email,
        "REPORT_OUTPUT_BRANCH": request.output_branch,
        "REPORT_OUTPUT_DIR": request.output_dir,
        "SOURCE_SUBDIR": request.source_subdir,
        "MODEL_PROVIDER": request.provider,
        "CLAUDE_CODE_MAX_OUTPUT_TOKENS": request.claude_code_max_output_tokens,
        "SHANNON_COMMAND_TEMPLATE": request.shannon_command_template,
        "SHANNON_RUNTIME": request.shannon_runtime,
        "SHANNON_TASK_QUEUE_PREFIX": request.shannon_task_queue_prefix,
        "SHANNON_PIPELINE_TESTING": str(request.shannon_pipeline_testing).lower(),
    }
    if request.shannon_invoke_cmd:
        env["SHANNON_INVOKE_CMD"] = request.shannon_invoke_cmd
    if request.shannon_workspace_name:
        env["SHANNON_WORKSPACE_NAME"] = request.shannon_workspace_name
    if request.shannon_lite_extra_args:
        env["SHANNON_LITE_EXTRA_ARGS"] = request.shannon_lite_extra_args
    if request.temporal_address:
        env["TEMPORAL_ADDRESS"] = request.temporal_address
    if request.shannon_config_relpath:
        env["SHANNON_CONFIG_RELPATH"] = request.shannon_config_relpath
    if request.anthropic_api_key:
        env["ANTHROPIC_API_KEY"] = request.anthropic_api_key
    if request.claude_code_oauth_token:
        env["CLAUDE_CODE_OAUTH_TOKEN"] = request.claude_code_oauth_token
    if request.openai_api_key:
        env["OPENAI_API_KEY"] = request.openai_api_key
    if request.openrouter_api_key:
        env["OPENROUTER_API_KEY"] = request.openrouter_api_key
    if request.openrouter_model:
        env["OPENROUTER_MODEL"] = request.openrouter_model
    if request.router_default:
        env["ROUTER_DEFAULT"] = request.router_default
    elif request.provider == "openrouter" and request.openrouter_model:
        env["ROUTER_DEFAULT"] = f"openrouter,{request.openrouter_model}"
    env["CREATE_PR_COMMENT_PAYLOAD"] = str(request.create_pr_comment_payload).lower()
    return env


def _to_bool(value: str) -> bool:
    return value.strip().lower() in {"1", "true", "yes", "on"}
