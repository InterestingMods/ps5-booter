import json
import socket
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch, Mock
from io import BytesIO

from pairing import Pairing
from ps5_booter.usb import controllers
from ps5_booter.ingress import Ingress

ADDRESS = '02:00:00:00:00:01'


class UsbDetection(unittest.TestCase):
    def test_usb_only_deduplicated(self):
        with tempfile.TemporaryDirectory() as root:
            for number, (bus, product, address) in enumerate([
                    ('0003','0ce6',ADDRESS),('0003','0ce6',ADDRESS),
                    ('0005','0ce6','02:00:00:00:00:02'), ('0003','0df2','invalid'),
                    ('0003','1234','02:00:00:00:00:03')]):
                device = Path(root) / f'input{number}'
                (device / 'id').mkdir(parents=True)
                for key, value in [('id/vendor','054c'), ('id/product',product),
                                   ('id/bustype',bus),('uniq',address)]:
                    (device/key).write_text(value+'\n')
            self.assertEqual(controllers(Path(root)), [
                dict(model='DualSense', source='Bluetooth server', address=ADDRESS)])

    def test_ingress_usb(self):
        req = Mock(command='GET',path='/controllers',client_address=('172.30.32.2',8000),
                   headers={},wfile=BytesIO())
        options = json.dumps(dict(pi_address='192.168.1.10',password='a'*20))
        with patch('ps5_booter.ingress.Path.read_text',return_value=options), \
             patch('ps5_booter.ingress.controllers',return_value=[{'address':ADDRESS}]), \
             patch('ps5_booter.ingress.http.client.HTTPConnection') as client:
            response = client.return_value.getresponse.return_value
            response.status = 200
            response.read.return_value = b'{"devices":[]}'
            Ingress.proxy(req)
            self.assertEqual(json.loads(req.wfile.getvalue()),{'devices':[{'address':ADDRESS}]})


class Session(unittest.TestCase):
    def setUp(self):
        root = self.enterContext(tempfile.TemporaryDirectory())
        path = root+'/pair'
        server = self.enterContext(socket.socket(socket.AF_UNIX))
        server.bind(path)
        server.listen(1)
        self.agent = Pairing(path)
        self.token = self.agent.start('')['token']
        self.peer = self.enterContext(server.accept()[0])
        self.peer.settimeout(2)
        self.assertEqual(self.peer.recv(256),b'\n')

    def event(self, phase):
        self.peer.sendall(json.dumps({'phase':phase}).encode()+b'\n')
        for _ in range(100):
            current = self.agent.request(dict(action='status',token=self.token))
            if current['phase']==phase:
                return current
            time.sleep(.01)
        self.fail('Missing pairing event '+phase)

    def test_code_only_on_request(self):
        with self.assertRaises(ValueError):
            self.agent.start('')
        data = dict(action='code', token=self.token, code='012345')
        with self.assertRaises(ValueError):
            self.agent.request(data)
        with patch('pairing.time.monotonic',return_value=100):
            self.assertEqual(self.event('code')['seconds'],25)
        with patch('pairing.time.monotonic',return_value=108):
            self.assertEqual(self.agent.request(dict(action='status',token=self.token))['seconds'],17)
        for bad in (dict(code='12345'),dict(code='1234567'),dict(token='other')):
            with self.assertRaises(ValueError):
                self.agent.request({**data, **bad})
        self.agent.request(data)
        self.assertEqual(self.peer.recv(256),b'012345\n')
        with self.assertRaises(ValueError):
            self.agent.request(data)
        self.assertEqual(self.event('paired'),{'phase':'paired'})
        self.assertNotIn('012345',repr(self.agent.__dict__))

    def test_timeout(self):
        self.event('timeout')
        self.assertFalse(self.agent.active())

    def test_cancel(self):
        self.event('waiting')
        self.agent.request(dict(action='cancel',token=self.token))
        self.assertEqual(self.peer.recv(1),b'')
        self.event('cancelled')
        self.assertFalse(self.agent.active())
