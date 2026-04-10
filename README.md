# serverless-shannon

This repo bootstraps the execution chain you described:

GitHub Actions trigger -> Daytona sandbox -> Shannon scan -> reports committed back to GitHub

It is designed as a local-first prototype that we can harden step by step, with the serverless execution layer intentionally separated behind an adapter boundary so Daytona is not a permanent lock-in.

## Current shape

- The repo now uses a backend adapter model for remote execution.
- `SERVERLESS_BACKEND=daytona` is the current live path.
- `SHANNON_RUNTIME=lite` is the current default runtime path.
- Future backends like Modal can plug into the same remote job contract instead of replacing the scanner orchestration code.
- A Python CLI dispatches a scan job to Daytona.
- The CLI can also create a Daytona snapshot from a registry image.
- The Daytona job clones the target repo, runs a configurable Shannon command, and commits findings to a dedicated reports branch.
- A GitHub Actions workflow triggers on `dev` and `test` pushes and avoids loops by ignoring `security-reports/**` plus `[skip shannon]` commit messages.
- A custom Daytona image scaffold is included so we can prebuild a snapshot with the official Shannon image as the base plus git, curl, jq, Python, and our wrapper.

## Important constraint from upstream docs

As of April 10, 2026, the public Shannon materials point to two different shapes:

- Shannon Lite-style auth guidance describing `ANTHROPIC_API_KEY` or `CLAUDE_CODE_OAUTH_TOKEN`
- the public `keygraph/shannon:latest` image, which is a worker-oriented runtime that expects Temporal-backed orchestration

For the Lite-style path, the published setup docs describe authentication with:

- `ANTHROPIC_API_KEY`
- `CLAUDE_CODE_OAUTH_TOKEN`

This is an implementation constraint for the current Lite demo path, not a product limitation we are baking into the architecture. The repo is intentionally keeping all three provider modes visible at the project level:

- `anthropic` for `ANTHROPIC_API_KEY`
- `claude_code` for `CLAUDE_CODE_OAUTH_TOKEN`
- `openrouter` through the router-compatible flattened runtime path

For the full `keygraph/shannon:latest` image, local inspection showed:

- `Entrypoint`: `/app/entrypoint.sh`
- `Cmd`: `node apps/worker/dist/temporal/worker.js`
- worker usage: `node dist/temporal/worker.js <webUrl> <repoPath> --task-queue <name> [options]`
- the container does **not** expose a `shannon` binary on `PATH`

That means a single Daytona sandbox image is not the whole Shannon stack by itself. The worker still expects supporting Shannon services, especially Temporal.

## Project layout

- [src/serverless_shannon/backend.py](/mnt/d/Downloads/Riipen/serverless-shannon/src/serverless_shannon/backend.py)
- [src/serverless_shannon/dispatcher.py](/mnt/d/Downloads/Riipen/serverless-shannon/src/serverless_shannon/dispatcher.py)
- [src/serverless_shannon/cli.py](/mnt/d/Downloads/Riipen/serverless-shannon/src/serverless_shannon/cli.py)
- [src/serverless_shannon/daytona_runner.py](/mnt/d/Downloads/Riipen/serverless-shannon/src/serverless_shannon/daytona_runner.py)
- [src/serverless_shannon/job_script.py](/mnt/d/Downloads/Riipen/serverless-shannon/src/serverless_shannon/job_script.py)
- [infra/daytona/shannon-sandbox.Dockerfile](/mnt/d/Downloads/Riipen/serverless-shannon/infra/daytona/shannon-sandbox.Dockerfile)
- [.github/workflows/shannon-dispatch.yml](/mnt/d/Downloads/Riipen/serverless-shannon/.github/workflows/shannon-dispatch.yml)

## Handoff docs

For the final project handoff and full chronology, read:

- [docs/handoff.md](/mnt/d/Downloads/Riipen/serverless-shannon/docs/handoff.md)
- [docs/project-report.md](/mnt/d/Downloads/Riipen/serverless-shannon/docs/project-report.md)

## Local bootstrap

1. Create a virtual environment and install the dispatcher:

```bash
./scripts/bootstrap-local.sh
```

2. Fill in `.env` with your real values:

```bash
source .venv/bin/activate
set -a
source .env
set +a
```

3. Inspect the rendered sandbox script before we run anything:

```bash
serverless-shannon print-job-script
```

4. Dispatch a scan into Daytona:

```bash
serverless-shannon dispatch
```

## Prebuild snapshot path

This is the direction that best matches your "let Daytona do the heavy work" plan.

1. Build a custom image locally on top of the official Shannon image:

```bash
./scripts/build-daytona-image.sh
```

2. Publish the built image to a registry that Daytona can pull:

```bash
TARGET_IMAGE=rupeshvanneldas/serverless-shannon:tagname ./scripts/publish-image.sh
```

3. Point `.env` at that registry image:

```bash
DAYTONA_IMAGE=rupeshvanneldas/serverless-shannon:tagname
```

4. Create the snapshot with the Python CLI:

```bash
./scripts/create-daytona-snapshot.sh
```

5. Set `DAYTONA_SNAPSHOT=shannon-runner` in `.env`.

6. Re-dispatch with `serverless-shannon dispatch`.

## Current implementation decision

We are proceeding with the Lite-style one-shot execution path first.

That means this project is currently optimized for:

- one remote sandbox job per scan
- simple API-driven serverless execution
- report artifacts committed back to GitHub
- minimal platform coupling so Daytona can later be swapped for Modal or another provider

The full Shannon worker topology is intentionally deferred.

Future users should still be able to switch the Lite-oriented auth mode between:

- `ANTHROPIC_API_KEY`
- `CLAUDE_CODE_OAUTH_TOKEN`

without rewriting orchestration code.

In the repo, that decision is now represented explicitly by:

- `SHANNON_RUNTIME=lite` as the default
- `SHANNON_RUNTIME=worker` reserved for the future full-stack path

The Lite wrapper now targets the upstream source-level CLI shape:

- `shannon start --url <target> --repo <repo-path> [--config <path>]`

For the Daytona-oriented no-Docker-in-Docker path, the image now prefers a flattened standalone runtime:

- start Temporal inside the sandbox
- optionally start `claude-code-router` for OpenRouter or OpenAI-compatible routing
- invoke Shannon's worker directly

## What still needs one real integration pass

The included image scaffold now assumes the cleanest likely path: inherit from `keygraph/shannon` and then call either:

- a `shannon` executable when `SHANNON_RUNTIME=lite`
- the packaged Temporal worker when `SHANNON_RUNTIME=worker`
- or `SHANNON_INVOKE_CMD` if your final image uses a different command path

That is still deliberate. For this repo, the next integration step is:

1. Rebuild the custom image with the flattened standalone runtime.
2. Smoke-test that image locally.
3. Publish the image to a registry Daytona can pull.
4. Create the Daytona snapshot.
5. Test one branch end to end.

What I confirmed from the upstream source:

- the repo root contains a `shannon` launcher script
- that launcher imports `apps/cli/dist/index.mjs`
- the CLI command for scans is `shannon start --url ... --repo ...`
- the current CLI `start` implementation still shells out to Docker and Docker Compose internally

So this repo now takes the flattened-runtime approach for the Daytona demo path instead of relying on inner Docker.

## What I verified from the official image

I inspected the public `keygraph/shannon:latest` image locally and confirmed:

- it exists on Docker Hub for `linux/amd64`
- the image entrypoint is `/app/entrypoint.sh`
- the default command is `node apps/worker/dist/temporal/worker.js`
- the worker accepts `webUrl`, `repoPath`, `--task-queue`, optional `--config`, optional `--output`, and optional `--pipeline-testing`
- there is no `shannon` executable on `PATH`

So the project does not use that worker path by default anymore. The wrapper in [infra/daytona/run-shannon-job.sh](/mnt/d/Downloads/Riipen/serverless-shannon/infra/daytona/run-shannon-job.sh) now defaults to the Lite runtime and only uses the worker path when `SHANNON_RUNTIME=worker` is explicitly selected.

## GitHub Actions behavior

The workflow at [.github/workflows/shannon-dispatch.yml](/mnt/d/Downloads/Riipen/serverless-shannon/.github/workflows/shannon-dispatch.yml):

- triggers on pushes to `dev` and `test`
- ignores `security-reports/**`
- skips when the triggering commit message contains `[skip shannon]`
- dispatches the job to Daytona
- writes scan results to the `shannon-reports` branch by default

## Current best path

Given the current access model you described, the most practical first real run is:

- Daytona via `DAYTONA_API_KEY`
- OpenRouter via the flattened router-compatible runtime
- a registry image that Daytona can pull

The step-by-step notes for that path are in [docs/daytona-first-run.md](/mnt/d/Downloads/Riipen/serverless-shannon/docs/daytona-first-run.md).

## Suggested next step

The cleanest next move is to validate the sandbox image:

1. build the flattened Lite image locally
2. smoke-test the standalone runtime path
3. publish the wrapped image to a registry Daytona can pull
4. create the Daytona snapshot
5. run one manual dispatch against a staging target

## Why this is portable now

The code that knows how to:

- build the scan job
- clone the repo
- run Shannon
- collect deliverables
- commit reports back to GitHub

is now separate from the code that knows how to:

- create a remote worker
- upload a script
- execute it
- collect logs

Today that second layer is implemented only for Daytona, but the first layer does not need to be rewritten for Modal or another API-driven serverless platform.

## Future improvements

- Scaffold the supporting services that the full Shannon worker runtime expects, including Temporal and any companion Shannon services.
- Add additional serverless adapters such as Modal on top of the existing backend contract.
