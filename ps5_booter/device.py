"""Optional Home Assistant MQTT device for the Bridge app."""
import http.client
import json
import os
import queue
import threading
import time
import urllib.request

ROOT = 'ps5_booter/bridge'
AVAILABILITY = ROOT + '/availability'
COMMAND = ROOT + '/wake'
STATE = ROOT + '/power'
status = 'Looking for Home Assistant’s MQTT broker…'


def broker():
    request = urllib.request.Request('http://supervisor/services/mqtt',
        headers={'Authorization':'Bearer ' + os.environ['SUPERVISOR_TOKEN']})
    with urllib.request.urlopen(request, timeout=5) as response:
        return json.load(response)['data']


def discover(client):
    device = dict(identifiers=['ps5_booter_bridge'], name='PS5 Booter',
                  manufacturer='InterestingMods', model='Bridge')
    entities = {
        'button': dict(name='Turn on', command_topic=COMMAND, payload_press='PRESS',
                       icon='mdi:power'),
        'sensor': dict(name='Console status', state_topic=STATE,
                       icon='mdi:controller', expire_after=120)
    }
    for kind, config in entities.items():
        uid = 'ps5_booter_bridge_' + kind
        config.update(unique_id=uid, device=device, availability_topic=AVAILABILITY)
        client.publish(f'homeassistant/{kind}/{uid}/config', json.dumps(config), retain=True, qos=1)


def session(settings, power, wake):
    import paho.mqtt.client as mqtt
    global status
    commands = queue.Queue(maxsize=1)
    connected = threading.Event()
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, reconnect_on_failure=False)
    if settings.get('username'):
        client.username_pw_set(settings['username'], settings.get('password'))
    if settings.get('ssl'):
        client.tls_set()
    client.will_set(AVAILABILITY, 'offline', retain=True, qos=1)

    def on_connect(client, userdata, flags, code, properties):
        if code.is_failure:
            return
        client.subscribe([(COMMAND,0), ('homeassistant/status',0)])
        discover(client)
        connected.set()

    def message(client, userdata, msg):
        if msg.topic == 'homeassistant/status' and msg.payload == b'online':
            discover(client)
        if msg.topic == COMMAND and msg.payload == b'PRESS' and not msg.retain:
            if commands.empty():
                commands.put_nowait(True)

    client.on_connect = on_connect
    client.on_message = message
    client.connect(settings['host'], int(settings['port']), keepalive=30)
    client.loop_start()
    try:
        if not connected.wait(10):
            raise OSError('Broker unavailable')
        fast_until = 0
        while client.is_connected():
            try:
                value = power()
                client.publish(STATE, value, retain=True)
                available = True
                status = 'PS5 Booter is connected to MQTT. Find it under Settings → Devices & services → MQTT.'
            except (OSError, ValueError, KeyError, http.client.HTTPException):
                available = False
                status = 'MQTT connected. Finish console setup and check the server connection.'
            client.publish(AVAILABILITY, 'online' if available else 'offline', retain=True, qos=1)
            try:
                commands.get(timeout=5 if time.monotonic()<fast_until else 15)
            except queue.Empty:
                continue
            if available and client.is_connected():
                print('PS5 Booter:', wake())
                fast_until = time.monotonic() + 60
    finally:
        if client.is_connected():
            client.publish(AVAILABILITY, 'offline', retain=True, qos=1).wait_for_publish(2)
        client.disconnect()
        client.loop_stop()


def run(power, wake):
    global status
    while True:
        try:
            session(broker(), power, wake)
        except (KeyError, ValueError, OSError, RuntimeError, http.client.HTTPException):
            pass
        status = 'For a dashboard device, start the Mosquitto broker app and configure MQTT under Settings → Devices & services. Bridge retries automatically.'
        time.sleep(30)
