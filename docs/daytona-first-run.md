# Daytona First Run

This is the first realistic path for your current access level:

- you have a `DAYTONA_API_KEY`
- you do not need Daytona UI access to dispatch jobs
- you currently only have an `OPENROUTER_API_KEY`

## What that means

The repo should be run in this mode for the first real test:

- `SERVERLESS_BACKEND=daytona`
- `SHANNON_RUNTIME=lite`
- `MODEL_PROVIDER=openrouter`

The flattened runtime will:

1. start Temporal inside the sandbox
2. start `claude-code-router`
3. route model calls through OpenRouter
4. run Shannon's worker directly

## Required secrets and settings

Set these in `.env`:

```bash
SERVERLESS_BACKEND=daytona
SHANNON_RUNTIME=lite

DAYTONA_API_KEY=...
DAYTONA_API_URL=https://app.daytona.io/api
DAYTONA_IMAGE=your-registry/serverless-shannon:tag

TARGET_REPO_URL=https://github.com/your-org/target-repo.git
TARGET_REPO_REF=dev
TARGET_APP_URL=https://staging.example.com
GITHUB_PAT=...

MODEL_PROVIDER=openrouter
OPENROUTER_API_KEY=...
OPENROUTER_MODEL=google/gemini-3-flash-preview
```

You can leave `ROUTER_DEFAULT` blank. The dispatcher will derive:

```text
openrouter,<OPENROUTER_MODEL>
```

## Registry requirement

The Daytona API key is enough to create and run sandboxes, but Daytona still needs an image it can pull.

So you need one of:

- a public Docker Hub image
- a public GHCR image
- a private registry that Daytona can access in your employer setup

This repo does not assume which registry your employer wants. Use:

```bash
./scripts/build-daytona-image.sh
TARGET_IMAGE=rupeshvanneldas/serverless-shannon:tagname ./scripts/publish-image.sh
```

Then set:

```bash
DAYTONA_IMAGE=rupeshvanneldas/serverless-shannon:tagname
```

## First manual run

After `.env` is filled:

```bash
source .venv/bin/activate
set -a
source .env
set +a
serverless-shannon print-env
serverless-shannon dispatch
```

## Expected first failure modes

The first real Daytona run is most likely to fail in one of these places:

- target repo auth
- target app reachability from the sandbox
- OpenRouter credential/model config
- Shannon runtime behavior against the real app

Those are good failures. They mean the execution chain itself is alive.
