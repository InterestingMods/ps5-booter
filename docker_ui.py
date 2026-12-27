"""Loopback-only Docker panel. Keep Linux Bluetooth privileges out of the web process."""
import base64
import http.client
from http.cookies import SimpleCookie
from http.server import ThreadingHTTPServer
import ipaddress
import json
import os
import secrets
import threading
import time

from app_picker import Picker, FILES, UI
import setup_ui

PORT = int(os.environ.get('BOOTER_PORT', '8770'))
TUNNEL = os.environ.get('BOOTER_TUNNEL_PORT')
NATIVE = os.environ.get('BOOTER_NATIVE') == '1'
ROUTES = {'GET': {'/setup','/keyboard','/controllers','/macro','/power'},
          'POST': {'/controllers','/setup','/check','/pair','/wake','/macro'}}
sessions = {}
mutation = threading.Lock()


def server_ip(value):
    ip = ipaddress.IPv4Address(value)
    if not any(ip in ipaddress.ip_network(net) for net in ('192.168.0.0/16','10.0.0.0/8','172.16.0.0/12')):
        raise ValueError('Use a private LAN address.')
    return str(ip)


def remote(endpoint, method, path, body=None):
    address, port, auth = endpoint
    host = '127.0.0.1' if address == 'host.docker.internal' else address
    headers = {'Host':f'{host}:{port}', 'Origin':f'http://{host}:{port}',
               'Content-Type':'application/json'}
    if auth:
        headers['Authorization'] = 'Basic '+auth
    conn = http.client.HTTPConnection(address, port, timeout=6 if path=='/setup' and method=='GET' else 36)
    try:
        conn.request(method,path,body,headers)
        response = conn.getresponse()
        data = response.read(10_000_001)
        if len(data)>10_000_000:
            raise ValueError('Oversized response')
        return response.status, data
    finally:
        conn.close()


class Panel(Picker):
    def authorized(self):
        if NATIVE and os.getenv('BOOTER_PASSWORD'):
            return super().authorized()
        # Docker forwards the browser connection from its internal network.
        host = self.headers.get('Host','')
        if host not in {f'127.0.0.1:{PORT}',f'localhost:{PORT}'}:
            self.send_error(403)
            return False
        if self.command == 'POST' and (self.headers.get('Origin') != 'http://'+host
                                      or self.headers.get('Content-Type') != 'application/json'):
            self.send_error(403)
            return False
        return True

    def endpoint(self):
        if TUNNEL:
            return ('host.docker.internal',int(TUNNEL),None)
        cookie = SimpleCookie(self.headers.get('Cookie','')).get('booter_session')
        if cookie:
            entry = sessions.get(cookie.value)
            if entry and entry[0]>time.monotonic():
                return entry[1]
        return None

    def login(self, body):
        try:
            request = json.loads(body)
            address = server_ip(str(request['address']))
            password = request['password']
            if not isinstance(password,str) or not password:
                raise ValueError
            auth = base64.b64encode(('booter:'+password).encode()).decode()
        except (ValueError, TypeError, KeyError):
            return self.reply(b'{"message":"Enter a local IPv4 address and Booter password."}')
        endpoint = address,8765,auth
        try:
            status,data = remote(endpoint,'GET','/setup')
            if status == 401:
                return self.reply(b'{"message":"Check the password from ~/.config/ps5-booter/web.env."}')
            if status!=200 or not {'ip','delay'} <= json.loads(data).keys():
                raise ValueError
        except (OSError, http.client.HTTPException, AttributeError, ValueError):
            return self.reply(b'{"message":"Cannot reach PS5 Booter. Check the server IP and LAN installation."}')
        token = secrets.token_urlsafe(32)
        for key,(expiry,_) in list(sessions.items()):
            if expiry <= time.monotonic():
                sessions.pop(key,None)
        if len(sessions)>=32:
            sessions.pop(next(iter(sessions)))
        sessions[token] = (time.monotonic()+43200,endpoint)
        self.send_response(200)
        self.send_header('Set-Cookie',f'booter_session={token}; Path=/; SameSite=Strict; HttpOnly; Max-Age=43200')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Type','application/json')
        self.end_headers()
        self.wfile.write(b'{"ok":true}')

    def forward(self, endpoint, body=None):
        if self.path not in ROUTES[self.command]:
            return self.send_error(404)
        if not endpoint:
            return self.send_error(401)
        try:
            status,data = remote(endpoint,self.command,self.path,body)
            if status!=200:
                return self.send_error(status)
            json.loads(data)
        except (OSError,http.client.HTTPException,ValueError):
            return self.send_error(502,'Bluetooth server unavailable')
        self.reply(data)

    def do_GET(self):
        if self.path == '/health':
            return self.reply(b'{"ok":true}')
        if not self.authorized():
            return
        if self.path=='/runtime':
            data = {'homeAssistant':bool(os.getenv('BOOTER_HA')), 'desktop':True,'native':NATIVE,'tunnel':bool(TUNNEL)}
            if NATIVE:
                data.update(setup_ui.radio_status())
            self.reply(json.dumps(data).encode())
            return
        if NATIVE:
            return super().do_GET()
        endpoint = self.endpoint()
        if self.path=='/' and not endpoint:
            return self.reply((UI/'connect.html').read_bytes(),'text/html; charset=utf-8')
        if self.path in FILES:
            return super().do_GET()
        self.forward(endpoint)

    def do_POST(self):
        if not self.authorized():
            return
        with mutation:
            if NATIVE:
                return super().do_POST()
            if self.path=='/disconnect' and not TUNNEL:
                cookie = SimpleCookie(self.headers.get('Cookie','')).get('booter_session')
                if cookie:
                    sessions.pop(cookie.value,None)
                return self.reply(b'{}')
            try:
                length = int(self.headers.get('Content-Length','0'))
            except ValueError:
                return self.send_error(400)
            if not 0<length<=4096:
                return self.send_error(413)
            body = self.rfile.read(length)
            if self.path=='/connect' and not TUNNEL:
                return self.login(body)
            self.forward(self.endpoint(),body)


if __name__=='__main__':
    if os.getenv('BOOTER_LAN') and len(os.getenv('BOOTER_PASSWORD','')) < 16:
        raise SystemExit('A password is required in LAN mode.')
    with ThreadingHTTPServer(('0.0.0.0',8770),Panel) as server:
        print(f"PS5 Booter is ready. Open http://{os.getenv('BOOTER_LAN') or 'localhost'}:{PORT}")
        if os.getenv('BOOTER_LAN'):
            print(f"On your network open http://{os.environ['BOOTER_LAN']}:{PORT} (user booter).")
        if NATIVE:
            print('Native Linux power mode. Use the Bluetooth adapter on this host.')
        elif TUNNEL:
            print(f'Using your local SSH tunnel on port {TUNNEL}.')
        else:
            print('Use the address and password of your Linux Bluetooth server.')
        server.serve_forever()
