"""Serve the shared Linux UI through Home Assistant Supervisor ingress only."""
from http.server import ThreadingHTTPServer
import os
from pathlib import Path
import subprocess
import sys
import threading

from docker_ui import Panel


class Local(Panel):
    def authorized(self):
        if self.client_address[0] != '172.30.32.2':
            self.send_error(403)
            return False
        return True

    def do_POST(self):
        if not self.authorized():
            return
        if self.headers.get('Content-Type') != 'application/json':
            return self.send_error(415)
        # The Supervisor is the browser's origin and replaces the upstream Host.
        del self.headers['Origin']
        self.headers['Origin'] = 'http://'+self.headers['Host']
        super().do_POST()


if __name__=='__main__':
    data = Path(os.environ['BOOTER_DATA'])
    data.mkdir(mode=0o700,parents=True,exist_ok=True)
    os.chown(data,10001,10001)
    with ThreadingHTTPServer(('0.0.0.0',18771),Local) as server:
        worker = subprocess.Popen([sys.executable,'-u','docker_radio.py'],group=10001)
        os.setgroups([])
        os.setgid(10001)
        os.setuid(10001)
        threading.Thread(target=lambda: (worker.wait(),server.shutdown()),daemon=True).start()
        print('PS5 Booter Local is ready. Choose Open web UI in Home Assistant.')
        server.serve_forever()
        sys.exit(1)
