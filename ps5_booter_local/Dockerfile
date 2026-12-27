FROM python:3.13-slim-bookworm
WORKDIR /opt/booter
RUN apt-get update && apt-get install -y --no-install-recommends bluez \
    && rm -rf /var/lib/apt/lists/* && install -d /ipc
# Supervisor builds only this subdirectory. Verify the shared source before using it.
ADD https://codeload.github.com/InterestingMods/ps5-booter/tar.gz/94daf94a4a90108ebf5c7a3a16ce0abfb390dce3 /tmp/booter.tar.gz
RUN echo "2718d57a026a63277e2925c3f7936a1bf929e67d9a3603b2ef1faff4cdb0a1db  /tmp/booter.tar.gz" | sha256sum -c - \
    && tar xzf /tmp/booter.tar.gz --strip-components=1 --no-same-owner \
    && rm /tmp/booter.tar.gz
COPY local.py .
ENV BOOTER_HA=1 BOOTER_NATIVE=1 BOOTER_DATA=/data/booter BOOTER_WAKE_SOCKET=/ipc/wake.sock PYTHONDONTWRITEBYTECODE=1
CMD ["python", "-u", "local.py"]
