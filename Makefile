PYTHON ?= python3
IMAGE_NAME ?= serverless-shannon:local
DOCKERFILE ?= infra/daytona/shannon-sandbox.Dockerfile
SHANNON_BASE_IMAGE ?= keygraph/shannon:latest

.PHONY: venv install print-env print-job-script build-image

venv:
	$(PYTHON) -m venv .venv

install:
	. .venv/bin/activate && python -m pip install --upgrade pip && python -m pip install .

print-env:
	PYTHONPATH=src $(PYTHON) -m serverless_shannon.cli print-env

print-job-script:
	PYTHONPATH=src $(PYTHON) -m serverless_shannon.cli print-job-script

build-image:
	docker build --platform linux/amd64 --build-arg SHANNON_BASE_IMAGE=$(SHANNON_BASE_IMAGE) -f $(DOCKERFILE) -t $(IMAGE_NAME) .
