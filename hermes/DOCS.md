# Hermes Agent add-on

The gateway serves the Hermes Webapp in a separate browser tab. Home Assistant
manages the app lifecycle and backs up the Hermes home under `/data`.

## Optional Hermit over LAN or WireGuard

Disabled by default. Requires the working HTTPS Webapp, `api_server_key`, and the
[Hermit plugin](https://github.com/ellingtonsp/hermit-bridge) installed and enabled
in `/data/plugins/hermit` (tested with 0.75.19). No Tailscale or systemd setup.
Only pair devices you trust with access to all configured bots.

1. Point a private DNS name covered by the Webapp certificate at the HA host's
   LAN IPv4 address. Use the same DNS on WireGuard and route that LAN address.
   Remove conflicting public AAAA answers from the private DNS view.
2. Set `hermit_url` to e.g. `https://hermit.example.org:8444`. In Network map
   `8444/tcp` to `8444` and restart. Leave 8650/8651 internal. Do not expose
   8444 or the existing API to the internet. Firewall to trusted LAN/VPN clients;
   Nginx accepts only RFC1918 IPv4 sources, which can include a NAT gateway.
3. Check `https://hermit.example.org:8444/app/health` from the phone. Expect
   `{"status":"ok"}`. In a private terminal inside the add-on run `hermit-pair`.
   Enter the address and single-use code in Hermit within ten minutes. Never
   paste the code or API key in chat. Re-run the command for a new code.
4. To disable, clear `hermit_url`, remove the mapping and restart. Pairing
   state persists in `/data/app-bridge`; disabling does not revoke devices.
   The plugin uses `~/.hermes`; a compatibility link to `/data` is retained.

## First run and migration from Ingress

1. Back up the app before upgrading. Update the existing installation to keep
   sessions, models, provider credentials, memories and Assist settings.
   Restore the app and its backup together if you need to roll back.
2. Point a private DNS name at the HA host. Use a dedicated hostname covered
   by a trusted certificate. Make sure LAN and VPN clients can resolve it.
   Keep the ports private.
3. In **Configuration**, set the URL and a strong, unique password. Check
   the certificate filenames and host port. Save and restart.
4. Visit the configured URL directly. **Open Web UI** starts at the HA hostname
   on the mapped HTTPS port and redirects to the configured URL. This shortcut
   requires the certificate to cover the HA hostname too. If you use an IP or
   another name for HA, bookmark the Webapp URL instead.
5. Sign in with the Hermes account. Verify an existing session, a new chat and
   any Assist integration. HA accounts no longer control access.

## Configuration

| Option | Purpose |
| --- | --- |
| `webapp_url` | HTTPS origin such as `https://chat.example.org:9120`. Match the host port mapped to 8443. Omit paths. Use a non-loopback DNS name. |
| `webapp_username` | Shared Hermes account, default `admin`. |
| `webapp_password` | Blank password or URL disables the Webapp. The optional API runs independently. |
| `certfile`, `keyfile` | Filenames in HA's shared SSL directory, default `fullchain.pem` and `privkey.pem`. |
| `api_server_key` | Bearer token clients must send to use the OpenAI-compatible API on `8642`. **Must be a strong random secret** (`openssl rand -hex 32`) — weak/placeholder values are rejected and the API refuses to start. Leave empty to keep the gateway API on loopback inside the container. |
| `extra_env` | List of `KEY=VALUE` strings written into Hermes' `.env`. Use for API-key providers (e.g. `OPENROUTER_API_KEY=...`) or settings like `HERMES_PROFILE=default`. |

Restart after changing options. At boot the app manages the Webapp listener,
public URL and basic login in `config.yaml`, and the API settings in `.env`.
Avoid competing environment overrides. The Webapp password is hashed in Hermes
configuration. HA stores the supplied password in app options. Protect backups.

nginx terminates TLS on container port 8443 and proxies to the gateway on
loopback port 9120. It checks the certificate and key contents every minute,
validates changes and gracefully reloads. HA manages issuance and renewal.
The read-only `/ssl` mount includes sensitive private keys. Restrict key file
permissions to root where possible. Read-only mounts still allow reads by
processes with filesystem permission. Only give trusted people access to
Hermes, which can run commands and read files in the container.

## Access to the Home Assistant config directory

The HA config directory is mounted **read-only** at `/homeassistant` inside the
add-on, so the agent can inspect your HA setup when you ask it to:

- logs: `/homeassistant/home-assistant.log` (and `.log.1`, `.log.fault`)
- config: `/homeassistant/configuration.yaml`, `automations.yaml`, etc.

Just tell Hermes where to look, e.g. *"check /homeassistant/home-assistant.log
for errors from the last hour"*.

This includes `secrets.yaml`. Data the agent reads may be sent to a model provider.

## Choosing a model provider

Pick whichever you want Hermes to use as its brain:

- **API-key providers** (OpenAI `sk-...`, Anthropic, OpenRouter): add the key via
  `extra_env`, e.g. `OPENROUTER_API_KEY=sk-or-...`, then Restart. Non-interactive.
- **Subscription / OAuth providers** (OpenAI **Codex / "Sign in with ChatGPT"**, Nous
  Portal, Claude Max): a one-time device-code login, below.

### One-time OAuth login (e.g. Codex / ChatGPT)

Open the Webapp and connect your model provider, or use the CLI below.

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
`nousresearch/hermes-agent:v1.0.3@sha256:...`. Upstream now uses semantic versions;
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
   the upstream tag. Keep the add-on version increasing: switching to `1.x.y`
   would look like a downgrade to HA. For add-on-only changes without an image
   bump, append a 4th segment, e.g.
   `2026.6.5.1` (a `-N` suffix is treated as a pre-release and won't trigger an update).
4. Push to the repo → HA shows an **Update** button that rebuilds against the new image.

## Troubleshooting

- **Connection refused** — confirm both URL and password are set, port 8443
  is mapped, and the logs show no certificate or file permission errors.
- **Certificate warning** — check DNS, the hostname and the chain served by
  nginx. Use the configured URL directly. Never bypass warnings for a real login.
- **Login fails** — check username, password and gateway logs. Remove conflicting
  `HERMES_DASHBOARD_BASIC_AUTH_*` environment entries and restart.
- **Assist cannot reach the API** — check the key and port mapping. Use the
  HA host IP from other containers. Port 8642 uses plain HTTP, so restrict it
  to trusted clients.
