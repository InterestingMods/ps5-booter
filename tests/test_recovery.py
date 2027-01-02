"""Exercise the installed Pi helper without touching Bluetooth or systemd."""
import io
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

loader = SourceFileLoader('recovery', str(Path(__file__).resolve().parents[1] / 'recover-keyboard'))
helper = module_from_spec(spec_from_loader(loader.name, loader))
loader.exec_module(helper)
MAC = '02:00:00:00:00:01'


class Recovery(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.device = root / 'device'
        self.device.mkdir()
        self.port = root / helper.PORT
        self.port.symlink_to(self.device)
        profile = root / 'profile'
        profile.touch()
        self.enterContext(patch.multiple(helper, DRIVER=root, DEVICE=self.device, PROFILE=profile))
        self.logs = self.enterContext(patch('sys.stderr', new_callable=io.StringIO))
        self.enterContext(patch.object(helper.time, 'sleep'))
        self.enterContext(patch.object(helper.subprocess, 'run', side_effect=self.execute))
        self.calls = []
        self.responses = {}
        self.clock = self.enterContext(patch.object(helper.time, 'monotonic', return_value=0))

    def execute(self, args, **kwargs):
        self.assertEqual(kwargs['input'], '\n')
        self.assertEqual(kwargs['timeout'], 5)
        operation = args[3] if args[0].endswith('/btmgmt') else args[1]
        self.calls.append(operation)
        default = {'info':'hci0: Primary controller\n addr '+MAC+' version 9',
                   'show':'Powered: yes'}.get(operation, '')
        values = self.responses.get(operation, [])
        value = values.pop(0) if values else default
        if isinstance(value, Exception):
            raise value
        return subprocess.CompletedProcess(args, 0, stdout=value)

    def test_transient_errors_retry_only_failed_stage(self):
        self.responses = {'con':['busy', 'busy'], 'stop':[subprocess.CalledProcessError(1, ['systemctl'])],
                          'show':[subprocess.TimeoutExpired(['bluetoothctl', 'show', MAC], 5), 'Powered: no'],
                          'connectable':[subprocess.CalledProcessError(1, ['btmgmt'])]}
        helper.recover()
        self.assertEqual(self.calls.count('stop'), 2)
        self.assertEqual(self.calls.count('start'), 1)
        self.assertEqual(self.calls.count('connectable'), 2)
        self.assertEqual(self.calls[-1], 'show')
        self.assertIn('bluetoothctl timed out', self.logs.getvalue())
        self.assertNotIn(MAC, self.logs.getvalue())

    def test_busy_radio_is_never_reset(self):
        self.responses['con'] = ['active link'] * 7
        with self.assertRaisesRegex(RuntimeError, 'idle'):
            helper.recover()
        self.assertNotIn('stop', self.calls)

    def test_wrong_uart(self):
        self.port.unlink()
        with self.assertRaisesRegex(RuntimeError, 'read hci0'):
            helper.recover()
        self.assertEqual(self.calls, [])

    def test_address_must_still_match_after_reset(self):
        self.responses['info'] = ['addr '+MAC]*2 + ['addr 02:00:00:00:00:02']*12
        with self.assertRaisesRegex(RuntimeError, 'verify address'):
            helper.recover()
        self.assertNotIn('connectable', self.calls)
        self.assertEqual(self.calls[-1], 'start')

    def test_power_drops_before_ready(self):
        self.responses['show'] = ['Powered: yes'] + ['Powered: no']*3
        with self.assertRaisesRegex(RuntimeError, 'final adapter check'):
            helper.recover()

    def test_bind_failure_restores_daemon(self):
        with patch.object(helper, 'bind', side_effect=OSError(16, 'busy')) as bind:
            with self.assertRaisesRegex(RuntimeError, 'bind UART'):
                helper.recover()
        self.assertEqual(bind.call_count, 5)
        self.assertEqual(self.calls[-1], 'start')

    def test_time_limit_reserves_cleanup(self):
        self.clock.side_effect = [0, 1, 2, 3] + [64]*10
        with self.assertRaisesRegex(RuntimeError, 'time limit'):
            helper.recover()
        self.assertEqual(self.calls[-2:], ['stop', 'start'])
