# Handoff Guide

This document is the fastest way for a new engineer or coding agent to continue the project from the current stopping point.

## Current status

The project now has:

- a Python dispatcher that submits jobs to Daytona
- a backend abstraction so Daytona is the current implementation, not a permanent platform lock-in
- a custom Shannon runtime image published path for serverless execution
- a flattened Lite-style runtime path that avoids Docker-in-Docker by:
  - starting Temporal inside the sandbox
  - optionally starting `claude-code-router`
  - running Shannon's worker directly
- GitHub Actions workflow scaffolding for branch-triggered execution
- report write-back logic to a dedicated branch to avoid infinite workflow loops

## Most important implementation decisions

### 1. Serverless platform abstraction

The remote execution layer is intentionally abstracted.

Relevant files:

- [src/serverless_shannon/backend.py](/mnt/d/Downloads/Riipen/serverless-shannon/src/serverless_shannon/backend.py)
- [src/serverless_shannon/dispatcher.py](/mnt/d/Downloads/Riipen/serverless-shannon/src/serverless_shannon/dispatcher.py)
- [src/serverless_shannon/daytona_runner.py](/mnt/d/Downloads/Riipen/serverless-shannon/src/serverless_shannon/daytona_runner.py)

Meaning:

- the scan job definition is separate from the remote executor
- Daytona is the only live backend today
- Modal or another API-style serverless platform should be added as another adapter, not as a rewrite

### 2. Lite-first execution strategy

The project explicitly chose the Lite-style path first.

Relevant settings:

- `SHANNON_RUNTIME=lite`
- `MODEL_PROVIDER=openrouter` or `anthropic` or `claude_code`

Meaning:

- do not pivot the active implementation toward the full Shannon worker topology unless intentionally rescoping
- the full-stack Temporal/service topology remains a future enhancement

### 3. Flattened runtime instead of Docker-in-Docker

The upstream Shannon CLI still shells out to Docker and Compose internally.
That does not fit the desired Daytona serverless model cleanly.

So the image used here prefers a flattened runtime:

- [infra/daytona/run-shannon-lite-standalone.sh](/mnt/d/Downloads/Riipen/serverless-shannon/infra/daytona/run-shannon-lite-standalone.sh)
- [infra/daytona/run-shannon-job.sh](/mnt/d/Downloads/Riipen/serverless-shannon/infra/daytona/run-shannon-job.sh)
- [infra/daytona/shannon-sandbox.Dockerfile](/mnt/d/Downloads/Riipen/serverless-shannon/infra/daytona/shannon-sandbox.Dockerfile)

That flattened runtime:

1. starts a local Temporal dev server in the container
2. starts `claude-code-router` when router-compatible provider mode is used
3. executes Shannon's worker directly

## Current operator assumptions

At handoff time, the current real-world assumption is:

- the operator has a Daytona API key
- the operator has an OpenRouter API key
- the operator may not yet have a real target repo/app for testing

Because of that:

- the code path was tuned to make Daytona + OpenRouter the first realistic test
- fake placeholder targets will still fail, but now they fail after the infrastructure chain is alive

## What has already been proven

### Local image build

The custom image was built successfully in WSL and stored locally as:

- `serverless-shannon:local`

### Docker registry publish path

The image was also built and tagged for Docker Hub successfully from WSL.
There were authorization problems pushing from one environment/context, but the user later reported the image exists on Docker Hub:

- `rupeshvanneldas/serverless-shannon:latest`

### Standalone Shannon smoke test

The flattened runtime was locally exercised and reached progressively deeper checkpoints:

1. first failure: repo path was not a git repo
2. second failure: config path pointed to an empty file
3. third failure: reached live credential validation and failed on intentionally fake API key

That is strong evidence the standalone runtime path is alive.

## Current blocker at stop point

The active stop point is not Daytona or image build anymore.

The first blocking runtime input at the end of the session was:

- missing `GITHUB_PAT`

That variable is required because the job flow clones the target repo and pushes reports back to GitHub.

After that, the next likely blockers will be placeholder values for:

- `TARGET_REPO_URL`
- `TARGET_APP_URL`

## Files a new engineer should read first

Read in this order:

1. [README.md](/mnt/d/Downloads/Riipen/serverless-shannon/README.md)
2. [docs/daytona-first-run.md](/mnt/d/Downloads/Riipen/serverless-shannon/docs/daytona-first-run.md)
3. [docs/upstream-findings.md](/mnt/d/Downloads/Riipen/serverless-shannon/docs/upstream-findings.md)
4. this handoff file
5. [docs/project-report.md](/mnt/d/Downloads/Riipen/serverless-shannon/docs/project-report.md)

Then inspect implementation files in this order:

1. [src/serverless_shannon/config.py](/mnt/d/Downloads/Riipen/serverless-shannon/src/serverless_shannon/config.py)
2. [src/serverless_shannon/cli.py](/mnt/d/Downloads/Riipen/serverless-shannon/src/serverless_shannon/cli.py)
3. [src/serverless_shannon/dispatcher.py](/mnt/d/Downloads/Riipen/serverless-shannon/src/serverless_shannon/dispatcher.py)
4. [src/serverless_shannon/daytona_runner.py](/mnt/d/Downloads/Riipen/serverless-shannon/src/serverless_shannon/daytona_runner.py)
5. [src/serverless_shannon/job_script.py](/mnt/d/Downloads/Riipen/serverless-shannon/src/serverless_shannon/job_script.py)
6. [infra/daytona/run-shannon-job.sh](/mnt/d/Downloads/Riipen/serverless-shannon/infra/daytona/run-shannon-job.sh)
7. [infra/daytona/run-shannon-lite-standalone.sh](/mnt/d/Downloads/Riipen/serverless-shannon/infra/daytona/run-shannon-lite-standalone.sh)

## What to do next

### Minimum next action to continue the project

1. populate `.env` with a real `GITHUB_PAT`
2. replace placeholder target values with a real repo URL/ref and a reachable target app URL
3. rerun:

```bash
cd /mnt/d/Downloads/Riipen/serverless-shannon
source .venv/bin/activate
set -a
source .env
set +a
serverless-shannon print-env
serverless-shannon dispatch
```

### If Daytona dispatch fails

Check in this order:

1. API key validity
2. whether Daytona can pull `DAYTONA_IMAGE`
3. whether target repo URL is reachable with `GITHUB_PAT`
4. whether target app URL is reachable from the sandbox
5. whether the provider configuration matches the available model key

### If OpenRouter fails

Check in this order:

1. `MODEL_PROVIDER=openrouter`
2. `OPENROUTER_API_KEY`
3. `OPENROUTER_MODEL`
4. `ROUTER_DEFAULT`
5. router startup logs from the sandbox output

### If the project needs to pivot later

Future improvements intentionally left open:

- scaffold the full Shannon worker-supporting services as a fuller topology
- add Modal or another serverless backend adapter
- formalize remote log/artifact collection
- add better validation around registry accessibility from Daytona
