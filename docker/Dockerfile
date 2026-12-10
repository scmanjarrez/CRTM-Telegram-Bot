ARG PYTHON_VERSION=3.12
ARG UV_VERSION=0.13.13

# ==========================================
# Base stage: Python slim, common env, unprivileged user
# ==========================================
FROM python:${PYTHON_VERSION}-slim AS base

ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_PYTHON=/usr/local/bin/python \
    UV_PYTHON_DOWNLOADS=0 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_FROZEN=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH"

WORKDIR /app

RUN groupadd --system --gid 999 nonroot && \
    useradd --system --gid 999 --uid 999 --create-home nonroot

# ==========================================
# uv-bin stage: source of the uv binary (version pinned by global ARG)
# ==========================================
FROM ghcr.io/astral-sh/uv:${UV_VERSION} AS uv-bin

# ==========================================
# uv-base stage: adds uv (does not reach the final image)
# ==========================================
FROM base AS uv-base

COPY --from=uv-bin /uv /bin/uv

# ==========================================
# deps stage: installs only PyPI dependencies
# ==========================================
FROM uv-base AS deps

RUN --mount=type=cache,target=/root/.cache/uv,sharing=locked \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --no-install-project --no-dev

# ==========================================
# project stage: installs the non-editable package into site-packages
# ==========================================
FROM deps AS project

RUN --mount=type=cache,target=/root/.cache/uv,sharing=locked \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    --mount=type=bind,source=src,target=src \
    uv sync --no-dev --no-editable

# ==========================================
# final stage: only Python slim + venv, no uv or source code
# ==========================================
FROM base AS final

COPY --from=project /opt/venv /opt/venv

EXPOSE 8080

# Healthcheck against the default port (8080). If the webhook/web server port
# is changed, this healthcheck will fail and must be adjusted.
# There is no curl in the slim image, so python is used instead.
HEALTHCHECK --interval=30s --timeout=5s --start-period=60s CMD ["python","-c","import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8080/healthz', timeout=4).status == 200 else 1)"]

USER nonroot

ENTRYPOINT ["crtm-bot"]
