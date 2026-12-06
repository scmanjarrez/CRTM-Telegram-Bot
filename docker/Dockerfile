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
# webapp stage: compila la web app Vue/Vite con pnpm
# ==========================================
FROM node:22-slim AS webapp

WORKDIR /webapp

RUN corepack enable

# Primero solo manifiestos para cachear la instalación de dependencias
COPY webapp/package.json webapp/pnpm-lock.yaml ./

RUN --mount=type=cache,target=/root/.local/share/pnpm/store \
    pnpm install --frozen-lockfile

COPY webapp/ ./

RUN pnpm build

# ==========================================
# final stage: solo Python slim + venv + webapp compilada, sin uv ni código fuente
# ==========================================
FROM base AS final

COPY --from=project /opt/venv /opt/venv

# static-dir por defecto es webapp/dist, relativo al cwd (/app)
COPY --from=webapp --chown=nonroot:nonroot /webapp/dist /app/webapp/dist

EXPOSE 8080

# Healthcheck contra el puerto por defecto (8080). Si se cambia el puerto del
# webhook/web server, este healthcheck fallará y debe ajustarse.
# No hay curl en la imagen slim, por eso se usa python.
HEALTHCHECK --interval=30s --timeout=5s --start-period=60s CMD ["python","-c","import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8080/healthz', timeout=4).status == 200 else 1)"]

USER nonroot

ENTRYPOINT ["crtm-bot"]
