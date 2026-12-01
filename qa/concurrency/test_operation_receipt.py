import unittest
from itertools import product
from operation_receipt import oracle, STRATEGIES, PHASES

class ReceiptModel(unittest.TestCase):
    def test_atomic_before_commit(self):
        for phase in ('after_first','before_commit'):
            x=oracle('atomic',phase,3)
            self.assertEqual(x['crash'],[0,None])
            self.assertEqual(x['final'],[13,[3,13]])
    def test_atomic_after_commit(self):
        x=oracle('atomic','after_commit',3)
        self.assertEqual(x['final'],[13,[3,3]])
        self.assertEqual(x['outcome'],['replayed',3])
    def test_split_counterexamples(self):
        self.assertEqual(oracle('effect_first','after_first',3)['final'],[16,[3,16]])
        self.assertEqual(oracle('receipt_first','after_first',3)['final'],[10,[3,3]])
    def test_id_conflict(self):
        x=oracle('atomic','after_commit',4)
        self.assertEqual(x['outcome'],['conflict',None])
        self.assertEqual(x['final'],[13,[3,3]])
    def test_all_atomic(self):
        for phase,delta in product(PHASES,(3,4)):
            x=oracle('atomic',phase,delta)
            self.assertEqual(x['final'][0],10+x['final'][1][0])
    def test_census(self):
        self.assertEqual(len(list(product(STRATEGIES,PHASES,(3,4),('delete','wal')))),36)
