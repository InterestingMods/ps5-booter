"""Serve the native Linux wake worker on a private Compose volume."""
import os
import json
import socketserver
import subprocess
from pathlib import Path
import sys

SOCKET = Path('/ipc/wake.sock')


def detect():
    """Read BlueZ management information without changing adapter state."""
    try:
        info = subprocess.run(['btmgmt','--index','0','info'],input='\n',capture_output=True,
                              text=True,timeout=4,check=True).stdout
    except (OSError,subprocess.SubprocessError):
        return {'available':False,'message':'No accessible Bluetooth adapter on hci0. Check the Linux host.'}
    if 'manufacturer ' not in info:
        return {'available':False,'message':'No Bluetooth adapter found on hci0.'}
    if info.split('manufacturer ',1)[1].split()[0] not in ('15','305','2'):
        return {'available':False,'message':'This Bluetooth chip is unsupported. Use a compatible Broadcom, Cypress or Intel adapter.'}
    if 'powered' not in info.partition('current settings:')[2].split('\n')[0].split():
        return {'available':False,'message':'Turn on Bluetooth on the Linux host and check again.'}
    return {'available':True,'message':'Bluetooth is on. Compatible chip family detected on hci0.'}


class Radio(socketserver.StreamRequestHandler):
    def handle(self):
        self.request.settimeout(5)
        line = self.rfile.readline(512)
        if not line or len(line) >= 512:
            return
        if line == b'status\n':
            self.wfile.write(json.dumps(detect()).encode()+b'\n')
            return
        process = subprocess.run([sys.executable, '-I', 'server_wake.py'],
                                 input=line, stdout=subprocess.PIPE, timeout=35)
        self.wfile.write(process.stdout)


if __name__ == '__main__':
    SOCKET.unlink(missing_ok=True)
    os.umask(0o117)
    with socketserver.UnixStreamServer(str(SOCKET), Radio) as server:
        print(detect()['message'])
        server.serve_forever()
