# The runner of the platform agents: one Kubernetes Job per task. Build it
# with the agent definitions (bootstrap/install.sh does this):
#   docker build --build-context agents=.. -t platform-starter-kit/platform-agent:dev .
ARG BASE_IMAGE=python:3.13-slim
FROM ${BASE_IMAGE}
# git: the runner (not the model) clones, commits and pushes the agent's branch.
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates \
    && rm -rf /var/lib/apt/lists/* && useradd --uid 10001 --create-home agent
WORKDIR /app
COPY pyproject.toml ./
COPY platform_agents ./platform_agents
RUN pip install --no-cache-dir '.[bedrock]'
# Only the definitions and instructions of the agents, not the runner again.
COPY --from=agents . /app/agents
RUN rm -rf /app/agents/runner /app/agents/deploy
ENV AGENTS_DIR=/app/agents AGENT_WORKDIR=/work
USER 10001
CMD ["platform-agent"]
