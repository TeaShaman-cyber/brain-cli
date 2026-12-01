import json,unittest
from pathlib import Path
from generate_relational import generate

class RelationObligations(unittest.TestCase):
    def test_fixture(self):
        a=dict(function='f',header=1,phi='y',value='next',bits=64,lower=-1,upper=2**63-2,
               latches=[dict(pred=2,post={'upper':2**63-2}),dict(pred=3,post={'upper':2**63-2})])
        c=dict(function='f',header=1,x='x',y='y',anchor='next',bits=64,lower=0,offset=1,
               bases=[dict(pred=0,x=0,y=-1)],
               latches=[dict(pred=2,delta=0,x_value='x'),dict(pred=3,delta=1,x_value='inc')],
               targets=[dict(value='inc',guard={'upper':2**63-2},result_lo=1,result_hi=2**63-1)])
        src,rows=generate([c],[a])
        self.assertEqual(len(rows),4)
        self.assertEqual(src.count('func '),4)
        self.assertIn('ensures xnext <= ynext + 1',src)
        self.assertIn('requires y <= 9223372036854775805',src)
        self.assertNotIn('trusted',src)
        c['latches'][1]['delta']=2
        with self.assertRaises(ValueError):generate([c],[a])
