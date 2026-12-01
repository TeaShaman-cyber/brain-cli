import copy
import json
import unittest
from pathlib import Path
from generate import generate, check_certificate

HERE=Path(__file__).resolve().parent
CS=[json.loads(line) for line in (HERE.parent/'codegraph/evidence/loop-35/certificates.jsonl').read_text().splitlines()]

class GenerateTests(unittest.TestCase):
    def test_all_certificate_parts(self):
        src,rows=generate(CS)
        self.assertEqual(len(rows),326)
        self.assertEqual(len({r['name'] for r in rows}),326)
        self.assertNotIn('trusted',src)
        self.assertNotIn('assume ',src)
        self.assertEqual(src.count('func '),326)
        self.assertEqual(sum(r['kind']=='target' for r in rows),92)
        self.assertEqual(sum(r['kind']=='latch' for r in rows),142)
        self.assertEqual(sum(r['kind']=='base' for r in rows),92)
    def test_tampered_range(self):
        c=copy.deepcopy(CS[0]);c['result_hi']-=1
        with self.assertRaises(ValueError):check_certificate(c)
    def test_tampered_latch(self):
        c=copy.deepcopy(CS[0]);c['latches'][0]['cap']+=1
        with self.assertRaises(ValueError):check_certificate(c)
    def test_pre_guard_not_post_guard(self):
        c=next(c for c in CS if c['upper']==2**63-1)
        src,rows=generate([c])
        self.assertIn('requires x <= 9223372036854775806',src)
        self.assertIn('y = x + 1',src)
