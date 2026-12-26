import json
import unittest
from unittest.mock import Mock, patch

from ps5_booter.ingress import dashboard_commands, dashboard_wake


class Dashboard(unittest.TestCase):
    @patch('ps5_booter.ingress.server')
    def test_saved_setup_only(self, server):
        conn = Mock()
        server.return_value = conn, {}
        setup = dict(ip='192.168.1.5', console='console', controller='pad', delay=20)
        conn.getresponse.return_value.status = 200
        conn.getresponse.return_value.read.side_effect = [
            json.dumps(setup).encode(), b'{"message":"accepted"}']
        self.assertEqual(dashboard_wake(), 'accepted')
        conn.request.assert_called_with('POST', '/wake', json.dumps(setup).encode(), {})
        conn.close.assert_called_once()

    @patch('ps5_booter.ingress.server')
    def test_no_wake_without_setup(self, server):
        conn = Mock()
        server.return_value = conn, {}
        conn.getresponse.return_value.status = 200
        conn.getresponse.return_value.read.return_value = b'{}'
        self.assertIn('Finish setup', dashboard_wake())
        conn.request.assert_called_once_with('GET', '/setup', headers={})

    @patch('ps5_booter.ingress.dashboard_wake')
    def test_only_explicit_wake_and_no_double_taps(self, wake):
        with patch('builtins.print'):
            dashboard_commands(['bad', '{"command":"wake","ip":"other"}', '{"command":"wake"}', '{"command":"wake"}'])
        wake.assert_called_once_with()
