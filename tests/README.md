# HTTPS Webapp smoke test

Run from the repository root with Docker Compose, OpenSSL and uv. The test
generates disposable credentials and certificates outside the checkout.
It uses only local ports 18714 and 18715 and maps a reserved test name to
loopback inside Chromium. No HA instance or provider key is needed.

```fish
set -gx FIXTURES (mktemp -d)
sh tests/fixtures.sh
uv run --with playwright playwright install chromium
docker compose -p hermes-webapp-check -f tests/compose.yaml up --build --wait -d
uv run --with playwright python tests/webapp.py
docker compose -p hermes-webapp-check -f tests/compose.yaml down -v
```

Optionally set `CHROMIUM_PATH` to an existing Chromium executable. The test
checks the HA-host redirect, unauthenticated access, the Assist API, native
password login, WebSocket traffic, certificate rotation and page reload.
Allow up to 90 seconds for renewal. Delete the temporary fixtures after use.
