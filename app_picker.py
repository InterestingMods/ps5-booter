"""Local display preferences for PS5 Booter."""
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import json
import re
import webbrowser
import base64
import hmac
import os
import setup_ui
import pairing
from ps5_booter.usb import controllers

PAIR = pairing.Pairing()


ROOT = Path(__file__).resolve().parent
UI = ROOT / 'picker'
STATE = setup_ui.DATA / 'preferences'
DEFAULTS = {'Y2JB':'y2jb.png', 'WebKit':'webkit.svg', 'PS5 BD-JB':'ps5bd-jb.png'}
FILES = {'/setup.js':('setup.js','application/javascript; charset=utf-8'),'/':('index.html','text/html; charset=utf-8')}
for filename in DEFAULTS.values():
    FILES['/assets/'+filename] = ('assets/'+filename, 'image/svg+xml' if filename.endswith('svg') else 'image/png')


def preferences():
    if STATE.exists():
        return json.loads(STATE.read_text())
    return {'selected':'Y2JB', 'items':[
        {'id':name, 'name':name, 'image':'/assets/'+filename}
        for name,filename in DEFAULTS.items()]}


def save(data):
    items = data['items']
    if not isinstance(items,list) or not 1 <= len(items) <= 64:
        raise ValueError
    ids, names = set(), set()
    clean = []
    for item in items:
        key, name, image = (item[k] for k in ('id','name','image'))
        if key not in DEFAULTS and not re.fullmatch(r'[a-f0-9-]{36}',key):
            raise ValueError
        if not name.strip() or len(name)>64 or name.casefold() in names or key in ids:
            raise ValueError
        if image and image not in {"/assets/"+f for f in DEFAULTS.values()} and not re.fullmatch(r'data:image/png;base64,[A-Za-z0-9+/]+=*',image):
            raise ValueError
        ids.add(key)
        names.add(name.casefold())
        clean.append(dict(id=key,name=name,image=image))
    if data['selected'] not in ids or not set(DEFAULTS) <= ids:
        raise ValueError
    STATE.parent.mkdir(exist_ok=True)
    tmp = STATE.with_suffix('.tmp')
    tmp.write_text(json.dumps(dict(selected=data['selected'],items=clean)))
    tmp.replace(STATE)


class Picker(BaseHTTPRequestHandler):
    def authorized(self):
        secret = os.environ.get('BOOTER_PASSWORD')
        if not secret:
            if self.client_address[0] == '127.0.0.1' and self.headers.get('Host','').split(':')[0] in ('localhost','127.0.0.1'):
                return True
            self.send_error(403)
            return False
        expected = 'Basic '+base64.b64encode(('booter:'+secret).encode()).decode()
        if hmac.compare_digest(self.headers.get('Authorization','').encode(),expected.encode()):
            return True
        self.send_response(401)
        self.send_header('WWW-Authenticate','Basic realm="PS5 Booter"')
        self.end_headers()
        return False

    def reply(self, content, mime='application/json'):
        self.send_response(200)
        self.send_header('Content-Type', mime)
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length', str(len(content)))
        self.send_header('Content-Security-Policy', "default-src 'self'; img-src 'self' data: blob:; script-src 'self' 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'self'")
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self):
        if not self.authorized():
            return
        if self.path == '/runtime':
            self.reply(b'{}')
        elif self.path == '/controllers':
            self.reply(json.dumps({'devices':controllers()}).encode())
        elif self.path == '/keyboard':
            self.reply(json.dumps(setup_ui.keyboard_status(pairing.available())).encode())
        elif self.path == '/setup':
            self.reply(json.dumps(setup_ui.read()).encode())
        elif self.path == '/preferences':
            self.reply(json.dumps(preferences()).encode())
        elif self.path in FILES:
            file, mime = FILES[self.path]
            self.reply((UI/file).read_bytes(),mime)
        else:
            self.send_error(404)

    def do_POST(self):
        if not self.authorized():
            return
        if (self.path not in ('/preferences','/setup','/check','/wake','/pair')
                or self.headers.get('Origin','') not in ('http://'+self.headers.get('Host',''), 'https://'+self.headers.get('Host',''))
                or self.headers.get('Content-Type') != 'application/json'):
            return self.send_error(403)
        try:
            size = int(self.headers.get('Content-Length',0))
            if not 0 < size <= 10_000_000:
                return self.send_error(413)
            if self.path == '/pair' and size > 512:
                return self.send_error(413)
            data = json.loads(self.rfile.read(size))
            if self.path == '/pair':
                try:
                    result = PAIR.request(data)
                except ValueError as exc:
                    result = {'phase':'error', 'message':str(exc)}
                except OSError:
                    result = {'phase':'error', 'message':'Pairing ended. Start again.'}
                return self.reply(json.dumps(result).encode())
            if PAIR.active() and self.path in ('/wake','/setup'):
                return self.send_error(409, 'Finish keyboard pairing first.')
            if self.path == '/wake':
                try:
                    result = setup_ui.wake(data)
                except OSError:
                    result = {'message':'Wake service unavailable. Check the installation on your Bluetooth server.'}
                except ValueError as exc:
                    result = {'message':str(exc)}
                return self.reply(json.dumps(result).encode())
            if self.path in ('/setup','/check'):
                fn = setup_ui.save if self.path == '/setup' else setup_ui.check
                return self.reply(json.dumps(fn(data)).encode())
            save(data)
        except (ValueError,KeyError,TypeError,AttributeError):
            return self.send_error(400)
        self.reply(b'{}')


def serve():
    bind = os.environ.get('BOOTER_BIND','127.0.0.1')
    if bind != '127.0.0.1' and len(os.environ.get('BOOTER_PASSWORD','')) < 16:
        raise SystemExit('Set BOOTER_PASSWORD to at least 16 characters before enabling LAN access.')
    with HTTPServer((bind, int(os.environ.get('BOOTER_PORT',8765))), Picker) as server:
        server.url = f'http://{bind}:{server.server_port}'
        print(server.url, flush=True)
        if bind == '127.0.0.1' and not os.getenv('BOOTER_HEADLESS'):
            webbrowser.open(server.url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == '__main__':
    serve()
