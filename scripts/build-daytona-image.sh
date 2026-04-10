#!/usr/bin/env bash
set -Eeuo pipefail

cd "$(dirname "$0")/.."

image_name="${IMAGE_NAME:-serverless-shannon:local}"
base_image="${SHANNON_BASE_IMAGE:-keygraph/shannon:latest}"
platform="${DOCKER_PLATFORM:-linux/amd64}"

docker build \
  --platform "$platform" \
  --build-arg "SHANNON_BASE_IMAGE=$base_image" \
  -f infra/daytona/shannon-sandbox.Dockerfile \
  -t "$image_name" \
  .

echo
echo "Built image: $image_name"
echo "Base image: $base_image"
echo "Platform: $platform"
