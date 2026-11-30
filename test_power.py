import unittest,io,csv
from collections import deque
from app import App
from protocol import *
class PowerTests(unittest.TestCase):
    def test_wire(self):
        raw=bytes.fromhex("037b000000504f0fb0ff9001f401080007000000")
        self.assertEqual(raw,encode_power(123,80,3919,-80,400,500,8,7))
        self.assertEqual(decode(raw),(3,123,(80,3919,-80,400,500,8,7)))
    def test_estimate(self):
        p=power_metrics((78,3920,-80,390,500,8,7))
        self.assertAlmostEqual(p["power"],313.6);self.assertAlmostEqual(p["hours"],4.875)
    def test_charging(self):
        self.assertIsNone(power_metrics((80,4000,100,400,500,8,5))["hours"])
    def test_invalid(self):
        self.assertIsNone(power_metrics((0,0,0,0,0,0,0)))
        with self.assertRaises(ValueError):decode(encode_power(0,101,3900,-80,390,500,8,5))
    def test_unconfigured(self):
        p=power_metrics((80,4000,-100,400,500,32,1))
        self.assertIsNone(p["soc"]);self.assertIsNone(p["hours"]);self.assertEqual(p["voltage"],4)
    def test_app_ingest_demo(self):
        a=App.__new__(App);a.seq=0;a.last=None;a.imu_last=None;a.bad=a.gaps=a.imu_gaps=0
        a.series=[deque(maxlen=2500) for _ in range(2)]+[deque(maxlen=500) for _ in range(6)]
        a.power=None;a.power_at=None;a.power_history=deque();a.source="Unknown"
        f=io.StringIO();a.writer=csv.writer(f)
        for _ in range(101):a.synth()
        self.assertEqual(len(a.series[0]),505);self.assertEqual(len(a.series[2]),101)
        self.assertEqual(a.gaps,0);self.assertEqual(a.bad,0);self.assertEqual(len(a.power_history),2)
        self.assertTrue(a.power["synthetic"])
        rows=list(csv.reader(io.StringIO(f.getvalue())))
        self.assertEqual(len(rows),608);self.assertTrue(all(len(row)==20 for row in rows))
        self.assertEqual(rows[0][1],"power");self.assertEqual(rows[0][-1],"Synthetic")
    def test_gap_and_invalid_power(self):
        a=App.__new__(App);a.last=None;a.bad=a.gaps=0;a.writer=None;a.source="Unknown"
        a.series=[deque(maxlen=2500) for _ in range(2)]
        a.power_history=deque()
        a.ingest(encode_ecg(0,[(0,1)]*5));a.ingest(encode_ecg(10,[(0,1)]*5))
        self.assertEqual(a.gaps,5)
        a.ingest(encode_power(15,0,0,0,0,0,0,0));self.assertIsNone(a.power)
if __name__=="__main__":unittest.main()
