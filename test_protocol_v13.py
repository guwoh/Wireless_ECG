import unittest
from protocol_v13 import *
class TestV13(unittest.TestCase):
 def test_ecg(self):
  r=[(-8388608,8388607,-12,12)]*10
  f=encode(1,0xffffffff,123,r,2)
  self.assertEqual(decode(f),(1,2,0xffffffff,123,r))
 def test_crc(self):
  f=bytearray(encode(2,1,2,[(0,)*9]));f[15]^=1
  with self.assertRaises(ValueError):decode(f)
 def test_stream(self):
  f=encode(1,1,2,[(1,2,3,4)])
  s=Stream();self.assertEqual(list(s.feed(b"junk"+f[:9])),[])
  self.assertEqual(list(s.feed(f[9:]+f)),[f,f])
 def test_power(self):
  r=(90,3900,-150,900,1000,8,7)
  self.assertEqual(decode(encode(3,0,0,[r]))[-1],[r])
 def test_bounds(self):
  with self.assertRaises(ValueError):decode(encode(1,0,0,[(8388608,0,0,0)]))
