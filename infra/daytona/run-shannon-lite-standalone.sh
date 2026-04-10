#!/usr/bin/env bash
set -Eeuo pipefail

target_url="${1:?target URL is required}"
repo_path="${2:?repo path is required}"
config_path="${3:-}"
deliverables_dir="${4:-/workspace/deliverables}"

mkdir -p "$deliverables_dir" /tmp/shannon-runtime

temporal_pid=""
router_pid=""

cleanup() {
  if [[ -n "$router_pid" ]] && kill -0 "$router_pid" 2>/dev/null; then
    kill "$router_pid" 2>/dev/null || true
  fi
  if [[ -n "$temporal_pid" ]] && kill -0 "$temporal_pid" 2>/dev/null; then
    kill "$temporal_pid" 2>/dev/null || true
  fi
}

trap cleanup EXIT

if ! command -v temporal >/dev/null 2>&1; then
  echo "Temporal CLI is not installed in the image." >&2
  exit 1
fi

if [[ -n "${ROUTER_DEFAULT:-}" ]] && [[ -n "${OPENROUTER_API_KEY:-}${OPENAI_API_KEY:-}" ]]; then
  mkdir -p /tmp/.claude-code-router
  export OPENROUTER_MODEL="${OPENROUTER_MODEL:-google/gemini-3-flash-preview}"
  export OPENAI_MODEL="${OPENAI_MODEL:-gpt-5-mini}"
  envsubst < /opt/serverless-shannon/config/router-config.template.json \
    > /tmp/.claude-code-router/config.json
  ccr start >/tmp/shannon-runtime/router.log 2>&1 &
  router_pid="$!"

  for _ in $(seq 1 30); do
    if curl -fsS http://127.0.0.1:3456/health >/dev/null 2>&1; then
      export ANTHROPIC_BASE_URL="http://127.0.0.1:3456"
      export ANTHROPIC_AUTH_TOKEN="shannon-router-key"
      break
    fi
    sleep 2
  done
fi

temporal server start-dev \
  --ip 0.0.0.0 \
  --db-filename /tmp/shannon-temporal.db \
  >/tmp/shannon-runtime/temporal.log 2>&1 &
temporal_pid="$!"

for _ in $(seq 1 45); do
  if temporal operator cluster health --address localhost:7233 >/dev/null 2>&1; then
    export TEMPORAL_ADDRESS="localhost:7233"
    break
  fi
  sleep 2
done

task_queue="${SHANNON_TASK_QUEUE_PREFIX:-serverless-shannon}-$(date -u +%Y%m%d%H%M%S)-$$"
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
if [[ -n "${SHANNON_WORKSPACE_NAME:-}" ]]; then
  args+=(--workspace "$SHANNON_WORKSPACE_NAME")
fi
if [[ "${SHANNON_PIPELINE_TESTING:-false}" == "true" ]]; then
  args+=(--pipeline-testing)
fi

"${args[@]}"
