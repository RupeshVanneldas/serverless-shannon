from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


Provider = Literal["anthropic", "claude_code", "openrouter"]
ServerlessBackendName = Literal["daytona", "modal", "custom"]
ShannonRuntime = Literal["lite", "worker"]


@dataclass(slots=True)
class ServerlessSettings:
    backend: ServerlessBackendName


@dataclass(slots=True)
class DaytonaSettings:
    api_key: str | None
    api_url: str
    target: str | None
    snapshot: str | None
    snapshot_name: str | None
    image: str | None
    sandbox_name: str | None


@dataclass(slots=True)
class ScanRequest:
    repo_url: str
    repo_ref: str
    target_url: str
    github_pat: str
    github_author_name: str
    github_author_email: str
    output_branch: str
    output_dir: str
    source_subdir: str
    shannon_config_relpath: str | None
    provider: Provider
    anthropic_api_key: str | None
    claude_code_oauth_token: str | None
    openai_api_key: str | None
    openrouter_api_key: str | None
    openrouter_model: str | None
    router_default: str | None
    claude_code_max_output_tokens: str
    shannon_command_template: str
    shannon_invoke_cmd: str | None
    shannon_runtime: ShannonRuntime
    shannon_workspace_name: str | None
    shannon_lite_extra_args: str | None
    temporal_address: str | None
    shannon_task_queue_prefix: str
    shannon_pipeline_testing: bool
    cleanup_sandbox: bool
    create_pr_comment_payload: bool
