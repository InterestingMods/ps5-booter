"""Bounded navigation sequences for a paired Bluetooth Classic keyboard."""
import contextlib
import json
from pathlib import Path
import select
import socket
import threading
import time

import setup_ui

KEYS = {'up':82, 'down':81, 'left':80, 'right':79, 'enter':40, 'escape':41, 'pause':72}
MEDIA = [('enter',3,1), ('enter',3,1), ('up',6,1), ('right',1,1), ('enter',1,1),
         ('right',2,5), ('enter',1,1), ('down',3,1), ('right',1,5), ('enter',1,1), ('enter',2,1)]
PRESET = [dict(key=k, wait=w, count=n) for k,w,n in MEDIA]
EXTERNAL = Path('/etc/systemd/system/ps5-booter-wake@.service.d/media.conf')
RECOVERY = Path('/run/ps5-booter-recover.sock')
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
    message = status
    running = active()
    if EXTERNAL.exists():
        state = setup_ui.output('systemctl','show','ps5-media','-p','SubState','--value')
        running = running or state in ('start-pre','start')
        if state == 'start-pre':
            message = 'Restoring the Bluetooth keyboard…'
        elif running:
            message = 'Waiting for the console and sending the saved steps…'
        elif state == 'failed':
            message = 'Macro stopped. Check the TV and keyboard pairing before trying again.'
        elif status:
            message = 'Sequence finished. Check the TV.'
    return dict(steps=read(), preset=PRESET, supported=supported(), active=running, status=message)


def recover():
    """Only installed on the dedicated Raspberry Pi UART."""
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
        client.settimeout(95)
        client.connect(str(RECOVERY))
        client.sendall(b'recover\n')
        with client.makefile('rb') as reply:
            return reply.readline(32) == b'ready\n'


def control_loop(control, interrupt, done):
    # Respond to the console's keyboard protocol and report queries during waits.
    protocol = 1
    try:
        while not done.is_set():
            readers, _, _ = select.select([control,interrupt],[],[],.2)
            for channel in readers:
                data = channel.recv(1024)
                if not data or (channel is control and data == b'\x15'):
                    return
                if channel is interrupt:
                    continue
                if data == b'\x60':
                    reply = bytes([0xa0,protocol])
                elif data in (b'\x70', b'\x71'):
                    protocol = data[0] & 1
                    reply = b'\0'
                elif data[0] in (0x41,0x49):
                    reply = bytes([0xa1])+bytes(8)
                    if data[0]==0x49 and len(data)>=3:
                        reply = reply[:1+int.from_bytes(data[-2:],'little')]
                elif data[0] == 0x52:
                    reply = b'\0'
                elif data[0] >> 4 == 1:
                    continue
                else:
                    reply = b'\x03'
                control.sendall(reply)
    except OSError:
        pass
    finally:
        done.set()
        with contextlib.suppress(OSError):
            interrupt.shutdown(socket.SHUT_RDWR)


@contextlib.contextmanager
def keyboard(address):
    import dbus
    from keyboard_setup import HID, PATH, PROPS, ADAPTER, record
    with contextlib.ExitStack() as stack:
        try:
            bus = dbus.SystemBus(private=True)
            stack.callback(bus.close)
            adapter = dbus.Interface(bus.get_object('org.bluez',PATH),PROPS)
            local = str(adapter.Get(ADAPTER,'Address'))
            peer = bus.get_object('org.bluez',PATH+'/dev_'+address.replace(':','_'))
            if not dbus.Interface(peer,PROPS).Get('org.bluez.Device1','Bonded'):
                raise OSError('Keyboard is not paired')
            manager = dbus.Interface(bus.get_object('org.bluez','/org/bluez'),'org.bluez.ProfileManager1')
            manager.RegisterProfile('/booter/Input', HID, {'ServiceRecord':record(),'RequireAuthentication':True})
        except dbus.DBusException as exc:
            raise OSError('Bluetooth profile unavailable') from exc
        channels = []
        for port in (17,19):
            channel = stack.enter_context(socket.socket(socket.AF_BLUETOOTH, socket.SOCK_SEQPACKET,
                                                        socket.BTPROTO_L2CAP))
            channel.settimeout(8)
            channel.setsockopt(274,4,bytes([2,0]))
            channel.bind((local,0))
            channel.connect((address,port))
            channels.append(channel)
        done = threading.Event()
        worker = threading.Thread(target=control_loop,args=(*channels,done),daemon=True)
        worker.start()
        try:
            channel.sendall(bytes([0xa1])+bytes(8))
            yield channel
        finally:
            done.set()
            worker.join(timeout=1)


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
    attempted = False
    try:
        started = time.monotonic()
        if RECOVERY.is_socket():
            status = 'Restoring the Bluetooth keyboard…'
            if not recover():
                status = 'Bluetooth did not recover. No keys sent. Check the adapter.'
                return
        if not steps:
            status = 'Wake sent. Keyboard ready.'
            return
        status = 'Waiting for the console to boot…'
        time.sleep(max(0,config['delay'] - (time.monotonic() - started)))
        for attempt in range(1,4):
            if setup_ui.read() != config or not supported():
                status = 'Settings or pairing changed. Macro stopped.'
                return
            status = f'Connecting the keyboard · attempt {attempt} of 3'
            try:
                with keyboard(config['console']) as channel:
                    for index,(wait,key) in enumerate(expand(steps),1):
                        status = f'Input {index} · {key}'
                        time.sleep(wait)
                        attempted = True
                        send(channel,key)
                status = 'Inputs sent. Check the console screen.'
                return
            except OSError:
                if attempted or attempt == 3:
                    raise
                status = 'Keyboard unavailable. Retrying in 3 seconds…'
                time.sleep(3)
    except (ValueError, OSError):
        status = ('Input interrupted. Check the TV. No keys were repeated.' if attempted else
                  'Keyboard unavailable. No keys sent. Check pairing and Bluetooth range.')
    finally:
        lock.release()


def wake(data):
    global status
    if active() or not lock.acquire(blocking=False):
        return {'message':'A boot sequence is already running.'}
    started = False
    try:
        steps = read()
        external = EXTERNAL.exists()
        result = setup_ui.wake(data)
        if external and steps and not result['message'].startswith(('Wake stopped.', 'Your PS5 is already on')):
            status = 'Waiting for the console before running your macro.'
            result['message'] += ' ' + status
            result['running'] = True
        if external or result['message'] != 'Wake request accepted.':
            return result
        if not steps and not RECOVERY.is_socket():
            return result
        if steps and not RECOVERY.is_socket() and not supported():
            return {'message':'Wake sent. Pair the server as a keyboard to run your macro.'}
        threading.Thread(target=run,args=(data,steps),daemon=True).start()
        started = True
        return {'message':'Wake sent. Preparing the keyboard.', 'running':True}
    finally:
        if not started:
            lock.release()
