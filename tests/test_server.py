import unittest
from unittest.mock import patch, Mock
import json
from io import BytesIO
import setup_ui
import server_wake as radio
from ps5_booter.ingress import Ingress

CONSOLE = '02:00:00:00:00:01'
PAD = '02:00:00:00:00:02'
LOCAL = '02:00:00:00:00:03'


class Server(unittest.TestCase):
    def test_validation(self):
        data = dict(ip='192.168.1.9', delay=20, console=CONSOLE, controller=PAD)
        self.assertEqual(setup_ui.validate(data), data)
        for changes in (dict(ip='127.0.0.1'), dict(delay=-1), dict(console=PAD), dict(controller='invalid')):
            with self.assertRaises(ValueError):
                setup_ui.validate({**data, **changes})

    def test_address_restored_after_error(self):
        with patch.object(radio.subprocess,'run',return_value=Mock(stdout='')), \
             patch.object(radio,'open_raw_socket'), \
             patch.object(radio,'command',return_value=bytes.fromhex('097e010931011961')), \
             patch.object(radio,'read_bdaddr',return_value=LOCAL), \
             patch.object(radio,'create_connection',side_effect=TimeoutError), \
             patch.object(radio,'set_address') as write:
            with self.assertRaises(TimeoutError):
                radio.wake(CONSOLE,PAD)
            self.assertEqual([c.args[1] for c in write.call_args_list],[PAD, LOCAL])

    def test_vendor_write_command(self):
        sock = object()
        for vendor, ocf in ((15, 0x001), (305, 0x001), (2, 0x031)):
            with patch.object(radio,'command') as command, \
                 patch.object(radio,'read_bdaddr',return_value=PAD), \
                 patch.object(radio.time,'sleep'):
                radio.set_address(sock, PAD, vendor)
                self.assertEqual(command.call_args_list[0].args, (sock, 0x3F, ocf, radio.mac_to_bytes(PAD)))
                self.assertEqual(command.call_args_list[1].args, (sock, 0x03, radio.OCF_RESET))

    def test_unsupported_chip(self):
        with patch.object(radio.subprocess,'run',return_value=Mock(stdout='')), \
             patch.object(radio,'open_raw_socket'), \
             patch.object(radio,'command',return_value=bytes.fromhex('097e01090a001961')), \
             patch.object(radio,'set_address') as write:
            with self.assertRaisesRegex(RuntimeError,'Intel'):
                radio.wake(CONSOLE,PAD)
            write.assert_not_called()

    def test_intel_wake_restores_address(self):
        with patch.object(radio.subprocess,'run',return_value=Mock(stdout='')), \
             patch.object(radio,'open_raw_socket'), \
             patch.object(radio,'command',return_value=bytes.fromhex('0a0001080200aaaa')), \
             patch.object(radio,'read_bdaddr',return_value=LOCAL), \
             patch.object(radio,'create_connection',return_value=(0,None)), \
             patch.object(radio,'set_address') as write:
            self.assertEqual(radio.wake(CONSOLE,PAD),'Wake request accepted.')
            self.assertEqual([c.args[1:] for c in write.call_args_list],[(PAD,2),(LOCAL,2)])

    def test_self_test_restores_address(self):
        with patch.object(radio,'require_idle'), \
             patch.object(radio.subprocess,'run') as run, \
             patch.object(radio.time,'sleep'), \
             patch.object(radio,'open_raw_socket'), \
             patch.object(radio,'command',return_value=bytes.fromhex('0a0001080200aaaa')), \
             patch.object(radio,'read_bdaddr',return_value=LOCAL), \
             patch.object(radio,'set_address') as write:
            self.assertTrue(radio.self_test().startswith('OK. Manufacturer 2'))
            temporary, restored = [c.args[1:] for c in write.call_args_list]
            self.assertNotEqual(temporary[0], LOCAL)
            self.assertEqual(restored, (LOCAL, 2))
            radio.validate_address(temporary[0])
            self.assertEqual([c.args[0][-1] for c in run.call_args_list], ['off','on'])

    def test_ha_proxy(self):
        req = Mock(command='POST',path='/check',client_address=('172.30.32.2',8000),
                   headers={'Content-Type':'application/json','Content-Length':'2'},
                   rfile=BytesIO(b'{}'), wfile=BytesIO())
        options = json.dumps(dict(pi_address='192.168.1.10',password='a'*20))
        with patch('ps5_booter.ingress.Path.read_text',return_value=options), \
             patch('ps5_booter.ingress.http.client.HTTPConnection') as client:
            response = client.return_value.getresponse.return_value
            response.status = 200
            response.read.return_value = b'{}'
            Ingress.proxy(req)
            self.assertEqual(req.wfile.getvalue(),b'{}')
            self.assertEqual(client.return_value.request.call_args.args[:3], ('POST','/check',b'{}'))
            req.client_address = ('192.168.1.2',8000)
            Ingress.proxy(req)
            req.send_error.assert_called_once_with(403)
