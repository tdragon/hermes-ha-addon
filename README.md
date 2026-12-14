# Hermes Agent — Home Assistant Add-on

Run [Nous Research's Hermes Agent](https://hermes-agent.nousresearch.com/docs/) as an
HA OS / Supervised app with a standalone HTTPS Webapp, persistent storage in HA
backups and an optional OpenAI-compatible API for Assist.

The app wraps the official multi-arch Hermes image. Use it on a trusted LAN
or VPN. You need local DNS and a matching certificate and key in HA's `/ssl`.

## Install or migrate from the sidebar

1. Back up the existing app before updating. For a new install, add this repository
   in **Settings → Apps → App store → Repositories**, then install **Hermes Agent**.
2. In **Configuration**, set `webapp_url` to your HTTPS origin including the
   mapped port (for example `https://chat.example.org:9120`). Set a strong
   `webapp_password` and check the certificate filenames.
3. Save, start or restart the app and open that URL. Sign in with the configured
   Hermes account (default username `admin`). The sidebar and HA login are retired.
4. Optionally configure `api_server_key` for Assist. See [setup and migration](hermes/DOCS.md)
   for certificate renewal, provider login, permissions and troubleshooting.

## Requirements

- Home Assistant OS or Supervised (has the Add-on Store / Supervisor).
- 64-bit host: `amd64` or `aarch64` (the Hermes image has no 32-bit ARM build, so a
  Raspberry Pi needs 64-bit HAOS).
- ~1 GB RAM minimum, 2–4 GB recommended (2 GB+ if you use browser automation).
- No GPU and no local LLM — Hermes calls external model providers over the network.
