#!/usr/bin/env python3
"""Print a USB-connected DualSense's Bluetooth address and the console it is paired with.

Read-only: it asks the controller for its pairing report and changes nothing.
Run with sudo while the controller is plugged in by USB.
"""
import fcntl
from pathlib import Path

MODELS = {'00000CE6': 'DualSense', '00000DF2': 'DualSense Edge'}
PAIRING_INFO, SIZE = 0x09, 20
HIDIOCGFEATURE = (3 << 30) | (SIZE << 16) | (ord('H') << 8) | 0x07


def mac(data):
    return ':'.join(f'{b:02X}' for b in reversed(data))


found = False
for node in sorted(Path('/sys/class/hidraw').glob('hidraw*')):
    uevent = dict(line.split('=', 1) for line in (node/'device/uevent').read_text().splitlines() if '=' in line)
    bus, vendor, product = (uevent.get('HID_ID', '::').split(':') + ['', ''])[:3]
    if bus != '0003' or vendor != '0000054C' or product not in MODELS:
        continue
    found = True
    buf = bytearray(SIZE)
    buf[0] = PAIRING_INFO
    with open(f'/dev/{node.name}', 'rb+', buffering=0) as dev:
        fcntl.ioctl(dev, HIDIOCGFEATURE, buf)
    controller, console = mac(buf[1:7]), mac(buf[10:16])
    linux = uevent.get('HID_UNIQ', '').upper()
    print(f'{MODELS[product]} on /dev/{node.name}')
    print(f'  Controller Bluetooth address: {controller}' + ('  (matches Linux)' if linux == controller else f'  (Linux says {linux or "nothing"})'))
    print(f'  Paired PS5 Bluetooth address: {console}')
if not found:
    raise SystemExit('No DualSense found on USB. Use a data cable and plug it straight into this computer.')
