import unittest
from unittest.mock import patch
import console_state as cs


class Discovery(unittest.TestCase):
    def test_discovery(self):
        with patch.object(cs.socket, 'socket') as socket, patch.object(cs.subprocess, 'run') as ping:
            fake = socket.return_value.__enter__.return_value
            for code, expected in ((200,'on'), (620,'standby')):
                fake.recv.return_value = f'HTTP/1.1 {code} OK\nhost-type:PS5\n'.encode()
                self.assertEqual(cs.state('192.168.1.9'), expected)
            fake.connect.assert_called_with(('192.168.1.9',9302))
            ping.assert_not_called()

    def test_unreachable_is_ambiguous(self):
        with patch.object(cs.socket,'socket',side_effect=TimeoutError), patch.object(cs.subprocess,'run') as ping:
            ping.return_value.returncode = 0
            self.assertEqual(cs.state('192.168.1.9'),'reachable')
            ping.return_value.returncode = 1
            self.assertEqual(cs.state('192.168.1.9'),'off or unreachable')


class WakeGuard(unittest.TestCase):
    @patch('setup_ui.socket.socket')
    @patch('setup_ui.power')
    @patch('setup_ui.read')
    def test_active_console_never_reaches_wake_worker(self, read, power, worker):
        import setup_ui
        config = dict(ip='192.168.1.5', delay=20, console='02:00:00:00:00:01',
                      controller='02:00:00:00:00:02')
        read.return_value = config
        for state in ('on', 'connected via Bluetooth'):
            power.return_value = state
            self.assertEqual(setup_ui.wake(config), {'message':'Your PS5 is already on.'})
        worker.assert_not_called()
