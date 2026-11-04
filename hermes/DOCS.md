# Hermes Agent add-on

Runs [Hermes Agent](https://hermes-agent.nousresearch.com/docs/) (Nous Research) as a
Home Assistant add-on: the **gateway daemon** plus the **web dashboard** (in the HA
sidebar via Ingress). All state lives in the add-on's `/data` volume, so it's captured
by Home Assistant backups.

Hermes needs no GPU and runs no local LLM — it calls an external model provider you log
into once (see "Choosing a model provider").

## Configuration

| Option | Required | Purpose |
| --- | --- | --- |
| `api_server_key` | For HA Assist / API | Bearer token clients must send to use the OpenAI-compatible API on `8642`. **Must be a strong random secret** (`openssl rand -hex 32`) — weak/placeholder values are rejected and the API refuses to start. Empty → that API stays **disabled** (the dashboard still works). |
| `extra_env` | No | List of `KEY=VALUE` strings written into Hermes' `.env`. Use for API-key providers (e.g. `OPENROUTER_API_KEY=...`) or settings like `HERMES_PROFILE=default`. |

After changing options, **Restart** the add-on — they're re-applied to `.env` on boot.

## Access to the Home Assistant config directory

The HA config directory is mounted **read-only** at `/homeassistant` inside the
add-on, so the agent can inspect your HA setup when you ask it to:

- logs: `/homeassistant/home-assistant.log` (and `.log.1`, `.log.fault`)
- config: `/homeassistant/configuration.yaml`, `automations.yaml`, etc.

Just tell Hermes where to look, e.g. *"check /homeassistant/home-assistant.log
for errors from the last hour"*.

Notes:

- Supervisor mounts this unconditionally (`map` in `config.yaml` is static and
  can't be toggled from the add-on Configuration page). It is read-only, so the
  agent cannot modify HA config.
- **`secrets.yaml` is readable** through this mount. The dashboard sits behind
  HA login and the API behind `api_server_key`, so this is visible only to
  people who can already use the agent — but anything the agent reads may also
  be sent to your model provider. Keep that in mind before pointing it at
  secrets.
- If you deliberately want the agent to *edit* HA config, change
  `read_only: true` to `false` in `config.yaml` and Rebuild — not recommended
  as a default.

## First run

1. Install, set `api_server_key` (optional), **Start**.
2. **Log** tab → wait for a clean gateway start.
3. Open the **Hermes** sidebar panel (the Ingress dashboard).
4. Log into a model provider (next section) — required before Hermes can answer.

## Choosing a model provider

Pick whichever you want Hermes to use as its brain:

- **API-key providers** (OpenAI `sk-...`, Anthropic, OpenRouter): add the key via
  `extra_env`, e.g. `OPENROUTER_API_KEY=sk-or-...`, then Restart. Non-interactive.
- **Subscription / OAuth providers** (OpenAI **Codex / "Sign in with ChatGPT"**, Nous
  Portal, Claude Max): a one-time device-code login, below.

### One-time OAuth login (e.g. Codex / ChatGPT)

Easiest: open the **Hermes** sidebar panel (Ingress dashboard) and use its built-in
"add provider / login" flow for `openai-codex`.

CLI fallback — install the **Advanced SSH & Web Terminal** add-on, then run on the host:

```sh
# container name is addon_<repo-slug>_hermes — confirm with: docker ps | grep hermes
docker exec -it $(docker ps --format '{{.Names}}' | grep hermes) \
  hermes auth add openai-codex --type oauth --no-browser
```

Codex uses a **device-code** flow: it prints a verification URL and a code — open the
URL in any browser, enter the code, authorize. (`--no-browser` just stops it trying to
launch a browser inside the container.) The credential is saved under `HERMES_HOME`
(`/data`), so it **persists across restarts, updates, and HA backups**. Then pick the
default model:

```sh
docker exec -it $(docker ps --format '{{.Names}}' | grep hermes) hermes model
```

Verify with `hermes auth status` / `hermes auth list`, then **Restart** the add-on and
confirm it's still logged in.

> Note: `hermes login` was removed in newer Hermes releases — use `hermes auth` /
> `hermes model` as above.

## Using Hermes as Home Assistant's Assist brain

Once `api_server_key` is set and Hermes has a model:

1. From the SSH add-on, sanity-check the API:
   ```sh
   curl -H "Authorization: Bearer <api_server_key>" http://localhost:8642/v1/models
   ```
2. In HA, install the HACS integration **Extended OpenAI Conversation** (the built-in
   "OpenAI Conversation" is locked to api.openai.com).
3. Configure it with:
   - **Base URL:** `http://<HA-host-IP>:8642/v1` (or `http://homeassistant.local:8642/v1`)
   - **API key:** your `api_server_key`
   - **Model:** the model from `/v1/models`
4. **Settings → Voice assistants → Assist pipeline → Conversation agent =** Extended
   OpenAI Conversation. Keep **"prefer handling commands locally"** ON so fast local
   intents (lights, etc.) don't round-trip through the agent.

Note: requests to `8642` run through the **full Hermes agent** (memory/skills/tools) —
richer answers, but slower/pricier than a plain model call. That's why local intents
should stay local.

## Updating / pinning

The Dockerfile is pinned to a concrete release (tag **and** digest), currently
`nousresearch/hermes-agent:v0.22.7@sha256:...`. Upstream now uses semantic versions;
older releases used CalVer (`vYYYY.M.D`). **Do not pin to `latest`, `stable`, or
`main`** — they are rolling tags that
change without notice, which makes builds non-reproducible and the add-on's version
number meaningless.

To move to a newer Hermes:

1. Pick a tag from <https://hub.docker.com/r/nousresearch/hermes-agent/tags> and note
   its digest (the tag page shows it, or `docker buildx imagetools inspect <tag>`).
2. Edit `hermes/Dockerfile` → `FROM nousresearch/hermes-agent:<release-tag>@sha256:<digest>`.
3. Set `version` in `hermes/config.yaml` and `io.hass.version` in the Dockerfile to
   the upstream release date as `YYYY.M.D`, and add a `CHANGELOG.md` entry recording
   the upstream tag. Keep the add-on version increasing: switching to `0.x.y`
   would look like a downgrade to HA. For add-on-only changes without an image
   bump, append a 4th segment, e.g.
   `2026.6.5.1` (a `-N` suffix is treated as a pre-release and won't trigger an update).
4. Push to the repo → HA shows an **Update** button that rebuilds against the new image.

The dashboard binds to `127.0.0.1:9119`; nginx on the Ingress port is its only
entry point. nginx translates the Ingress path and presents loopback Host/Origin
headers for Hermes' HTTP and WebSocket checks. HA login supplies authentication.
Leave `dashboard.public_url` and `HERMES_DASHBOARD_PUBLIC_URL` unset for this setup:
an external public URL enables Hermes' separate dashboard authentication gate.

## Troubleshooting

- **Dashboard refuses to start with "no auth providers registered".** Current
  Hermes ignores `HERMES_DASHBOARD_INSECURE`. Since add-on `2026.11.3`, the dashboard
  binds to loopback behind the HA Ingress proxy. Update the add-on and remove any
  `HERMES_DASHBOARD_HOST` override in `extra_env`. Leave `dashboard.public_url` and
  `HERMES_DASHBOARD_PUBLIC_URL` unset unless configuring separate Hermes authentication.
- **Dashboard assets 404 under Ingress (panel blank, CSS/JS fail to load).**
  Fixed since `2026.6.5.2`: a small bundled nginx translates HA's `X-Ingress-Path`
  header into the `X-Forwarded-Prefix` Hermes uses to serve its SPA under the
  Ingress subpath. If assets still 404, you're on an older build — Rebuild the
  add-on. The dashboard is loopback-only; publishing port 9119 does not expose it.
- **Need to hand-edit a config file.** `vim-tiny` is bundled — from the SSH
  add-on: `docker exec -it $(docker ps --format '{{.Names}}' | grep hermes) vi /data/.env`.
- **Add-on won't start with an AppArmor / permission error.** The image does
  `usermod`/`chown` at boot. If a default-profile denial blocks it, add
  `apparmor: false` to `config.yaml` and Rebuild.
- **API on 8642 unreachable from HA.** Confirm `api_server_key` is set (empty disables
  the API), the add-on is running, and you're using the **host IP**, not `localhost`
  (HA Core is a separate container).
- **`/data/options.json` not applied.** Options are written to `.env` only on
  (re)start — Restart after editing Configuration.

## What this add-on does and doesn't do

- **Does:** package the official image, persist state to `/data`, expose the dashboard
  via Ingress (with a bundled nginx that adapts it to the Ingress subpath), turn
  add-on options into Hermes `.env` settings, and mount the HA config dir read-only
  at `/homeassistant` for log/config inspection.
- **Doesn't:** fork or rebuild Hermes, manage your provider login (one-time, by you),
  or give the agent control of HA entities (that's a separate Assist/function-calling
  choice you can make later).
