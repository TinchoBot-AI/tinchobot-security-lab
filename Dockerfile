FROM python:3.12-slim-bookworm@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2
LABEL org.opencontainers.image.title="TinchoBot Security Lab" \
      org.opencontainers.image.source="https://github.com/TinchoBot-AI/tinchobot-security-lab" \
      org.opencontainers.image.licenses="AGPL-3.0-only"
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 TSL_STATE=/data/state TSL_REPORTS=/data/reports
RUN groupadd --gid 10001 lab && useradd --uid 10001 --gid 10001 --no-create-home --shell /usr/sbin/nologin lab \
    && mkdir -p /data/state /data/reports && chown -R 10001:10001 /data
WORKDIR /app
COPY securitylab ./securitylab
COPY fixtures ./fixtures
COPY examples ./examples
COPY optional/artex/cache.py optional/artex/gateway.py ./optional/artex/
COPY LICENSE NOTICE ./
USER 10001:10001
EXPOSE 8787
CMD ["python","-m","securitylab","serve","--host","0.0.0.0","--port","8787"]
