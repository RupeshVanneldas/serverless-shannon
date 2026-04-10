#!/usr/bin/env bash
set -Eeuo pipefail

target_url="${1:?target URL is required}"
repo_path="${2:?repo path is required}"
config_path="${3:-}"
deliverables_dir="${4:-/workspace/deliverables}"

mkdir -p "$deliverables_dir"

task_queue="${SHANNON_TASK_QUEUE_PREFIX:-serverless-shannon}-$(date -u +%Y%m%d%H%M%S)-$$"
runtime="${SHANNON_RUNTIME:-lite}"

if [[ "$runtime" == "lite" ]]; then
  if [[ -x /opt/serverless-shannon/bin/run-shannon-lite-standalone.sh ]] && [[ -f /app/apps/worker/dist/temporal/worker.js ]]; then
    /opt/serverless-shannon/bin/run-shannon-lite-standalone.sh \
      "$target_url" \
      "$repo_path" \
      "$config_path" \
      "$deliverables_dir"
    exit $?
  fi

  if ! command -v shannon >/dev/null 2>&1; then
    echo "Lite runtime requested, but neither the flattened runner nor a shannon executable is available." >&2
    exit 1
  fi

  args=(start --url "$target_url" --repo "$repo_path")
  if [[ -n "$config_path" ]]; then
    args+=(--config "$config_path")
  fi
  if [[ -n "${SHANNON_WORKSPACE_NAME:-}" ]]; then
    args+=(--workspace "$SHANNON_WORKSPACE_NAME")
  fi
  if [[ "${SHANNON_PIPELINE_TESTING:-false}" == "true" ]]; then
    args+=(--pipeline-testing)
  fi
  if [[ -n "${SHANNON_LITE_EXTRA_ARGS:-}" ]]; then
    # Extra args are intentionally shell-split to let callers pass supported flags.
    # This remains opt-in and is only used for the Lite wrapper path.
    # shellcheck disable=SC2206
    extra_args=(${SHANNON_LITE_EXTRA_ARGS})
    args+=("${extra_args[@]}")
  fi

  shannon "${args[@]}"
elif [[ "$runtime" == "worker" ]] && [[ -f /app/apps/worker/dist/temporal/worker.js ]]; then
  args=(
    node
    /app/apps/worker/dist/temporal/worker.js
    "$target_url"
    "$repo_path"
    --task-queue
    "$task_queue"
    --output
    "$deliverables_dir"
  )
  if [[ -n "$config_path" ]]; then
    args+=(--config "$config_path")
  fi
  if [[ "${SHANNON_PIPELINE_TESTING:-false}" == "true" ]]; then
    args+=(--pipeline-testing)
  fi

  "${args[@]}"
elif [[ -n "${SHANNON_INVOKE_CMD:-}" ]]; then
  invoke_cmd="${SHANNON_INVOKE_CMD//\{target_url\}/$target_url}"
  invoke_cmd="${invoke_cmd//\{repo_path\}/$repo_path}"
  invoke_cmd="${invoke_cmd//\{config_path\}/$config_path}"
  invoke_cmd="${invoke_cmd//\{deliverables_dir\}/$deliverables_dir}"
  bash -lc "$invoke_cmd"
else
  cat >&2 <<'EOF'
The selected Shannon runtime could not be launched.

What this means:
- SHANNON_RUNTIME=lite expects a `shannon` executable on PATH, unless SHANNON_INVOKE_CMD is provided.
- SHANNON_RUNTIME=worker expects /app/apps/worker/dist/temporal/worker.js, unless SHANNON_INVOKE_CMD is provided.

Important:
- The upstream Lite CLI entrypoint is `shannon start --url ... --repo ...`.
- This image prefers a flattened standalone path that starts Temporal locally and invokes the Shannon worker directly.
- If that standalone path is unavailable, the fallback CLI still shells out to Docker/Compose.

Next step:
1. For the current project direction, keep SHANNON_RUNTIME=lite.
2. Build or wrap a Lite image that exposes the standalone one-shot path cleanly.
3. If the executable is not literally named `shannon`, set SHANNON_INVOKE_CMD.
4. Use SHANNON_RUNTIME=worker only for the future full-stack path.
EOF
  exit 1
fi

if [[ -d "deliverables" ]]; then
  cp -R deliverables/. "$deliverables_dir"/
fi
