FROM python:3.13-slim-bookworm AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /opt/booter
COPY server_wake.py ./

FROM base AS radio
RUN apt-get update && apt-get install -y --no-install-recommends bluez \
    && rm -rf /var/lib/apt/lists/* && install -d /ipc
COPY docker_radio.py ./
CMD ["python", "docker_radio.py"]

FROM base AS web
RUN install -d -o 10001 -g 10001 /data
COPY app_picker.py controller_scan.py macros.py console_state.py pairing.py setup_ui.py docker_ui.py ./
COPY picker/ picker/
COPY ps5_booter/usb.py ps5_booter/
ENV BOOTER_DATA=/data
USER 10001:10001
EXPOSE 8770
HEALTHCHECK --interval=20s --timeout=4s --start-period=5s CMD ["python", "-c", "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8770/health', timeout=3)"]
CMD ["python", "docker_ui.py"]
