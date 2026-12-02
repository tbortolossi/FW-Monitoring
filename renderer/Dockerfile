# Optional Grafana image renderer (see docker-compose.renderer.yaml).
#
# The upstream image always lags Debian's Chromium security updates: even a
# one-week-old release (v5.12.12) carried 109 fixable HIGH/CRITICAL Chromium
# CVEs when it was added. Upgrading the packages at build time clears them, at
# the cost of a larger image (about 2.1 GB instead of 1.4 GB). Dependabot
# bumps the tag below; each bump invalidates the build cache, so the next
# ./generate.sh upgrades the packages again. For an immediate refresh:
#   docker compose build --pull --no-cache renderer
FROM grafana/grafana-image-renderer:v5.12.12

USER root
RUN apt-get update && \
    apt-get upgrade -y --no-install-recommends && \
    rm -rf /var/lib/apt/lists/*

# Back to the unprivileged user of the upstream image.
USER 65532
