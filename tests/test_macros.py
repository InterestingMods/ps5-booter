import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock
import json

import macros
from ps5_booter import device


class MacroTest(unittest.TestCase):
    def test_media_route(self):
        steps = macros.expand(macros.PRESET)
        self.assertEqual(len(steps),19)
        self.assertEqual([k for w,k in steps], ['enter','enter','up','right','enter'] +
                         ['right']*5 + ['enter','down'] + ['right']*5 + ['enter','enter'])
        self.assertEqual(sum(w for w,k in steps),24)

    def test_edit(self):
        with tempfile.TemporaryDirectory() as root, patch('setup_ui.DATA', Path(root)):
            macros.save(macros.PRESET[:2])
            self.assertEqual(macros.read(), macros.PRESET[:2])
            macros.save([])
            self.assertEqual(macros.read(), [])

    def test_invalid(self):
        for rows in [[dict(key=k,count=n,wait=w)] for k,n,w in [
                ('shell',1,0), ('up',0,0), ('left',True,1), ('escape',1,61)]]:
            with self.assertRaises(ValueError):
                macros.validate(rows)
        with self.assertRaises(ValueError):
            macros.validate(macros.PRESET*4)

    @patch('macros.setup_ui.wake',return_value={'message':'Your PS5 is already on.'})
    @patch('macros.read',return_value=macros.PRESET)
    @patch('macros.threading.Thread')
    def test_skip_on(self, thread, read, wake):
        macros.wake({})
        thread.assert_not_called()

    def test_device(self):
        client=Mock()
        device.discover(client)
        button,sensor=[json.loads(call.args[1]) for call in client.publish.call_args_list]
        self.assertEqual(button['device'],sensor['device'])
        self.assertEqual(button['command_topic'],device.COMMAND)
        self.assertEqual(sensor['state_topic'],device.STATE)
        self.assertNotIn('password',json.dumps(button))

class RecoveryTest(unittest.TestCase):
    @patch('macros.time.sleep')
    @patch('macros.setup_ui.read',return_value={'delay':20,'console':'test'})
    @patch('macros.supported',return_value=True)
    @patch('macros.keyboard')
    @patch('macros.send')
    def test_recover_before_input(self, send, keyboard, supported, read, sleep):
        from contextlib import nullcontext
        keyboard.side_effect=[TimeoutError, nullcontext('keyboard')]
        macros.lock.acquire()
        macros.run(read(),macros.PRESET)
        self.assertEqual(keyboard.call_count,2)
        self.assertEqual(send.call_count,19)
        self.assertFalse(macros.lock.locked())

    @patch('macros.time.sleep')
    @patch('macros.setup_ui.read',return_value={'delay':20,'console':'test'})
    @patch('macros.supported',return_value=True)
    @patch('macros.keyboard')
    @patch('macros.send',side_effect=[None,OSError])
    def test_no_replay(self, send, keyboard, supported, read, sleep):
        macros.lock.acquire()
        macros.run(read(),macros.PRESET)
        self.assertEqual(keyboard.call_count,1)
        self.assertEqual(send.call_count,2)
        self.assertIn('interrupted',macros.status)
        self.assertFalse(macros.lock.locked())


class BootDelayTest(unittest.TestCase):
    def test_delay_changes_keep_console_settings(self):
        import setup_ui
        with tempfile.TemporaryDirectory() as root, patch('setup_ui.DATA', Path(root)), \
                patch('setup_ui.CONFIG', Path(root)/'setup.json'):
            self.assertEqual(setup_ui.read()['delay'],20)
            settings = setup_ui.save(dict(ip='192.168.1.7',delay=20,
                console='02:00:00:00:00:01',controller='02:00:00:00:00:02'))
            for seconds in (1,180,28,20):
                setup_ui.save_delay(seconds)
                self.assertEqual(setup_ui.read(),dict(settings, delay=seconds))
            for invalid in (0,181,True,2.5,'20',None):
                with self.assertRaises(ValueError):
                    setup_ui.save_delay(invalid)
                self.assertEqual(setup_ui.read(),settings)


class RadioRecovery(unittest.TestCase):
    @patch('macros.RECOVERY')
    @patch('macros.recover',return_value=False)
    @patch('macros.keyboard')
    def test_failed_recovery_stops_before_input(self, keyboard, recover, endpoint):
        endpoint.is_socket.return_value=True
        macros.lock.acquire()
        macros.run({'delay':20},macros.PRESET)
        recover.assert_called_once()
        keyboard.assert_not_called()
        self.assertFalse(macros.active())

    def test_keyboard_control(self):
        import socket, threading
        a,b=socket.socketpair()
        c,d=socket.socketpair()
        with a,b,c,d:
            b.settimeout(2)
            done=threading.Event()
            worker=threading.Thread(target=macros.control_loop,args=(a,c,done),daemon=True)
            worker.start()
            for request,reply in [(b'\x70',b'\0'),(b'\x60',b'\xa0\0'),(b'\x41',b'\xa1'+bytes(8))]:
                b.sendall(request)
                self.assertEqual(b.recv(12),reply)
            b.sendall(b'\x15')
            self.assertTrue(done.wait(2))
            worker.join(1)
