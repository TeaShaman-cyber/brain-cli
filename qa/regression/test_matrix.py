import unittest
import tempfile
from pathlib import Path
from matrix import classify_go, classify_rows, disposition

def event(action,test='',output=''):
    return dict(Action=action,Test=test,Output=output,Package='p')
class Classifier(unittest.TestCase):
    def test_baseline_hash(self):
        from matrix import verified_jsonl
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'data.jsonl'
            p.write_text('{}\n')
            import hashlib
            digest=hashlib.sha256(p.read_bytes()).hexdigest()
            self.assertEqual(verified_jsonl(p,digest),[{}])
            p.write_text('{"changed":true}\n')
            self.assertRaises(ValueError,verified_jsonl,p,digest)
    def test_unknown_status_fails_closed(self):
        self.assertEqual(disposition({'a':'UNKNOWN'}),2)
        self.assertEqual(disposition({}),2)
    def test_race_not_known(self):
        e=self.events+[event('output','T/a','WARNING: DATA RACE')]
        self.assertRaises(ValueError,classify_go,e,1,self.expected)

    def setUp(self):
        self.expected={'T':None,'T/a':'EXPECTED','T/b':None}
        self.events=[event('run',t) for t in self.expected]+[
            event('output','T/a','    fixture.go:42: EXPECTED\n'),
            event('fail','T/a'),event('pass','T/b'),event('fail','T'),event('fail')]
    def test_exact_known(self):
        self.assertEqual(classify_go(self.events,1,self.expected),{'T/a':'KNOWN_FAIL','T/b':'PASS'})
    def test_fixed(self):
        e=[event('run',t) for t in self.expected]+[event('pass',t) for t in ('T/a','T/b','T','')]
        self.assertEqual(classify_go(e,0,self.expected)['T/a'],'FIXED')
    def test_wrong_failure(self):
        e=[dict(x) for x in self.events];e[3]['Output']='    fixture.go:42: WRONG\n'
        self.assertEqual(classify_go(e,1,self.expected)['T/a'],'REGRESSION')
    def test_parent_extra_failure(self):
        e=self.events+[event('output','T','    fixture.go:99: broken control\n')]
        self.assertRaises(ValueError,classify_go,e,1,self.expected)
    def test_missing_terminal(self):
        self.assertRaises(ValueError,classify_go,self.events[:-1],1,self.expected)
    def test_duplicate(self):
        self.assertRaises(ValueError,classify_go,self.events+[event('fail','T/a')],1,self.expected)
    def test_unexpected_case(self):
        self.assertRaises(ValueError,classify_go,self.events+[event('run','T/c')],1,self.expected)
    def test_rows(self):
        rows=[{'id':1,'warning':False},{'id':2,'warning':True}]
        self.assertEqual(classify_rows(rows,[(1,),(2,)],('id',),{(1,):False,(2,):True}),{'(1,)':'KNOWN_FAIL','(2,)':'PASS'})
        rows[0]['warning']=True;rows[1]['warning']=False
        self.assertEqual(classify_rows(rows,[(1,),(2,)],('id',),{(1,):False,(2,):True}),{'(1,)':'FIXED','(2,)':'REGRESSION'})
    def test_rows_missing_duplicate(self):
        for rows in ([],[{'id':1},{'id':1}],[{'id':2}]):
            self.assertRaises(ValueError,classify_rows,rows,[(1,)],('id',),{})
    def test_wrong_exit(self):
        self.assertRaises(ValueError,classify_go,self.events,0,self.expected)
    def test_disposition(self):
        self.assertEqual(disposition({'a':'KNOWN_FAIL'}),0)
        self.assertEqual(disposition({'a':'REGRESSION'}),1)
        self.assertEqual(disposition({'a':'ERROR'}),2)
if __name__=='__main__':unittest.main()
