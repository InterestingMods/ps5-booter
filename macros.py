"""Bounded navigation sequences for a paired Bluetooth Classic keyboard."""
import contextlib
import json
from pathlib import Path
import socket
import threading
import time

import setup_ui

KEYS = {'up':82, 'down':81, 'left':80, 'right':79, 'enter':40, 'escape':41, 'pause':72}
MEDIA = [('enter',3,1), ('enter',3,1), ('up',6,1), ('right',1,1), ('enter',1,1),
         ('right',2,5), ('enter',1,1), ('down',3,1), ('right',1,5), ('enter',1,1), ('enter',2,1)]
PRESET = [dict(key=k, wait=w, count=n) for k,w,n in MEDIA]
EXTERNAL = Path('/etc/systemd/system/ps5-booter-wake@.service.d/media.conf')
lock = threading.Lock()
status = ''


def validate(steps):
    if not isinstance(steps,list) or len(steps)>32:
        raise ValueError
    for row in steps:
        if (not isinstance(row,dict) or set(row) != {'key','count','wait'}
                or not isinstance(row['key'],str) or row['key'] not in KEYS
                or type(row['count']) != int or not 1 <= row['count'] <= 20
                or type(row['wait']) != int or not 0 <= row['wait'] <= 60):
            raise ValueError
    if sum(r['count'] for r in steps)>80 or sum(r['wait'] for r in steps)>180:
        raise ValueError
    return steps


def expand(steps):
    return [(row['wait'] if i == 0 else 0, row['key'])
            for row in validate(steps) for i in range(row['count'])]


def read():
    path = setup_ui.DATA/'macro.json'
    if path.exists():
        return validate(json.loads(path.read_text()))
    return PRESET if EXTERNAL.exists() else []


def save(steps):
    validate(steps)
    setup_ui.DATA.mkdir(exist_ok=True,parents=True)
    path = setup_ui.DATA/'macro.json'
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(steps))
    tmp.replace(path)


def supported():
    return EXTERNAL.exists() or (Path('/run/ps5-booter-pair.sock').is_socket()
                                 and setup_ui.keyboard_status(True)['paired'])


def active():
    return lock.locked() or Path('/run/ps5-media').exists()


def report():
    return dict(steps=read(), preset=PRESET, supported=supported(), active=active(), status=status)


@contextlib.contextmanager
def keyboard(address):
    # Open both channels before sending any keys. Never replay a partial sequence.
    with contextlib.ExitStack() as stack:
        for port in (17,19):
            channel = stack.enter_context(socket.socket(socket.AF_BLUETOOTH, socket.SOCK_SEQPACKET,
                                                        socket.BTPROTO_L2CAP))
            channel.settimeout(6)
            channel.setsockopt(274,4,bytes([2,0]))
            channel.connect((address,port))
        yield channel


def send(channel, key):
    def report(code):
        channel.sendall(bytes([0xa1,0,0,code,0,0,0,0,0]))
    report(KEYS[key])
    try:
        time.sleep(.10)
    finally:
        report(0)
    time.sleep(.35)


def run(config, steps):
    global status
    try:
        status = 'Waiting for the console to boot…'
        time.sleep(config['delay'])
        if setup_ui.read() != config or not supported():
            status = 'Settings or pairing changed. Macro stopped.'
            return
        status = 'Connecting the keyboard…'
        with keyboard(config['console']) as channel:
            for index,(wait,key) in enumerate(expand(steps),1):
                status = f'Input {index} · {key}'
                time.sleep(wait)
                send(channel,key)
        status = 'Inputs sent. Check the console screen.'
    except (ValueError, OSError):
        status = 'Keyboard connection failed. Check the pairing before trying again.'
    finally:
        lock.release()


def wake(data):
    if active() or not lock.acquire(blocking=False):
        return {'message':'A boot sequence is already running.'}
    started = False
    try:
        steps = read()
        external = EXTERNAL.exists()
        result = setup_ui.wake(data)
        if external and steps and not result['message'].startswith(('Wake stopped.', 'Your PS5 is already on')):
            result['message'] += ' Waiting for the console before running your macro.'
        if external or not steps or result['message'] != 'Wake request accepted.':
            return result
        if not supported():
            return {'message':'Wake sent. Pair the server as a keyboard to run your macro.'}
        threading.Thread(target=run,args=(data,steps),daemon=True).start()
        started = True
        return {'message':'Wake sent. Your macro will run after the boot delay.', 'running':True}
    finally:
        if not started:
            lock.release()
