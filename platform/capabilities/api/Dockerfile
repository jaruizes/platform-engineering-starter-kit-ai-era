# The platform API. Build it with the code Golden Paths and the capability
# schema it serves (bootstrap/install.sh does this):
#   docker build \
#     --build-context golden-paths=../golden-paths \
#     --build-context schema=../schema \
#     --build-context agents=../agents \
#     --build-context standards=../../cognitive/knowledge/standards \
#     --build-context relation-graph=../../cognitive/relation-graph \
#     -t platform-starter-kit/platform-api:dev .
ARG BASE_IMAGE=python:3.13-slim
FROM ${BASE_IMAGE}
# git pushes the first commit of each new repository, keeping executable bits.
RUN apt-get update && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/* && useradd --uid 10001 platform
WORKDIR /app
COPY pyproject.toml ./
COPY platform_api ./platform_api
# With the Bedrock client too, for the assistant on AWS (MODEL_PROVIDER=bedrock).
RUN pip install --no-cache-dir '.[bedrock]'
COPY --from=golden-paths . /app/golden-paths
COPY --from=schema capability-definition.schema.json /app/schema/capability-definition.schema.json
# The platform agents it offers and runs (their definitions, not the runner).
COPY --from=agents . /app/agents
RUN rm -rf /app/agents/runner /app/agents/deploy
# The engineering standards the assistant reads to answer how things are built.
COPY --from=standards . /app/standards
# The relation graph of the cognitive layer (impact, needs, diagnosis), on FalkorDB.
COPY --from=relation-graph relation_graph /app/lib/relation_graph
ENV GOLDEN_PATHS_DIR=/app/golden-paths \
    CAPABILITY_SCHEMA=/app/schema/capability-definition.schema.json \
    AGENTS_DIR=/app/agents \
    STANDARDS_DIR=/app/standards \
    PYTHONPATH=/app/lib
USER 10001
CMD ["platform-api"]
