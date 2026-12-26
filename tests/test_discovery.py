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
