# Upstream Findings

Date checked: April 10, 2026

## Official image

Local inspection of `keygraph/shannon:latest` showed:

- Docker image digest: `sha256:656296ee17d6d560cbcb8b1102a3c323f1da2cf0cefcece881ff43a2e16c6236`
- Working directory: `/app`
- Entrypoint: `/app/entrypoint.sh`
- Default command: `node apps/worker/dist/temporal/worker.js`

The worker's built-in usage string is:

```text
node dist/temporal/worker.js <webUrl> <repoPath> --task-queue <name> [options]
```

Recognized flags in the built artifact:

- `--task-queue <name>` required
- `--config <path>` optional
- `--output <path>` optional
- `--workspace <name>` optional
- `--pipeline-testing` optional

Observed runtime expectations:

- `TEMPORAL_ADDRESS` defaults to `localhost:7233`
- the worker bundles workflows, creates a Temporal worker, starts a workflow, waits for completion, and then copies deliverables

## Important implication

The public Shannon image is not a self-contained single-command scanner in the way a simple CLI image would be. It is a worker-oriented container that expects Shannon's broader service topology.

That means there are two realistic ways to proceed:

1. Use a Lite-style or other one-shot Shannon runtime inside Daytona if you can confirm that command path.
2. Treat Daytona as the place where a fuller Shannon service topology runs, or connect the sandboxed worker to separately hosted Shannon services.

## Current project decision

For this project, we are choosing option 1 first:

- wire a Lite-style one-shot scan path for the Daytona demonstration
- keep the code portable across serverless providers via the backend adapter layer
- defer the full worker topology to a future improvement

Within that Lite-first path, the project should continue to support both upstream-documented auth modes:

- `ANTHROPIC_API_KEY`
- `CLAUDE_CODE_OAUTH_TOKEN`

Repository implementation note:

- default runtime: `SHANNON_RUNTIME=lite`
- future full-stack runtime: `SHANNON_RUNTIME=worker`

## Lite CLI source findings

After cloning `https://github.com/KeygraphHQ/shannon` and inspecting the source:

- root launcher: `./shannon`
- launcher contents: sets `SHANNON_LOCAL=1` and imports `./apps/cli/dist/index.mjs`
- scan command shape: `shannon start --url <url> --repo <path>`
- the CLI `start` command still orchestrates Docker image checks, Docker Compose infra startup, and worker container spawning

Implication:

The real Lite CLI path is now known. For this project, the Daytona demo path uses a flattened custom runtime:

1. start a local Temporal dev server inside the sandbox
2. optionally start `claude-code-router` for OpenRouter/OpenAI-compatible routing
3. invoke Shannon's worker directly

This avoids Docker-in-Docker while staying close to the upstream execution model.
