import unittest
from unittest.mock import patch, Mock
import controller_scan as scan


class DiscoveryTest(unittest.TestCase):
    def test_only_controller_candidates_seen_during_inquiry(self):
        def entry(index,name,**extra):
            address='02:00:00:00:00:'+str(index).zfill(2)
            return {scan.DEVICE:dict(Name=name,Address=address,**extra)}
        path=scan.ADAPTER+'/dev_'
        found=scan.candidates({
            path+'1':entry(1,'DualSense Wireless Controller'),
            path+'2':entry(2,'Wireless Controller'),
            path+'3':entry(3,'DualSense Edge Wireless Controller',RSSI=-42),
            path+'4':entry(4,'Headphones',RSSI=-20),
            path+'5':{scan.DEVICE:dict(Name='DualSense',Address='invalid')},
            '/org/bluez/hci1/dev_6':entry(6,'DualSense'),
        },{path+'2',path+'3'})
        self.assertEqual(set(found),{'02:00:00:00:00:01','02:00:00:00:00:03'})

    def test_always_stops_own_discovery_session(self):
        dbus=Mock()
        adapter=Mock()
        objects=Mock()
        objects.GetManagedObjects.side_effect=[{},OSError]
        dbus.Interface.side_effect=[adapter,objects]
        inquiry=scan.Scan()
        with patch.dict('sys.modules',dbus=dbus),patch.object(inquiry.stop,'wait',return_value=False):
            inquiry.run()
        self.assertTrue(inquiry.done.is_set())
        self.assertTrue(inquiry.error)
        self.assertEqual([m[0] for m in adapter.method_calls],
                         ['SetDiscoveryFilter','StartDiscovery','StopDiscovery'])
        dbus.SystemBus.return_value.close.assert_called_once()
