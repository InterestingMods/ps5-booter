FROM python:3.13-slim-bookworm
WORKDIR /opt/booter
RUN apt-get update && apt-get install -y --no-install-recommends bluez \
    && rm -rf /var/lib/apt/lists/* && install -d /ipc
# Supervisor builds only this subdirectory. Verify the shared source before using it.
ADD https://codeload.github.com/InterestingMods/ps5-booter/tar.gz/29221635df806341a914c408aa3d3665b30a7fef /tmp/booter.tar.gz
RUN echo "21ffc4bfbc5f82e3ea123bb99b83c0924658a21ce3fb4ffebd2686455b228f25  /tmp/booter.tar.gz" | sha256sum -c - \
    && tar xzf /tmp/booter.tar.gz --strip-components=1 --no-same-owner \
    && rm /tmp/booter.tar.gz
COPY local.py .
ENV BOOTER_HA=1 BOOTER_NATIVE=1 BOOTER_DATA=/data/booter BOOTER_WAKE_SOCKET=/ipc/wake.sock PYTHONDONTWRITEBYTECODE=1
CMD ["python", "-u", "local.py"]
