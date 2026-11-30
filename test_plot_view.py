import unittest
from plot_view import axis_range
class PlotRangeTests(unittest.TestCase):
    def test_constant(self):
        lo,hi=axis_range([[16384]*8],(-32768,32767),True)
        self.assertLess(lo,16384);self.assertGreater(hi,16384)
    def test_nan_empty(self):
        self.assertEqual(axis_range([[float("nan")]],(0,4095),True),(0,4095))
    def test_full_scale(self):
        self.assertEqual(axis_range([[3,4]],(0,4095),False),(0,4095))
    def test_multi_axis(self):
        lo,hi=axis_range([[-400,500],[0,16384]],(-32768,32767),True)
        self.assertLessEqual(lo,-400);self.assertGreaterEqual(hi,16384)
