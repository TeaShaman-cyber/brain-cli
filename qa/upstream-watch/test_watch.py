import unittest
from watch import validate, reusable, compare

BASE={'a':'PASS','b':'KNOWN_FAIL'}
SHA='a'*40
QA='b'*40
KEY='c'*64
def receipt(results,source=SHA,qa=QA,key=KEY,exit=0):
    from collections import Counter
    return {'source':source,'qa':qa,'key':key,'matrix':{'provenance':{'source_commit':source},'results':results,'counts':dict(Counter(results.values())),'exit':exit}}

class WatchTest(unittest.TestCase):
    def test_exact_reuse(self):
        r=receipt(BASE)
        self.assertTrue(reusable(r,SHA,QA,KEY,BASE))
        self.assertFalse(reusable(r,'d'*40,QA,KEY,BASE))
        self.assertFalse(reusable(r,SHA,'d'*40,KEY,BASE))
        self.assertFalse(reusable(r,SHA,QA,'d'*64,BASE))
    def test_missing_and_unknown(self):
        for result in ({},{'a':'PASS'},{'a':'PASS','b':'UNKNOWN'},{'a':'PASS','b':'PASS'}):
            self.assertFalse(reusable(receipt(result),SHA,QA,KEY,BASE))
    def test_reappeared(self):
        prev=receipt({'a':'PASS','b':'FIXED'},source='d'*40)
        current=receipt(BASE)
        self.assertEqual(compare(current,prev,BASE),['b'])
    def test_new_fixed(self):
        self.assertEqual(compare(receipt({'a':'PASS','b':'FIXED'}),receipt(BASE),BASE),[])
    def test_nonzero_and_wrong_counts(self):
        self.assertFalse(reusable(receipt(BASE,exit=1),SHA,QA,KEY,BASE))
        r=receipt(BASE);r['matrix']['counts']={'PASS':2}
        self.assertFalse(reusable(r,SHA,QA,KEY,BASE))
    def test_regression_does_not_skip(self):
        r=receipt({'a':'REGRESSION','b':'KNOWN_FAIL'},exit=1)
        self.assertFalse(reusable(r,SHA,QA,KEY,BASE))
if __name__=='__main__':unittest.main()
