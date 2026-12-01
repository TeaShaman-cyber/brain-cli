import unittest
from model import schedules,simulate
from allocation import variant

class AllocationTest(unittest.TestCase):
    def test_baseline(self):
        for s in schedules():
            self.assertEqual(variant(s,False,False),simulate(s))
    def test_unique_alone(self):
        r=variant('ABAABB',True,False)
        self.assertEqual(r['duplicates'],1)
        self.assertEqual(r['mismatches'],1)
    def test_publish_alone(self):
        r=variant('ABABAB',False,True)
        self.assertEqual(r['duplicates'],0)
        self.assertEqual(r['mismatches'],1)
    def test_both(self):
        for s in schedules():
            r=variant(s,True,True)
            self.assertEqual(r['duplicates']+r['mismatches'],0,s)
            self.assertEqual(set(r['paths']),{'main/0','main/1'})
    def test_invalid(self):
        for s in ('','AAAAAA','ABABAX'):
            self.assertRaises(ValueError,variant,s,True,True)

class ReceiptTest(unittest.TestCase):
    def test_exact_census_and_tamper(self):
        from itertools import product
        from replay_allocation import verify_rows
        rows=[dict(schedule=s,unique=u,no_replace=n,**variant(s,u,n))
              for u,n,s in product([False,True],[False,True],schedules())]
        self.assertEqual(len(verify_rows(rows)),4)
        for bad in (rows[:-1],rows+[rows[0]], [dict(rows[0],mismatches=99)]+rows[1:]):
            self.assertRaises(ValueError,verify_rows,bad)
