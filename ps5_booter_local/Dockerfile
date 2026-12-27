FROM python:3.13-slim-bookworm
WORKDIR /opt/booter
RUN apt-get update && apt-get install -y --no-install-recommends bluez \
    && rm -rf /var/lib/apt/lists/* && install -d /ipc
# Supervisor builds only this subdirectory. Verify the shared source before using it.
ADD https://codeload.github.com/InterestingMods/ps5-booter/tar.gz/1bfc3e95050e7014643f38347675699b57d53b0e /tmp/booter.tar.gz
RUN echo "77be78e2d44505a603c8c78e9ee634a2920de3596810b94709f30f256cecaebc  /tmp/booter.tar.gz" | sha256sum -c - \
    && tar xzf /tmp/booter.tar.gz --strip-components=1 --no-same-owner \
    && rm /tmp/booter.tar.gz
COPY local.py .
ENV BOOTER_HA=1 BOOTER_NATIVE=1 BOOTER_DATA=/data/booter BOOTER_WAKE_SOCKET=/ipc/wake.sock PYTHONDONTWRITEBYTECODE=1
CMD ["python", "-u", "local.py"]
