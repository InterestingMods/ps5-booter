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
