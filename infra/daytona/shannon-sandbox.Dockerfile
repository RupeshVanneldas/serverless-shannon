ARG SHANNON_BASE_IMAGE=keygraph/shannon:latest
FROM temporalio/temporal:latest AS temporal

FROM ${SHANNON_BASE_IMAGE}
ENV DEBIAN_FRONTEND=noninteractive

RUN apk update && apk add --no-cache \
    bash \
    ca-certificates \
    curl \
    git \
    jq \
    gettext \
    python3 \
    py3-pip \
    py3-virtualenv

COPY --from=temporal /usr/local/bin/temporal /usr/local/bin/temporal

WORKDIR /opt/serverless-shannon

COPY infra/daytona/run-shannon-job.sh /opt/serverless-shannon/bin/run-shannon-job.sh
COPY infra/daytona/run-shannon-lite-standalone.sh /opt/serverless-shannon/bin/run-shannon-lite-standalone.sh
COPY infra/daytona/router-config.template.json /opt/serverless-shannon/config/router-config.template.json

RUN npm install -g @musistudio/claude-code-router && \
    chmod +x /opt/serverless-shannon/bin/run-shannon-job.sh /opt/serverless-shannon/bin/run-shannon-lite-standalone.sh

CMD ["sleep", "infinity"]
