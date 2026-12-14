# Changelog

## 2026.12.12.2

- Optional Hermit bridge with private HTTPS, s6 supervision and interactive pairing.

## 2026.12.12.1

- **Breaking change** — replace the Ingress sidebar with the Hermes v1.0.3
  Webapp. Back up before updating. Set `webapp_url`, `webapp_password` and
  check the certificate files in `/ssl`, then restart. See [setup](DOCS.md).
- Expose HTTPS on host port 9120 by default and reload renewed certificates.
  Keep the existing Hermes home and optional Assist API on 8642.

## 2026.12.12

- Upgrade Hermes Agent from `v0.22.7` to [`v1.0.3`](https://github.com/NousResearch/hermes-agent/releases/tag/v1.0.3)
  for amd64 and aarch64. Back up the app before updating.
- Open the sidebar through a one-use Hermes ticket. Only Supervisor can
  access the Ingress proxy. Reopen the panel after restarting the app.
- Keep existing `/data`, provider settings and the optional Assist API.
  Clearing the API key resets the gateway listener to loopback.
  Dashboard chat now uses the profile gateway by default. Review the
  [v1 upgrade notes](https://github.com/NousResearch/hermes-agent/releases/tag/v1.0.0)
  if you use custom webhooks or messaging plugins.

## 2026.11.3

- Update Hermes Agent from `v2026.6.5` to `v0.22.7` (released November 3,
  2026), pinned to its multi-architecture image digest for amd64 and aarch64.
- Bind the dashboard to loopback and normalize proxy headers for HTTP and
  WebSockets behind HA Ingress. Current Hermes no longer honors
  `HERMES_DASHBOARD_INSECURE`; HA login remains the authentication layer.
- Keep add-on versions based on upstream release dates so Home Assistant
  recognizes upgrades from the previous CalVer versions.

## 2026.6.5.3

- Mount the Home Assistant config directory **read-only** at `/homeassistant`
  (`map: homeassistant_config`), so the agent can read `home-assistant.log`,
  `configuration.yaml`, automations, etc. Read-only by design; see DOCS.md
  ("Access to the Home Assistant config directory") for the `secrets.yaml`
  caveat and how to opt into read-write.

## 2026.6.5.2

- Fix: dashboard assets 404'd under HA Ingress — the SPA loaded but its CSS/JS
  under `/assets/...` resolved to the HA host root instead of the Ingress
  subpath. Added a small bundled **nginx** reverse proxy that translates HA's
  `X-Ingress-Path` header into the `X-Forwarded-Prefix` header Hermes reads to
  re-anchor the SPA (rewrites asset URLs and sets the runtime base path).
  Ingress now points at nginx (`ingress_port: 8099`); Hermes stays internal on
  9119. The chat/PTY tabs keep working because the `0.0.0.0` bind leaves the
  dashboard's WebSocket peer gate open.
- Added `vim-tiny` to the image for hand-editing config via `docker exec`.

## 2026.6.5.1

- Fix: dashboard refused to start under HA Ingress ("Refusing to bind dashboard to
  0.0.0.0 ... no auth providers registered"). Set `HERMES_DASHBOARD_INSECURE=1` so it
  binds for Ingress — HA Ingress is the auth layer (HA login) and 9119 is not published
  to the host.

## 2026.6.5

- Initial release: Hermes Agent **gateway + dashboard** as a Home Assistant add-on.
- Wraps the official multi-arch `nousresearch/hermes-agent` image (amd64 / aarch64),
  pinned to `v2026.6.5` by tag + digest for reproducible builds.
- State persisted under `/data` via `HERMES_HOME` — included in HA backups
  (config, `.env`, provider credentials / OAuth tokens, profiles, sessions, skills).
- Dashboard exposed via **Ingress** (9119).
- OpenAI-compatible API on **8642**, enabled when `api_server_key` is set.
- `extra_env` option for arbitrary `KEY=VALUE` passthroughs into Hermes' `.env`.
