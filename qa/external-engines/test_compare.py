import unittest
from compare import compare_multisets

class ComparisonTest(unittest.TestCase):
    def test_duplicates_and_coordinates(self):
        a=[('a.go',1,'fmt.Fprint'),('a.go',1,'fmt.Fprint'),('b.go',2,'io.ReadAll')]
        b=[('a.go',1,'fmt.Fprint'),('b.go',3,'io.ReadAll')]
        r=compare_multisets(a,b)
        self.assertEqual((r['left_count'],r['right_count'],r['matched']),(3,2,1))
        self.assertEqual(r['left_only'],[['a.go',1,'fmt.Fprint',1],['b.go',2,'io.ReadAll',1]])
        self.assertEqual(r['right_only'],[['b.go',3,'io.ReadAll',1]])
    def test_exact(self):
        r=compare_multisets([(1,),(2,),(2,)],[(2,),(1,),(2,)])
        self.assertTrue(r['exact_match'])
