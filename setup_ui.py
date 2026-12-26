"""Settings and read-only readiness checks for the Pi web service."""
import ipaddress
import json
import os
from pathlib import Path
import subprocess

import console_state
import socket
from server_wake import validate_address

DATA = Path(os.environ.get('BOOTER_DATA',Path(__file__).parent/'icons'))
CONFIG = DATA/'setup.json'


def read():
    if CONFIG.is_file():
        return json.loads(CONFIG.read_text())
    return {'ip':'','delay':20}


def validate_delay(delay):
    if type(delay) is not int or not 1 <= delay <= 180:
        raise ValueError('Use a boot delay of 1 to 180 seconds.')
    return delay


def validate(data):
    ip = ipaddress.IPv4Address(str(data['ip']).strip())
    if not any(ip in ipaddress.ip_network(net) for net in ('192.168.0.0/16','10.0.0.0/8','172.16.0.0/12')):
        raise ValueError('Enter the local IPv4 address shown in PS5 network settings.')
    result = {'ip':str(ip),'delay':validate_delay(data['delay'])}
    for key in ('console','controller'):
        address = data.get(key,'').strip().replace('-',':').upper()
        if address:
            result[key] = validate_address(address)
    if result.get('console') and result.get('console') == result.get('controller'):
        raise ValueError('Console and controller addresses must differ.')
    return result


def save(data):
    return _store(validate(data))


def save_delay(delay):
    return _store(dict(read(), delay=validate_delay(delay)))


def _store(config):
    DATA.mkdir(exist_ok=True, parents=True)
    tmp = CONFIG.with_suffix('.tmp')
    tmp.write_text(json.dumps(config))
    tmp.replace(CONFIG)
    return config


def output(*args):
    try:
        result = subprocess.run(args, input='\n', text=True, capture_output=True, timeout=4)
        if not result.returncode:
            return result.stdout.strip()
    except (OSError,subprocess.TimeoutExpired):
        pass
    return ''


def radio_status():
    try:
        with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as sock:
            sock.settimeout(6)
            sock.connect(os.environ['BOOTER_WAKE_SOCKET'])
            sock.sendall(b'status\n')
            with sock.makefile('rb') as stream:
                return json.loads(stream.readline(1024))
    except (OSError,ValueError,KeyError):
        return {'available':False,'message':'The Bluetooth service is unavailable. Check the radio container logs.'}


def check(data):
    config = validate(data)
    if os.environ.get('BOOTER_WAKE_SOCKET'):
        return dict(power=console_state.state(config['ip']),adapter=radio_status()['message'])
    status = output('/usr/local/bin/pad','status')
    adapter = output('bluetoothctl','show')
    paired = output('bluetoothctl','devices','Paired')
    return dict(power=console_state.state(config['ip']),
                adapter=adapter.splitlines()[0] if 'Powered: yes' in adapter else 'No powered Bluetooth adapter detected',
                keyboard=status or 'Pi input service unavailable',
                paired=[line.split(' ',2)[-1] for line in paired.splitlines() if line.startswith('Device ')])

def power(config):
    result = console_state.state(config['ip'])
    if result in ('on', 'standby') or os.environ.get('BOOTER_WAKE_SOCKET'):
        return result
    address = config.get('console')
    if address and 'Connected: yes' in output('bluetoothctl','info',address):
        return 'connected via Bluetooth'
    return result


def wake(data):
    config = validate(data)
    if config != read():
        raise ValueError("Save your settings first.")
    if not config.get("console") or not config.get("controller"):
        raise ValueError("Enter both Bluetooth addresses first.")
    if power(config) in ("on", "connected via Bluetooth"):
        return {"message":"Your PS5 is already on."}
    with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as sock:
        sock.settimeout(28)
        sock.connect(os.getenv('BOOTER_WAKE_SOCKET','/run/ps5-booter-wake.sock'))
        sock.sendall(json.dumps(config).encode()+b'\n')
        with sock.makefile('rb') as stream:
            return json.loads(stream.readline(1024))


def keyboard_status(available):
    config = read()
    address = config.get('console')
    adapter = output('bluetoothctl','show')
    name = next((line.split('Alias:',1)[1].strip() for line in adapter.splitlines()
                 if line.strip().startswith('Alias:')), '')
    devices = output('bluetoothctl','devices','Paired')
    consoles = []
    for line in devices.splitlines():
        fields = line.split(' ',2)
        if len(fields) == 3 and fields[0]=='Device' and fields[2].lower().startswith(('playstation 5','ps5')):
            consoles.append(fields[1])
    return dict(available=available, name=name, powered='Powered: yes' in adapter,
                paired=bool(address and f'Device {address} ' in devices), consoles=consoles)
