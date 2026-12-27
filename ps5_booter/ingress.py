"""Forward only the Booter setup and macro endpoints from HA Ingress."""
import base64
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import ipaddress
import json
import sys
import threading
import time
from pathlib import Path
if __package__:
    from . import device
    from .usb import controllers
else:
    import device
    from usb import controllers

ROUTES = {'GET': {'/', '/runtime', '/setup.js', '/power',
                  '/setup','/macro','/keyboard','/controllers'}, 'POST': {'/setup','/macro','/keyboard','/controllers','/check','/wake','/pair'}}


def server():
    options = json.loads(Path('/data/options.json').read_text())
    host = ipaddress.IPv4Address(options['pi_address'])
    if not any(host in ipaddress.ip_network(n) for n in ('10.0.0.0/8','192.168.0.0/16','172.16.0.0/12')):
        raise ValueError
    if len(options['password']) < 16:
        raise ValueError
    auth = base64.b64encode(('booter:'+options['password']).encode()).decode()
    headers = {'Authorization':'Basic '+auth, 'Content-Type':'application/json',
               'Origin':f'http://{host}:8765'}
    return http.client.HTTPConnection(str(host),8765,timeout=36), headers


def dashboard_wake():
    conn, headers = server()
    try:
        conn.request('GET', '/setup', headers=headers)
        response = conn.getresponse()
        if response.status != 200:
            return 'Check the Booter server address and password.'
        settings = json.loads(response.read())
        if not isinstance(settings, dict) or not all(settings.get(k) for k in ('ip','console','controller')):
            return 'Finish setup in the Bridge web UI first.'
        conn.request('POST', '/wake', json.dumps(settings).encode(), headers)
        response = conn.getresponse()
        if response.status != 200:
            return f'Wake failed (HTTP {response.status}). Check the Bridge web UI.'
        return json.loads(response.read())['message']
    finally:
        conn.close()


def power():
    conn, headers = server()
    try:
        conn.request('GET', '/power', headers=headers)
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError
        return json.loads(response.read())['power']
    finally:
        conn.close()


next_wake = 0
wake_lock = threading.Lock()


def press():
    global next_wake
    with wake_lock:
        if time.monotonic() < next_wake:
            return 'Ignored duplicate wake request.'
        next_wake = time.monotonic() + 30
    return dashboard_wake()


def dashboard_commands(stream):
    for line in stream:
        try:
            if json.loads(line) != {'command':'wake'}:
                print('Ignored unknown dashboard command.')
                continue
            print('PS5 Booter:', press())
        except (ValueError, KeyError, TypeError, OSError, http.client.HTTPException):
            print('Dashboard request failed. Check the command and Bridge configuration.')


class Ingress(BaseHTTPRequestHandler):
    def proxy(self):
        if self.client_address[0] != '172.30.32.2':
            return self.send_error(403)
        if self.path not in ROUTES[self.command]:
            return self.send_error(404)
        try:
            conn, headers = server()
            size = int(self.headers.get('Content-Length',0))
            if not 0 <= size <= (512 if self.path == '/pair' else 4096):
                return self.send_error(413)
        except (ValueError,KeyError):
            return self.send_error(400,'Check the Booter server IP address and password in Configuration. The password must be at least 16 characters.')
        if self.command == 'POST' and self.headers.get('Content-Type') != 'application/json':
            return self.send_error(415)
        try:
            conn.request(self.command,self.path,self.rfile.read(size) if size else None,headers)
            response = conn.getresponse()
            if response.status == 401:
                return self.send_error(502,'Check the Booter server password in Configuration.')
            data = response.read()
            if self.path == '/runtime' and response.status == 200:
                data = json.dumps(dict(json.loads(data), homeAssistant=True, mqtt=device.status)).encode()
            if self.command == 'GET' and self.path == '/controllers' and response.status == 200:
                devices = json.loads(data)['devices']
                seen = {d['address'] for d in devices}
                devices.extend(d for d in controllers(source='Home Assistant') if d['address'] not in seen)
                data = json.dumps({'devices':devices}).encode()
            self.send_response(response.status)
            for key in ('Content-Type','Cache-Control','Content-Security-Policy'):
                if response.getheader(key):
                    self.send_header(key,response.getheader(key))
            self.send_header('Content-Length',str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        except (OSError,http.client.HTTPException):
            self.send_error(502,'Check the Booter server IP address and make sure the server is running with --lan on port 8765.')
        finally:
            conn.close()

    do_GET = do_POST = proxy


if __name__ == '__main__':
    threading.Thread(target=device.run, args=(power, press), daemon=True).start()
    threading.Thread(target=dashboard_commands, args=(sys.stdin,), daemon=True).start()
    ThreadingHTTPServer(('0.0.0.0',8099),Ingress).serve_forever()
