# CRTM Telegram Bot

Source code of [@crtmadrid_bot](https://t.me/crtmadrid_bot).

Madrid public transport (metro, bus EMT/interurban, Cercanías, BiciMAD) and weather bot.

## Requirements

- Python >= 3.12 and [uv](https://docs.astral.sh/uv/) (local run).
- Docker with Compose and BuildKit (container run).
- Node.js >= 22 and [pnpm](https://pnpm.io/) (only to develop or build the web app; the Docker build handles it on its own).
- The private `src/crtm_bot/apis` git submodule must be initialised:

```bash
git submodule update --init
```

## Configuration

```bash
cp config/config.toml.template config/config.toml
```

Fill in the values. Sections:

- `[bot-settings]`: polling or webhook (`use-webhooks`, `webhook-url`), timezone, daily update, `catalog-ttl-days`.
- `[telegram-settings]`: token from @BotFather, `admin-ids`.
- `[api-settings]`: API credentials, `metro-api-certificate` (path to the `.pem` file).
- `[paths-settings]`: `data-dir` (default `data`).
- `[plans-settings]` (optional): `ttl-days` and the list of `[[plans-settings.plans]]` (`name`, `url`) served by `/planos`.
- `[webapp-settings]`: Mini App options.
  - `url`: public HTTPS URL ending in `/app/`, used by the chat menu button.
  - `static-dir`: directory with the compiled web app.
  - `init-data-max-age`: maximum age (seconds) accepted for Telegram `initData`.
  - `arrivals-ttl-seconds`: cache lifetime for arrival times.
- `webhook-listen` / `webhook-port` configure the single HTTP server. It serves the webhook, `/api`, `/app` and `/healthz`, also when running in polling mode.

Notes:

- Paths are relative to the working directory.
- Persistent cache: transport catalogs are refreshed every 7 days (`catalog-ttl-days`) and plans every 30 days (`[plans-settings] ttl-days`).
- `config/config.toml` and `config/*.pem` are git-ignored. Never commit secrets.

## Run locally

From the repository root:

```bash
uv sync
uv run crtm-bot
```

Force a download of catalogs and plans, ignoring cache expiry:

```bash
uv run crtm-bot --force-download
```

## Commands

- `/cerca`, `/linea`, `/planos`, `/tarifas`: nearby stops, line lookup, plans and fares.
- `/actualizar [datos|planos]`: admin only. Refreshes the catalogs (`datos`) or the plans (`planos`); without arguments it refreshes both. Not listed in the Telegram command menu.

## Mini App

- The Mini App is the web interface that replaces `/menu`. Open it with the chat menu button, or from `/start`, `/ayuda` and the stops.
- BotFather: `/setdomain` is not needed for the menu button. The URL must be a public HTTPS URL (`[webapp-settings] url`).
- Build:

  ```bash
  pnpm -C webapp install && pnpm -C webapp build
  ```

- Location privacy: the location is sent with a POST request and is not logged or stored.
- Outside Telegram (no init data), the app shows an «Open it from Telegram» screen with a link to the bot. The build reads `VITE_BOT_USERNAME` for that link.
- Security: static files under `/app/` are public, but the whole `/api` requires `Authorization: tma <initData>`, signed with the bot token (HMAC), not older than `init-data-max-age`, and the user must have sent `/start`.

### Local development (no Telegram needed)

1. Once: register the user and write the init data file:

   ```bash
   uv run python scripts/sign_init_data.py --register --write-env
   ```

   It uses the first `admin-ids` entry, or `--user-id <id>`. It registers the user as if they had sent `/start` and writes `webapp/.env.local`. Init data expires after `[webapp-settings] init-data-max-age` (24 h by default): repeat the command when the app shows 401.

2. Terminal 1: start the HTTP server only (API and compiled app):

   ```bash
   uv run crtm-bot --dev
   ```

   It listens on `webhook-listen:webhook-port` (8080 by default). It does not connect to Telegram, does not change commands or the menu button, and needs no public URL or HTTPS. Plans (`planos`) cannot be sent to the chat in this mode.

3. Terminal 2: install the dependencies (first time only) and start the Vite dev server:

   ```bash
   pnpm -C webapp install
   pnpm -C webapp dev
   ```

   Open http://localhost:5173/app/ in the browser. Hot reload is enabled and `/api` is proxied to `127.0.0.1:8080`. If you changed the port, edit `server.proxy` in `webapp/vite.config.ts`.

4. Notes: users who have not sent `/start` get `403 not_started`; the development app uses the user from step 1. The location in «Cerca» uses the browser geolocation.

### Test inside Telegram (tunnel)

1. Open an HTTPS tunnel to the Vite port (5173), e.g. `cloudflared tunnel --url http://localhost:5173` (or ngrok or similar). Copy the public URL `https://<something>.trycloudflare.com`.
2. In `config/config.toml`, set `[webapp-settings] url = "https://<something>.trycloudflare.com/app/"` (must be HTTPS and end in `/app/`). The same URL is used for the chat menu button, `/start`, `/ayuda` and the stops. `webapp/vite.config.ts` reads it to allow that host in Vite (`server.allowedHosts`), so nothing else needs to change. trycloudflare URLs change on every start: when the tunnel changes URL, update the value and restart `pnpm dev:tunnel`.
3. Start the bot WITHOUT `--dev` (real Telegram is needed): `uv run crtm-bot`. Warning: this changes the bot commands and the menu button configured in `config.toml`; use a test bot if you do not want to touch the production one.
4. Start Vite in tunnel mode: `pnpm -C webapp dev:tunnel` (enables HMR over wss/443). Vite proxies `/api` to `127.0.0.1:8080`.
5. Open the bot in Telegram, send `/start`, and tap the «Abrir app» menu button. Inside Telegram `VITE_MOCK_INIT_DATA` is ignored and the real init data is used.

Note: if the button does not appear after changing `url`, restart the bot (it is published in `post_init`).

## Maintenance

- Fares: review `src/crtm_bot/resources/fares.toml` every year. Fares usually change in January.

### Migrate an old database

`scripts/migrate_db.py` converts the legacy `crtm.db` of the pre-refactor bot (users, transports and favorites) to the new schema:

```bash
uv run python scripts/migrate_db.py <old.db> <new.db>
```

- The old database is opened read-only and is never modified.
- The new database must not exist: the script creates it with the current schema and refuses to overwrite an existing file. If the migration fails, the partially created file is removed.
- Users or transports referenced by favorites but missing from their tables are added implicitly. The script checks the row counts before committing.
- To use the result, stop the bot, move the new file to `data/crtm.db`, and start the bot again.
- This is a one-off converter, not an incremental migration tool. Run it once against a legacy database.

## Run with Docker

- Two images:
  - Bot: `docker/Dockerfile`. Multi-stage build; the final image is python slim with a non-editable venv, runs as a non-root user, and contains no source code. It does not include the web app and has no Node stage.
  - Frontend: `docker/Dockerfile.frontend`. A Node/pnpm stage compiles the web app; the final stage is `caddy:2-alpine`, which serves `/app/`, proxies `/api` and the webhook to the bot according to `docker/Caddyfile` (compression and immutable cache for hashed assets). `/healthz` is not exposed.
- Compose file: `docker/docker-compose.yaml`. The Compose project name is fixed to `crtm-bot`. Services: `crtm-bot` and `frontend`.
- The container runs as uid/gid 1000:1000 (set in `docker/docker-compose.yaml`); it must own `config/` and `data/` on the host, otherwise edit `user:` there.
- In `config/config.toml`, for containers:

  ```toml
  webhook-listen = "0.0.0.0"
  webhook-port = 8080
  webhook-secret-token = "<random string>"   # recommended
  metro-api-certificate = "config/<file>.pem"
  data-dir = "data"
  ```

- Volumes:
  - `config/` mounted at `/app/config` (read-only).
  - `data/` mounted at `/app/data` (read-write).
  - The root filesystem is read-only.
- TLS and routing: the `frontend` service listens on port 80 without TLS. Put a reverse proxy that terminates TLS in front of it and route to service `frontend`, port 80 (the compose file publishes no ports and attaches no external network; add them in your own override file).
- Healthcheck: the bot image checks `/healthz` on port 8080 internally (`webhook-port`). Caddy does not expose it.

Commands:

```bash
docker compose -f docker/docker-compose.yaml up -d --build
docker compose -f docker/docker-compose.yaml logs -f
```

Build variable `VITE_BOT_USERNAME` (bot name without `@`) is used by the «Open in Telegram» button in the web app. Without it, the screen is shown without the button:

```bash
VITE_BOT_USERNAME=mi_bot docker compose -f docker/docker-compose.yaml up -d --build
```

Force a one-off download of catalogs and plans:

```bash
docker compose -f docker/docker-compose.yaml run --rm crtm-bot --force-download
```

Or set `command: ["--force-download"]` in the Compose service for a single run.

## License

MIT. Copyright (c) 2022-2026 scmanjarrez. See [LICENSE](LICENSE).
