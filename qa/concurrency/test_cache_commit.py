import unittest
from cache_commit import schedules, simulate, verify

class CacheCommitTest(unittest.TestCase):
    def test_census(self):
        self.assertEqual(len(set(schedules())),70)
    def test_controls(self):
        for mode in ('stale','reread','serialized'):
            self.assertEqual(simulate('AAAABBBB',mode),['A','B','seed'])
    def test_reread_not_enough(self):
        self.assertEqual(simulate('ABABABAB','reread'),['B','seed'])
    def test_serialized(self):
        for s in schedules():
            self.assertEqual(simulate(s,'serialized'),['A','B','seed'])
    def test_invalid(self):
        with self.assertRaises(ValueError):simulate('AB','serialized')
    def test_receipt(self):
        rows=[dict(mode=m,schedule=s,keys=simulate(s,m)) for m in ('stale','reread','serialized') for s in schedules()]
        self.assertEqual(sum(verify(rows).values()),sum(r['keys']!=['A','B','seed'] for r in rows))
        for bad in (rows[:-1],rows+[rows[0]],[dict(rows[0],keys=[])]+rows[1:]):
            with self.assertRaises(ValueError):verify(bad)
