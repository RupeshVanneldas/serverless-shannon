# Project Report

## Purpose

This report captures the full project journey from the initial request through the current stopping point. It is intentionally verbose so that a human engineer or coding agent can reconstruct the work, the design decisions, the verification steps, and the remaining gaps without relying on chat history.

## Original project goal

The project goal was to create a system where:

- GitHub Actions triggers on repository events
- Daytona provides the execution environment
- Shannon performs the scan
- the target GitHub repository stores the scan results
- the design remains portable so a future move to another serverless platform like Modal does not force a rewrite

The desired event chain was:

1. push to a branch like `dev`
2. GitHub Actions starts
3. GitHub Actions sends context and secrets to Daytona
4. Daytona spins up a sandbox
5. Shannon runs inside that sandbox
6. findings are written to `security-reports/shannon/`
7. findings are committed back in a loop-safe way

## Key constraints from the user

The user emphasized:

- Daytona is the current demo target, but not a permanent platform choice
- OpenRouter is the currently available model credential
- Anthropic and Claude Code support should remain possible later
- avoid Docker-in-Docker if possible
- prefer a prebuilt/custom sandbox image where practical
- make the project easy to hand off

## Repository starting state

At the beginning, the working directory was effectively empty other than a `.codex` file.

Observed state:

```bash
pwd
ls -la
rg --files
```

Outcome:

- no useful project files existed yet
- the repo was not initialized as git
- implementation started from scratch

## Initial scaffolding work

The first major milestone was building a local-first project structure.

Created areas included:

- Python package and CLI
- Daytona dispatch logic
- runtime job script generation
- custom image scaffolding
- GitHub Actions scaffold
- `.env.example`
- README

Core files created during this phase:

- [pyproject.toml](/mnt/d/Downloads/Riipen/serverless-shannon/pyproject.toml)
- [src/serverless_shannon/cli.py](/mnt/d/Downloads/Riipen/serverless-shannon/src/serverless_shannon/cli.py)
- [src/serverless_shannon/config.py](/mnt/d/Downloads/Riipen/serverless-shannon/src/serverless_shannon/config.py)
- [src/serverless_shannon/job_script.py](/mnt/d/Downloads/Riipen/serverless-shannon/src/serverless_shannon/job_script.py)
- [src/serverless_shannon/daytona_runner.py](/mnt/d/Downloads/Riipen/serverless-shannon/src/serverless_shannon/daytona_runner.py)
- [infra/daytona/shannon-sandbox.Dockerfile](/mnt/d/Downloads/Riipen/serverless-shannon/infra/daytona/shannon-sandbox.Dockerfile)
- [.github/workflows/shannon-dispatch.yml](/mnt/d/Downloads/Riipen/serverless-shannon/.github/workflows/shannon-dispatch.yml)

## Early architecture decision: separate orchestration from backend

After the user clarified that the employer may later use other serverless platforms, the project was refactored so that:

- scan orchestration is backend-agnostic
- remote execution is backend-specific

This produced:

- [src/serverless_shannon/backend.py](/mnt/d/Downloads/Riipen/serverless-shannon/src/serverless_shannon/backend.py)
- [src/serverless_shannon/dispatcher.py](/mnt/d/Downloads/Riipen/serverless-shannon/src/serverless_shannon/dispatcher.py)

Outcome:

- Daytona remains the current adapter
- adding Modal later should not require rewriting scan logic

## Provider decision evolution

The provider story evolved in several steps.

### Step 1

The first interpretation from upstream docs suggested Shannon Lite was primarily documented for:

- `ANTHROPIC_API_KEY`
- `CLAUDE_CODE_OAUTH_TOKEN`

OpenRouter was initially treated conservatively as a future extension point.

### Step 2

Later upstream source inspection showed a router-compatible path and environment forwarding for:

- `OPENROUTER_API_KEY`
- `OPENAI_API_KEY`
- `ROUTER_DEFAULT`

This made it possible to support OpenRouter within the flattened runtime approach.

### Final state

The repo now keeps all three provider modes visible:

- `anthropic`
- `claude_code`
- `openrouter`

With the practical current demo path tuned toward:

- `MODEL_PROVIDER=openrouter`

## Runtime path investigation

One of the biggest technical questions was how Shannon should actually run inside a Daytona sandbox.

### What was investigated

The following were inspected:

- upstream Shannon image metadata
- image entrypoint and command
- filesystem contents inside the image
- the upstream GitHub repository
- the CLI source
- the worker source
- docker compose files
- environment handling
- router configuration

Representative commands and checks used during investigation:

```bash
docker manifest inspect keygraph/shannon:latest
docker pull --platform linux/amd64 keygraph/shannon:latest
docker inspect keygraph/shannon:latest --format '{{json .Config.Entrypoint}} {{json .Config.Cmd}} {{json .Config.WorkingDir}}'
docker run --rm --entrypoint /bin/cat keygraph/shannon:latest /app/entrypoint.sh
git clone --depth 1 https://github.com/KeygraphHQ/shannon.git /tmp/keygraph-shannon
sed -n '1,260p' /tmp/keygraph-shannon/Dockerfile
sed -n '1,260p' /tmp/keygraph-shannon/apps/cli/src/index.ts
sed -n '1,320p' /tmp/keygraph-shannon/apps/cli/src/commands/start.ts
sed -n '1,280p' /tmp/keygraph-shannon/apps/cli/src/env.ts
sed -n '1,280p' /tmp/keygraph-shannon/docker-compose.yml
```

### What was learned

Key findings:

- the public `keygraph/shannon:latest` image is worker-oriented
- its default command is the Temporal worker, not a simple one-shot CLI
- the CLI entrypoint for scans is `shannon start --url ... --repo ...`
- the CLI `start` path still shells out to Docker and Compose internally

This created a mismatch with the desired Daytona serverless model.

## Major design pivot: flattened runtime

To avoid Docker-in-Docker while still staying close to the upstream behavior, the project pivoted to a flattened runtime inside the custom image.

That runtime:

1. starts a local Temporal dev server inside the container
2. optionally starts `claude-code-router`
3. runs the Shannon worker directly

Files implementing that:

- [infra/daytona/run-shannon-lite-standalone.sh](/mnt/d/Downloads/Riipen/serverless-shannon/infra/daytona/run-shannon-lite-standalone.sh)
- [infra/daytona/router-config.template.json](/mnt/d/Downloads/Riipen/serverless-shannon/infra/daytona/router-config.template.json)

This was one of the most important outcomes of the whole effort.

## Build and packaging challenges

Several packaging issues were hit and resolved.

### Challenge 1: base image package manager mismatch

The custom image initially assumed `apt-get`.
The upstream base image is Chainguard Wolfi, so the package manager is `apk`.

Observed failure:

- `apt-get: not found`

Resolution:

- switched the Dockerfile to use `apk`
- corrected package names to Wolfi-compatible names

### Challenge 2: missing package name for `envsubst`

The first package guess used `gettext-envsubst`.
Wolfi exposed `gettext` instead.

Verification used:

```bash
docker run --rm --entrypoint /bin/sh keygraph/shannon:latest -lc 'apk update >/dev/null && apk search envsubst && apk search gettext'
```

Resolution:

- install `gettext`

### Challenge 3: Docker context mismatch

At one point the image existed in one Docker context while pushes were attempted from another context.

Symptoms:

- local image appeared to exist in one place
- push path reported `No such image`

Resolution:

- rebuild in the active daemon/context used for push

## Local runtime smoke tests

Multiple smoke tests were performed against the standalone runtime.

### Smoke test 1

Command shape:

```bash
docker run --rm --entrypoint /opt/serverless-shannon/bin/run-shannon-lite-standalone.sh ...
```

Outcome:

- runtime started
- failed because the mounted repo was not a git repository

Resolution:

- initialize a git repo in the smoke-test directory

### Smoke test 2

Outcome:

- got past repo validation
- failed because the config file was empty

Resolution:

- determine the minimum valid config shape from upstream schema
- create [configs/smoke-minimal.yaml](/mnt/d/Downloads/Riipen/serverless-shannon/configs/smoke-minimal.yaml)

### Smoke test 3

Outcome:

- got past repo validation
- got past config validation
- reached live credential validation
- failed on intentionally fake API key

This was a strong proof that the flattened runtime path works through real Shannon preflight.

## Daytona/API path progress

The project eventually moved from local-only validation to the dispatcher path.

Important progress points:

- local Python environment was missing `venv`, `pip`, and `ensurepip`
- after the user installed:

```bash
sudo apt-get update
sudo apt-get install -y python3-pip python3.12-venv
```

the local Python environment could be created and the dispatcher installed

### WSL environment issue

The `.env` file initially had CRLF line endings.

Symptoms:

- Bash emitted `$'\r': command not found`
- values included trailing `\r`

Resolution command:

```bash
sed -i 's/\r$//' .env
```

### Current dispatcher blocker

After environment cleanup, the dispatcher reached application-level validation and failed on:

- missing `GITHUB_PAT`

This is expected because the job is designed to clone and push to a repo.

## Registry publishing journey

### Docker Hub

There were repeated `insufficient_scope` authorization issues while trying to push from one environment.
The problem appeared to be account/repo/token permissions rather than image size.

However, the user later rebuilt and pushed successfully from WSL and confirmed:

- image exists on Docker Hub
- repository: `rupeshvanneldas/serverless-shannon`
- tag: `latest`

### GHCR

There was a short exploration of GHCR as a fallback, but the user explicitly chose to revert and stay with Docker Hub for the current demo.

## GitHub Actions logic

The workflow scaffold was designed to:

- trigger on `dev` and `test`
- ignore `security-reports/**`
- skip commits that contain `[skip shannon]`
- dispatch work to Daytona

Why this matters:

- findings committed back into the repo should not create infinite trigger loops

Relevant file:

- [.github/workflows/shannon-dispatch.yml](/mnt/d/Downloads/Riipen/serverless-shannon/.github/workflows/shannon-dispatch.yml)

## Security and secret handling

At handoff time, local secrets existed in:

- `.env`
- `token.txt`

These should not be committed.

The ignore rules were tightened to exclude:

- `.env`
- `token.txt`
- `.venv/`
- `build/`
- `*.egg-info/`
- `.codex`

Relevant files:

- [.gitignore](/mnt/d/Downloads/Riipen/serverless-shannon/.gitignore)
- [.gitattributes](/mnt/d/Downloads/Riipen/serverless-shannon/.gitattributes)

## Current `.env` expectations

At a minimum, the real first dispatch requires:

- `DAYTONA_API_KEY`
- `DAYTONA_IMAGE=rupeshvanneldas/serverless-shannon:latest`
- `MODEL_PROVIDER=openrouter`
- `OPENROUTER_API_KEY`
- `GITHUB_PAT`
- `TARGET_REPO_URL`
- `TARGET_REPO_REF`
- `TARGET_APP_URL`

If those last four values remain placeholders, the next real failure will occur there rather than in infrastructure.

## Recommended continuation plan

### Immediate next operator action

1. set a real `GITHUB_PAT`
2. replace fake target repo/app values
3. run:

```bash
cd /mnt/d/Downloads/Riipen/serverless-shannon
source .venv/bin/activate
set -a
source .env
set +a
serverless-shannon print-env
serverless-shannon dispatch
```

### If the goal is to productionize

1. verify the image can be pulled by Daytona from the registry
2. run one successful manual dispatch
3. harden GitHub Actions inputs and secrets
4. consider better structured job logging/artifacts
5. add a backend adapter for a second serverless platform to validate portability

## Final handoff summary

The project is no longer at a speculative stage.

What is real and working now:

- codebase scaffold
- backend abstraction
- Daytona adapter
- Docker image build
- flattened Shannon standalone runtime
- OpenRouter-compatible router path
- local runtime smoke testing through Shannon preflight
- Docker Hub image publication path selected by the user

What is not yet complete:

- a real successful Daytona run against a real repo/app with real GitHub PAT and target inputs
- GitHub remote repository creation/push for this project repo itself
- future full-worker-topology work

The next engineer should not restart from scratch.
They should begin with the current docs, fill in real runtime inputs, and execute the first real dispatch.
