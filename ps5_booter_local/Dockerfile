FROM python:3.13-slim-bookworm
WORKDIR /opt/booter
RUN apt-get update && apt-get install -y --no-install-recommends bluez \
    && rm -rf /var/lib/apt/lists/* && install -d /ipc
# Supervisor builds only this subdirectory. Verify the shared source before using it.
ADD https://codeload.github.com/InterestingMods/ps5-booter/tar.gz/07e517d0021619ff1dcc8a2e37c4de8837547ec9 /tmp/booter.tar.gz
RUN echo "182a7c69c888c3db75b3158ee00d8c8e8ca520ccf2286356036b55fd2a7bc819  /tmp/booter.tar.gz" | sha256sum -c - \
    && tar xzf /tmp/booter.tar.gz --strip-components=1 --no-same-owner \
    && rm /tmp/booter.tar.gz
COPY local.py .
ENV BOOTER_HA=1 BOOTER_NATIVE=1 BOOTER_DATA=/data/booter BOOTER_WAKE_SOCKET=/ipc/wake.sock PYTHONDONTWRITEBYTECODE=1
CMD ["python", "-u", "local.py"]
