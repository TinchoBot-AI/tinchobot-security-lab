FROM python:3.12-slim-bookworm@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2 AS source
ADD --checksum=sha256:ce9660f0ff751dcc43db3cd1b8c31ffd48acb779152cb5007cad7d4896c730e3 https://codeload.github.com/IOCsec/ARTEX/tar.gz/3cb06383fd99ffe7686abe1d375de11da7cfad54 /tmp/source.tar.gz
RUN mkdir /src && tar xzf /tmp/source.tar.gz -C /src --strip-components=1 && rm /tmp/source.tar.gz

FROM --platform=$BUILDPLATFORM node:22-bookworm-slim@sha256:e9f565d32859f0cbfb52125eafe8be39390f24dac302dc3cdf566e8ba3ab21ee AS web
ENV NEXT_TELEMETRY_DISABLED=1
WORKDIR /src/web
COPY --from=source /src/web/package*.json ./
RUN npm ci --ignore-scripts
COPY --from=source /src/web/ ./
RUN npm run build:static

FROM --platform=$BUILDPLATFORM golang:1.26.11-bookworm@sha256:dc40a13b61304647ed7e5d581d246b86413dfc29d63c6d018310feb93cd98fc0 AS build
WORKDIR /src
COPY --from=source /src/ ./
RUN go mod download
COPY --from=web /src/web/out ./server/webui/dist
ARG TARGETOS
ARG TARGETARCH
RUN ARTEX_SKIP_FRONTEND=1 ARTEX_SKIP_NPM_CI=1 ARTEX_COMPRESS=0 ARTEX_OUTPUT=/out/artex ARTEX_BUILD_VERSION=3cb06383-security-lab bash ./build.sh --target "${TARGETOS:-linux}/${TARGETARCH:-amd64}"

FROM python:3.12-slim-bookworm@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2
LABEL org.opencontainers.image.source="https://github.com/TinchoBot-AI/tinchobot-security-lab" \
      org.opencontainers.image.licenses="AGPL-3.0-only"
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl jq bash iproute2 \
    && rm -rf /var/lib/apt/lists/* && find / -xdev -perm /6000 -type f -exec chmod a-s {} +
WORKDIR /app
COPY --from=build /out/artex /app/artex
# Corresponding public source and license remain available to recipients.
COPY --from=source /src /usr/share/artex-source
RUN mkdir -p /app/skills /app/data /app/keys && chmod 0700 /app/keys
ENTRYPOINT ["/app/artex"]
CMD ["-addr",":8787","-proxy","","-exec-uid","10001","-exec-gid","10001"]
