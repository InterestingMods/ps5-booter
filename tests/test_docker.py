import unittest
from unittest.mock import patch, Mock

import docker_radio
import docker_ui


class DockerTests(unittest.TestCase):
    def test_only_lan_servers(self):
        self.assertEqual(docker_ui.server_ip('192.168.1.5'),'192.168.1.5')
        for bad in ('127.0.0.1', '0.0.0.0', '169.254.169.254','1.1.1.1','example.com'):
            with self.assertRaises(ValueError):
                docker_ui.server_ip(bad)

    @patch.object(docker_radio.subprocess, 'run')
    def test_check_adapter(self, run):
        run.return_value = Mock(stdout='addr XX manufacturer 305 class 0\ncurrent settings: powered ssp')
        self.assertTrue(docker_radio.detect()['available'])
        run.return_value.stdout = 'addr XX manufacturer 305 class 0\ncurrent settings: ssp'
        self.assertFalse(docker_radio.detect()['available'])
        run.return_value.stdout = 'addr XX manufacturer 2 class 0\ncurrent settings: powered ssp'
        self.assertTrue(docker_radio.detect()['available'])
        run.return_value.stdout = 'addr XX manufacturer 1 class 0\ncurrent settings: powered'
        self.assertFalse(docker_radio.detect()['available'])
        run.side_effect = FileNotFoundError()
        self.assertFalse(docker_radio.detect()['available'])
