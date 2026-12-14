# Wrap the official multi-arch Hermes image — do not fork/rebuild Hermes.
# Pinned (tag + digest) for reproducible builds; bump this together with
# `version` in config.yaml. Upstream now uses semantic release tags;
# `latest`/`stable`/`main` are rolling — never pin to them. See DOCS.md.
FROM nousresearch/hermes-agent:v1.0.3@sha256:a573bcc2879965f535d2f4be4dae7165df041f162872afde5ad5d87064682761

# ---------- add-on extras layered on the Hermes image (Debian Trixie) ----------
# Terminate TLS for the Webapp and keep a small editor for maintenance.
RUN apt-get update \
    && apt-get install -y --no-install-recommends nginx-light vim-tiny \
    && rm -rf /var/lib/apt/lists/*

# Relocate Hermes' entire home — config, .env, provider credentials / OAuth
# tokens (incl. Codex), profiles, sessions, skills, memories — onto the add-on's
# persistent /data volume, which Home Assistant includes in backups. Overrides
# the image default of /opt/data (which under an add-on would be an ephemeral
# anonymous volume, lost on update/rebuild).
ENV HERMES_HOME=/data

# The gateway serves the Webapp. The standalone dashboard stays disabled.
ENV HERMES_DASHBOARD=0

COPY rootfs/ /
RUN chmod +x /etc/cont-init.d/03-ha-config /etc/services.d/nginx/run /etc/services.d/hermit/run /usr/local/bin/hermit-pair

# Reproduce the documented persistent deployment: the foreground gateway daemon.
# This runs as /init's "main program" via the image's main-wrapper.sh, which
# routes it to `hermes gateway run`.
CMD ["gateway", "run"]

# Home Assistant add-on metadata (purely informational).
ARG BUILD_ARCH
LABEL \
  io.hass.name="Hermes Agent" \
  io.hass.type="addon" \
  io.hass.version="2026.12.12.2" \
  io.hass.arch="aarch64|amd64"
