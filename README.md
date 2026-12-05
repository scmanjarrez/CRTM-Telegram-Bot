# CRTM Telegram Bot

Source code of [@crtmadrid_bot](https://t.me/crtmadrid_bot).

Madrid public transport (metro, bus EMT/interurban, Cercanías, BiciMAD) and weather bot.

## Requirements

- Python >= 3.12 and [uv](https://docs.astral.sh/uv/) (local run).
- Docker with Compose and BuildKit (container run).
- The private `src/crtm_bot/apis` git submodule must be initialised:

```bash
git submodule update --init
```

## Configuration

```bash
cp config/config.toml.template config/config.toml
```

Fill in the values. Sections:

- `[bot-settings]`: polling or webhook (`use-webhooks`, `webhook-url`, `webhook-listen`, `webhook-port`), timezone, daily update.
- `[telegram-settings]`: token from @BotFather, `admin-ids`.
- `[api-settings]`: API credentials, `metro-api-certificate` (path to the `.pem` file).
- `[paths-settings]`: `data-dir` (default `data`).

Notes:

- Paths are relative to the working directory.
- `config/config.toml` and `config/*.pem` are git-ignored. Never commit secrets.

## Run locally

From the repository root:

```bash
uv sync
uv run crtm-bot
```

## Run with Docker

- Image: multi-stage build. uv is only used in the build stages. The final image is python slim with a non-editable venv, runs as a non-root user, and contains no source code. Built from `docker/Dockerfile`.
- Compose file: `docker/docker-compose.yaml`. The Compose project name is fixed to `crtm-bot`.
- Create `docker/.env` (git-ignored) with:
  - `CRTM_BOT_HOST` (required): Traefik host.
  - `CRTM_UID` / `CRTM_GID` (default `1001`): must match the host owner of `config/` and `data/`. Check with `id -u` and `stat -c %u data`.
- In `config/config.toml`, for containers:

  ```toml
  webhook-listen = "0.0.0.0"
  webhook-port = 80
  metro-api-certificate = "config/<file>.pem"
  data-dir = "data"
  ```

- Volumes:
  - `config/` mounted at `/app/config` (read-only).
  - `data/` mounted at `/app/data` (read-write).
  - The root filesystem is read-only.
- The external Docker network `traefik-routing` must exist.

Commands:

```bash
docker compose -f docker/docker-compose.yaml up -d --build
docker compose -f docker/docker-compose.yaml logs -f
```

## License

MIT. Copyright (c) 2022-2025 scmanjarrez. See [LICENSE](LICENSE).
