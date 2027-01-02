import importlib.util
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

import setup_ui

MAC = '02:00:00:00:00:01'
RADIO = '/org/bluez/hci0'


class Readiness(unittest.TestCase):
    def setUp(self):
        self.adapter = {'Powered':True, 'Alias':'PS5 Booter Keyboard', 'Class':0x250540}
        self.objects = {RADIO:{'org.bluez.Adapter1':self.adapter}}
        self.enterContext(patch.object(setup_ui, '_bluez_objects', return_value=self.objects))
        self.enterContext(patch.object(setup_ui, 'read', return_value={'console':MAC}))

    def test_adapter_and_class(self):
        self.assertFalse(setup_ui.keyboard_status(True)['problem'])
        self.assertFalse(setup_ui.keyboard_status(True)['warning'])
        self.adapter['Class'] = 0x000580
        result = setup_ui.keyboard_status(True)
        self.assertIn('keyboard class', result['warning'])
        self.assertFalse(result['problem'])

    def test_blockers(self):
        self.assertIn('off', setup_ui.keyboard_status(False)['problem'])
        for field, value, reason in [('Powered',False,'Turn on'), ('Alias','Pi','profile'),
                                     ('Pairable',True,'Close'), ('Discoverable',True,'Close')]:
            with patch.dict(self.adapter, {field:value}):
                self.assertIn(reason, setup_ui.keyboard_status(True)['problem'])
        self.objects.clear()
        self.assertIn('hci0', setup_ui.keyboard_status(True)['problem'])

    def test_ignore_other_radio(self):
        device = {'org.bluez.Device1':dict(Address=MAC, Paired=True, Alias='PS5')}
        self.objects['/org/bluez/hci1/dev_01'] = device
        self.assertFalse(setup_ui.keyboard_status(True)['paired'])
        self.objects[RADIO+'/dev_01'] = device
        self.assertTrue(setup_ui.keyboard_status(True)['paired'])
        self.assertEqual(setup_ui.keyboard_status(True)['consoles'], [MAC])


class Helper(unittest.TestCase):
    def setUp(self):
        # Load the Linux-only agent without a local BlueZ daemon.
        dbus = MagicMock()
        dbus.service.Object = object
        dbus.service.method.side_effect = lambda *a, **kw: lambda fn: fn
        spec = importlib.util.spec_from_file_location('agent', Path(__file__).resolve().parents[1]/'keyboard_setup.py')
        self.helper = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {'dbus':dbus, 'dbus.service':dbus.service,
                                      'dbus.mainloop.glib':Mock(), 'gi.repository':Mock()}):
            spec.loader.exec_module(self.helper)

    def test_classic(self):
        with patch.object(self.helper.subprocess, 'run') as run:
            for mode in ('br/edr le', 'bredr', 'unknown'):
                run.return_value.stdout = 'current settings: powered '+mode
                self.helper.check_classic()
            run.return_value.stdout = 'supported settings: br/edr le\ncurrent settings: powered le'
            with self.assertRaisesRegex(ValueError, 'Low Energy'):
                self.helper.check_classic()

    def test_late_code_has_time_for_confirmation(self):
        agent = self.helper.Agent.__new__(self.helper.Agent)
        agent.loop = Mock()
        agent.submitted = True
        agent.discovery_timeout()
        agent.loop.quit.assert_not_called()
        self.helper.GLib.timeout_add_seconds.assert_called_once_with(6, agent.finish, 'timeout')
        agent.submitted = False
        agent.discovery_timeout()
        agent.loop.quit.assert_called_once()

    def test_mismatch(self):
        agent = self.helper.Agent.__new__(self.helper.Agent)
        agent.expected, agent.peer, agent.loop = MAC, None, Mock()
        with patch.object(self.helper,'reject',side_effect=ValueError), self.assertRaises(ValueError):
            agent.check(RADIO+'/dev_02_00_00_00_00_02')
        self.assertEqual(agent.outcome,'error')
        self.assertIn('address',agent.message)
        self.assertNotIn(MAC,agent.message)
