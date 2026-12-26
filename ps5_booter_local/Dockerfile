FROM python:3.13-slim-bookworm
WORKDIR /opt/booter
RUN apt-get update && apt-get install -y --no-install-recommends bluez \
    && rm -rf /var/lib/apt/lists/* && install -d /ipc
# Supervisor builds only this subdirectory. Verify the shared source before using it.
ADD https://codeload.github.com/InterestingMods/ps5-booter/tar.gz/b8ba8960a6ca820a6bb4dbf621758c35e13ad597 /tmp/booter.tar.gz
RUN echo "fe583bddbd9fae528fa003a7a78720e3a064102f3f1c4ce8cee40eb2fb3dd352  /tmp/booter.tar.gz" | sha256sum -c - \
    && tar xzf /tmp/booter.tar.gz --strip-components=1 --no-same-owner \
    && rm /tmp/booter.tar.gz
COPY local.py .
ENV BOOTER_NATIVE=1 BOOTER_DATA=/data/booter BOOTER_WAKE_SOCKET=/ipc/wake.sock PYTHONDONTWRITEBYTECODE=1
CMD ["python", "-u", "local.py"]
