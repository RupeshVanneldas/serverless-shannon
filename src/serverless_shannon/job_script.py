from __future__ import annotations

from .models import ScanRequest


def build_job_script(request: ScanRequest) -> str:
    return f"""#!/usr/bin/env bash
set -Eeuo pipefail

: "${{TARGET_REPO_URL:?TARGET_REPO_URL is required}}"
: "${{TARGET_REPO_REF:?TARGET_REPO_REF is required}}"
: "${{TARGET_APP_URL:?TARGET_APP_URL is required}}"
: "${{GITHUB_PAT:?GITHUB_PAT is required}}"
: "${{REPORT_OUTPUT_BRANCH:?REPORT_OUTPUT_BRANCH is required}}"
: "${{REPORT_OUTPUT_DIR:?REPORT_OUTPUT_DIR is required}}"
: "${{SOURCE_SUBDIR:?SOURCE_SUBDIR is required}}"
: "${{MODEL_PROVIDER:?MODEL_PROVIDER is required}}"
: "${{SHANNON_COMMAND_TEMPLATE:?SHANNON_COMMAND_TEMPLATE is required}}"

timestamp="$(date -u +%Y%m%dT%H%M%SZ)"
workspace_root="/tmp/serverless-shannon-workspace"
source_dir="$workspace_root/source-repo"
reports_dir="$workspace_root/reports-repo"
deliverables_dir="$workspace_root/deliverables"
staged_report_dir="$workspace_root/staged-report"
report_rel_dir="$REPORT_OUTPUT_DIR/$TARGET_REPO_REF/$timestamp"

mkdir -p "$workspace_root" "$deliverables_dir" "$staged_report_dir"

export GIT_TERMINAL_PROMPT=0
export GIT_AUTHOR_NAME="${{GIT_AUTHOR_NAME:-serverless-shannon[bot]}}"
export GIT_AUTHOR_EMAIL="${{GIT_AUTHOR_EMAIL:-serverless-shannon[bot]@users.noreply.github.com}}"
export GIT_COMMITTER_NAME="$GIT_AUTHOR_NAME"
export GIT_COMMITTER_EMAIL="$GIT_AUTHOR_EMAIL"

auth_header="Authorization: Bearer $GITHUB_PAT"

git -c http.extraHeader="$auth_header" clone --depth 1 --branch "$TARGET_REPO_REF" "$TARGET_REPO_URL" "$source_dir"

config_path=""
if [[ -n "${{SHANNON_CONFIG_RELPATH:-}}" ]]; then
  config_path="$source_dir/$SOURCE_SUBDIR/$SHANNON_CONFIG_RELPATH"
fi
repo_scan_path="$source_dir/$SOURCE_SUBDIR"
if [[ -n "$config_path" && ! -f "$config_path" ]]; then
  echo "Configured Shannon config file not found: $config_path" >&2
  exit 1
fi

run_command="$SHANNON_COMMAND_TEMPLATE"
run_command="${{run_command//\\{{target_url\\}}/$TARGET_APP_URL}}"
run_command="${{run_command//\\{{repo_path\\}}/$repo_scan_path}}"
run_command="${{run_command//\\{{deliverables_dir\\}}/$deliverables_dir}}"
run_command="${{run_command//\\{{config_path\\}}/$config_path}}"

echo "Running Shannon command template inside sandbox..."
bash -lc "$run_command"

if [[ ! -d "$deliverables_dir" ]]; then
  echo "Expected deliverables directory not found: $deliverables_dir" >&2
  exit 1
fi

cp -R "$deliverables_dir"/. "$staged_report_dir"/

if git -c http.extraHeader="$auth_header" ls-remote --exit-code --heads "$TARGET_REPO_URL" "$REPORT_OUTPUT_BRANCH" >/dev/null 2>&1; then
  git -c http.extraHeader="$auth_header" clone --depth 1 --branch "$REPORT_OUTPUT_BRANCH" "$TARGET_REPO_URL" "$reports_dir"
else
  mkdir -p "$reports_dir"
  cd "$reports_dir"
  git init
  git remote add origin "$TARGET_REPO_URL"
  git checkout -b "$REPORT_OUTPUT_BRANCH"
fi

cd "$reports_dir"
mkdir -p "$report_rel_dir"
cp -R "$staged_report_dir"/. "$report_rel_dir"/

metadata_path="$report_rel_dir/metadata.json"
cat > "$metadata_path" <<EOF
{{
  "source_repo": "$TARGET_REPO_URL",
  "source_ref": "$TARGET_REPO_REF",
  "target_url": "$TARGET_APP_URL",
  "generated_at_utc": "$timestamp",
  "provider": "$MODEL_PROVIDER"
}}
EOF

if [[ "${{CREATE_PR_COMMENT_PAYLOAD:-true}}" == "true" ]]; then
  summary_path="$report_rel_dir/pr-comment.md"
  cat > "$summary_path" <<EOF
Shannon scan completed for `$TARGET_REPO_REF`.

Reports were written to `$report_rel_dir` on branch `$REPORT_OUTPUT_BRANCH`.
EOF
fi

git add "$REPORT_OUTPUT_DIR"
if git diff --cached --quiet; then
  echo "No report changes detected; nothing to commit."
  exit 0
fi

git commit -m "chore(shannon): add scan report for $TARGET_REPO_REF [skip shannon]"
git -c http.extraHeader="$auth_header" push origin "$REPORT_OUTPUT_BRANCH"
"""
