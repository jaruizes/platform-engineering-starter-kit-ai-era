# The runner of the platform pipelines (Gitea Actions, host mode): the steps
# run in this container, which has what service and frontend builds need: a
# JDK, Node, Git, Python + pip/venv, the ECR helper and crane for daemonless
# OCI images, and Trivy for the supply chain gate (vulnerabilities of the SBOM).
ARG ACT_RUNNER_VERSION=0.6.1

FROM gitea/act_runner:${ACT_RUNNER_VERSION} AS act-runner

FROM --platform=$BUILDPLATFORM golang:1.25 AS ecr-login
ARG TARGETOS TARGETARCH
ARG ECR_LOGIN_VERSION=v0.12.0
RUN export CGO_ENABLED=0 GOOS=$TARGETOS GOARCH=$TARGETARCH \
    && go install github.com/awslabs/amazon-ecr-credential-helper/ecr-login/cli/docker-credential-ecr-login@${ECR_LOGIN_VERSION} \
    && go install github.com/google/go-containerregistry/cmd/crane@v0.20.3 \
    && mkdir /out \
    && cp "$(find /go/bin -name docker-credential-ecr-login)" /out/ \
    && cp "$(find /go/bin -name crane)" /out/

FROM eclipse-temurin:21-jdk-noble
ARG TARGETARCH
ARG NODE_VERSION=22.14.0
# Pinned on purpose: Trivy 0.69.4 was a compromised release (GHSA-69fq-xp46-6x23).
# Change it only to a version Aqua Security lists as safe, and the archive is
# checked against the release's checksums.
ARG TRIVY_VERSION=0.69.3
RUN apt-get update \
    && apt-get install -y --no-install-recommends git ca-certificates python3 python3-pip python3-venv curl xz-utils \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 10001 runner \
    && case "$TARGETARCH" in amd64) node_arch=x64 ;; arm64) node_arch=arm64 ;; *) echo "Unsupported architecture: $TARGETARCH" >&2; exit 1 ;; esac \
    && mkdir -p /opt/node \
    && curl -fsSL "https://nodejs.org/dist/v${NODE_VERSION}/node-v${NODE_VERSION}-linux-${node_arch}.tar.xz" \
      | tar -xJ --strip-components=1 -C /opt/node \
    && case "$TARGETARCH" in amd64) trivy_arch=64bit ;; arm64) trivy_arch=ARM64 ;; esac \
    && trivy_archive="trivy_${TRIVY_VERSION}_Linux-${trivy_arch}.tar.gz" \
    && cd /tmp \
    && curl -fsSLO "https://github.com/aquasecurity/trivy/releases/download/v${TRIVY_VERSION}/${trivy_archive}" \
    && curl -fsSL "https://github.com/aquasecurity/trivy/releases/download/v${TRIVY_VERSION}/trivy_${TRIVY_VERSION}_checksums.txt" \
      | grep " ${trivy_archive}\$" | sha256sum -c - \
    && tar -xzf "${trivy_archive}" -C /usr/local/bin trivy \
    && rm "${trivy_archive}"
ENV PATH="/opt/node/bin:${PATH}"
COPY --from=act-runner /usr/local/bin/act_runner /usr/local/bin/act_runner
COPY --from=ecr-login /out/docker-credential-ecr-login /usr/local/bin/docker-credential-ecr-login
COPY --from=ecr-login /out/crane /usr/local/bin/crane
COPY entrypoint.sh config.yaml /etc/act_runner/
USER 10001
ENTRYPOINT ["/etc/act_runner/entrypoint.sh"]
