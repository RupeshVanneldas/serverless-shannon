#!/usr/bin/env bash
set -Eeuo pipefail

cd "$(dirname "$0")/.."

source_image="${SOURCE_IMAGE:-serverless-shannon:local}"
target_image="${TARGET_IMAGE:-}"

if [[ -z "$target_image" ]]; then
  echo "TARGET_IMAGE is required, for example:"
  echo "  TARGET_IMAGE=ghcr.io/your-org/serverless-shannon:latest ./scripts/publish-image.sh"
  exit 1
fi

docker tag "$source_image" "$target_image"
docker push "$target_image"

echo
echo "Published image:"
echo "  $target_image"
