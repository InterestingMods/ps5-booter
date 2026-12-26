FROM python:3.13-alpine
RUN pip install --no-cache-dir paho-mqtt==2.1.0
COPY device.py ingress.py usb.py /opt/
USER root
CMD ["python3", "-u", "/opt/ingress.py"]
