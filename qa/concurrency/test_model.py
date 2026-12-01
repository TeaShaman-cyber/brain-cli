import unittest
from model import schedules, simulate

class ModelTest(unittest.TestCase):
    def test_census(self):
        rows=list(schedules())
        self.assertEqual(len(set(rows)),20)
        self.assertTrue(all(s.count('A')==s.count('B')==3 for s in rows))
    def test_serial(self):
        for s in ('AAABBB','BBBAAA'):
            self.assertEqual(simulate(s),dict(paths=['main/0','main/1'] if s[0]=='A' else ['main/1','main/0'],contents=['A','B'],duplicates=0,mismatches=0))
    def test_both_success_overwrite(self):
        r=simulate('ABAABB')
        self.assertEqual(r,dict(paths=['main/0','main/0'],contents=['B','B'],duplicates=1,mismatches=1))
    def test_shared_temp_cross_contamination(self):
        r=simulate('ABABAB')
        self.assertEqual(r,dict(paths=['main/0','fallback/0'],contents=['B','B'],duplicates=0,mismatches=1))
    def test_invalid(self):
        for s in ('','AAAAAA','ABABAX'):
            self.assertRaises(ValueError,simulate,s)
if __name__=='__main__':unittest.main()
