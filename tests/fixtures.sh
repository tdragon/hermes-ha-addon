#!/bin/sh
set -eu
umask 077
mkdir -p "${FIXTURES:?}/ssl"
openssl req -x509 -newkey rsa:2048 -nodes -days 1 -subj /CN=chat.example.test \
    -keyout "$FIXTURES/ssl/privkey.pem" -out "$FIXTURES/ssl/fullchain.pem" 2>/dev/null
if [ ! -f "$FIXTURES/options.json" ]; then
    printf '{"webapp_url":"https://chat.example.test:18714","webapp_password":"%s","api_server_key":"%s"}\n' \
        "$(openssl rand -hex 18)" "$(openssl rand -hex 32)" > "$FIXTURES/options.json"
fi
