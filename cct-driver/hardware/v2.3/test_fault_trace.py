import io
import unittest
from fault_trace import SIGNALS, analyze


def trace(*samples):
    rows = [",".join(["time_s", *SIGNALS])]
    for time, mask in samples:
        rows.append(",".join([str(time), *("0" if mask & (1 << i) else "1" for i in range(8))]))
    return analyze(io.StringIO("\n".join(rows)))


class TestTrace(unittest.TestCase):
    def test_all_masks(self):
        for mask in range(64):
            r = trace((-1,0),(0,mask),(0.000001,mask | 64),(0.001001,128),(1,128))
            self.assertEqual(r["earliest_channels"], [i+1 for i in range(6) if mask & (1<<i)])
            self.assertEqual(r["shared_to_disable_us"],1000)
            self.assertEqual(bool(r["flags"]), mask.bit_count()!=1)

    def test_order(self):
        r = trace((0,0),(1,128),(2,193),(3,0))
        self.assertEqual(set(r["flags"]),{"enable_returned","disable_before_shared","branch_not_before_disable"})
        self.assertIn("no_disable_edge",trace((0,0),(1,66))["flags"])
        self.assertEqual(trace((0,0),(1,8),(2,75),(3,128))["earliest_channels"],[4])

    def test_invalid(self):
        for samples in [[],[(0,1)],[(0,0),(0,1)],[(0,0),(float("nan"),1)]]:
            with self.assertRaises(ValueError):
                trace(*samples)
