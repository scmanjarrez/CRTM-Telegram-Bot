ARG PYTHON_VERSION=3.12
ARG UV_VERSION=0.13.13

# ==========================================
# Base stage: Python slim, env comunes, usuario sin privilegios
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
# uv-bin stage: fuente del binario uv (versión fijada por ARG global)
# ==========================================
FROM ghcr.io/astral-sh/uv:${UV_VERSION} AS uv-bin

# ==========================================
# uv-base stage: añade uv (no llega a la imagen final)
# ==========================================
FROM base AS uv-base

COPY --from=uv-bin /uv /bin/uv

# ==========================================
# deps stage: instala solo dependencias de PyPI
# ==========================================
FROM uv-base AS deps

RUN --mount=type=cache,target=/root/.cache/uv,sharing=locked \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --no-install-project --no-dev

# ==========================================
# project stage: instala el paquete no editable en site-packages
# ==========================================
FROM deps AS project

RUN --mount=type=cache,target=/root/.cache/uv,sharing=locked \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    --mount=type=bind,source=src,target=src \
    uv sync --no-dev --no-editable

# ==========================================
# final stage: solo Python slim + venv, sin uv ni código fuente
# ==========================================
FROM base AS final

COPY --from=project /opt/venv /opt/venv

USER nonroot

ENTRYPOINT ["crtm-bot"]
