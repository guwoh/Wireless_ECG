import unittest
from protocol import decode, encode_ecg, encode_imu
class TestProtocol(unittest.TestCase):
    def test_ecg(self):
        pairs=[(0,4095),(4095,0),(256,1023),(3000,4000),(12,34)]
        self.assertEqual(decode(encode_ecg(4294967294,pairs)),(1,4294967294,pairs))
    def test_imu(self):
        v=(-32768,32767,0,1,-1,16384)
        self.assertEqual(decode(encode_imu(4,v,3)),(2,4,(*v,3)))
    def test_invalid(self):
        for x in [b"",bytes(20)]:
            with self.assertRaises(ValueError):decode(x)
if __name__=="__main__":unittest.main()
