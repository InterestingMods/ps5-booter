"""Forward only the Booter setup and library endpoints from HA Ingress."""
import base64
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import ipaddress
import json
from pathlib import Path

ROUTES = {'GET': {'/', '/assets/y2jb.png','/assets/ps5bd-jb.png','/assets/webkit.svg',
                  '/setup','/preferences'}, 'POST': {'/setup','/preferences','/check','/wake'}}


class Ingress(BaseHTTPRequestHandler):
    def proxy(self):
        if self.client_address[0] != '172.30.32.2':
            return self.send_error(403)
        if self.path not in ROUTES[self.command]:
            return self.send_error(404)
        options = json.loads(Path('/data/options.json').read_text())
        try:
            host = ipaddress.IPv4Address(options['pi_address'])
            if not any(host in ipaddress.ip_network(n) for n in ('10.0.0.0/8','192.168.0.0/16','172.16.0.0/12')):
                raise ValueError
            if len(options['password']) < 16:
                raise ValueError
            size = int(self.headers.get('Content-Length',0))
            if not 0 <= size <= 10000000:
                return self.send_error(413)
        except (ValueError,KeyError):
            return self.send_error(400,'Set the Pi LAN address and Booter password in Configuration.')
        if self.command == 'POST' and self.headers.get('Content-Type') != 'application/json':
            return self.send_error(415)
        auth = base64.b64encode(('booter:'+options['password']).encode()).decode()
        headers = {'Authorization':'Basic '+auth, 'Content-Type':'application/json',
                   'Origin':f'http://{host}:8765'}
        conn = http.client.HTTPConnection(str(host),8765,timeout=36)
        try:
            conn.request(self.command,self.path,self.rfile.read(size) if size else None,headers)
            response = conn.getresponse()
            if response.status == 401:
                return self.send_error(502,'Check the Booter password in Configuration.')
            data = response.read()
            self.send_response(response.status)
            for key in ('Content-Type','Cache-Control','Content-Security-Policy'):
                if response.getheader(key):
                    self.send_header(key,response.getheader(key))
            self.send_header('Content-Length',str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        except (OSError,http.client.HTTPException):
            self.send_error(502,'Check the Pi address and that PS5 Booter is running.')
        finally:
            conn.close()

    do_GET = do_POST = proxy


if __name__ == '__main__':
    ThreadingHTTPServer(('0.0.0.0',8099),Ingress).serve_forever()
