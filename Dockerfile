# The ACE chess tutor as one image: the backend, the built page, the policy bundle and Stockfish (ADR 20).
#
#   docker build -t ace .
#   docker run --rm -p 127.0.0.1:8000:8000 -v ace-data:/data ace
#
# Four stages. Only the last is the image; Node, npm, uv, OPA, the policies' sources and the tests are left behind.
# Both base images are named by digest, and OPA is checked against its published sha256 (docker/fetch_opa.py).
# Stockfish is Debian's package: its version is whatever Debian's archive holds for the base image's release.
#
# No key is in the image, and none is read while it is built. The build context is what .dockerignore lets through.

ARG NODE=node:24-trixie-slim@sha256:dba4ec110a0d6a2f5c030319586a231e634325e344b80577e25f9cbf303aa6f7
ARG PYTHON=python:3.13-slim-trixie@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7


# 1. The page.
FROM ${NODE} AS page
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build


# 2. The backend and its libraries, in a virtual environment at the path it will run from.
FROM ${PYTHON} AS backend
ARG UV_VERSION=0.9.5
ENV UV_LINK_MODE=copy \
    UV_COMPILE_BYTECODE=1 \
    UV_PYTHON_DOWNLOADS=never \
    UV_NO_CACHE=1
RUN pip install --no-cache-dir --quiet --root-user-action=ignore "uv==${UV_VERSION}"
WORKDIR /app/backend
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY backend/ace ./ace
RUN uv sync --frozen --no-dev


# 3. The policy bundle. `ace-policies` runs the policies' own tests before it compiles them (ADR 5).
FROM backend AS policies
ARG TARGETARCH
ARG OPA_VERSION=1.10.1
ARG OPA_SHA256_AMD64=43b1efa7e81425456dbb8d82c0256b6dbe69c934e5c4a1cb71dc65715ac4b35d
ARG OPA_SHA256_ARM64=3b77a28ec99dcf7d98ec014ab4773bd1f9ad0340faee7b8ae811cbb8baa9f5bf
COPY docker/fetch_opa.py /tmp/fetch_opa.py
RUN OPA_SHA256_AMD64=${OPA_SHA256_AMD64} OPA_SHA256_ARM64=${OPA_SHA256_ARM64} \
    python -I /tmp/fetch_opa.py "${OPA_VERSION}" "${TARGETARCH}" /usr/local/bin/opa
COPY policies /app/policies
RUN /app/backend/.venv/bin/ace-policies


# 4. What runs.
FROM ${PYTHON} AS run
RUN apt-get update -qq \
    && apt-get install -y -qq --no-install-recommends stockfish \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --system --uid 10001 --no-create-home --shell /usr/sbin/nologin ace \
    && mkdir /data \
    && chown ace:ace /data
# The folders keep the tree's layout, because the backend finds the page and the bundle by their place beside it.
COPY --from=backend /app/backend /app/backend
COPY --from=policies /app/build/bundle.tar.gz /app/build/bundle.tar.gz
COPY --from=page /app/frontend/dist /app/frontend/dist
COPY LICENSE /app/LICENSE
COPY docker/healthcheck.py /app/docker/healthcheck.py

# ACE_HOST: a published port can reach only a program that listens on every address of the container. Who can
# reach the container is decided by how its port is published; publish it on 127.0.0.1.
ENV ACE_HOST=0.0.0.0 \
    ACE_PORT=8000 \
    ACE_IN_CONTAINER=1 \
    ACE_DATA_DIR=/data \
    ACE_STOCKFISH=/usr/games/stockfish \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH=/app/backend/.venv/bin:$PATH

USER 10001:10001
WORKDIR /app
VOLUME /data
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --start-interval=2s --retries=3 \
    CMD ["python", "-I", "/app/docker/healthcheck.py"]
# The backend is the first process, so `docker stop` reaches it and it lets its log readers go (ADR 18).
ENTRYPOINT ["ace"]

ARG VERSION=0.0.0
ARG REVISION=unknown
# The page of a hosted copy links to the source at this commit (ADR 21).
ENV ACE_REVISION=${REVISION}
LABEL org.opencontainers.image.title="ACE chess tutor" \
      org.opencontainers.image.description="Assess, Calculate, Evaluate: a chess tutor with facts from Stockfish and commentary from a model you choose" \
      org.opencontainers.image.licenses="GPL-3.0-or-later" \
      org.opencontainers.image.source="https://github.com/scottcochran/chess-ace" \
      org.opencontainers.image.url="https://github.com/scottcochran/chess-ace/tree/${REVISION}" \
      org.opencontainers.image.revision="${REVISION}" \
      org.opencontainers.image.version="${VERSION}" \
      ace.stockfish.licence="GPL-3.0" \
      ace.stockfish.source="https://sources.debian.org/src/stockfish/"
