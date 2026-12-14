# Ingress smoke test

Run from the repository root with Docker Compose and uv. This test reserves
`172.30.32.0/24` to reproduce Supervisor's address. Use a development machine
without a Home Assistant network. The test proxy has no HA login and exposes
a disposable Hermes terminal on localhost. Stop it after testing.

```sh
uv run --with playwright playwright install chromium
docker compose -p hermes-ingress-check -f tests/compose.yaml up --build --wait -d
uv run --with playwright python tests/ingress.py
docker compose -p hermes-ingress-check -f tests/compose.yaml down -v
```

Set `CHROMIUM_PATH` to use an existing Chromium executable. The test
checks ticket replay, protected requests, opening the iframe, receiving
terminal data and reloading the dashboard. It needs no model credentials.
