import unittest
from cache_failure import generate, expected
class FailureModel(unittest.TestCase):
    def test_commit_boundary(self):
        for phase in ('locked','created','written','closed'):
            self.assertEqual(expected('kill',phase),('old',int(phase!='locked')))
        self.assertEqual(expected('kill','renamed'),('new',0))
    def test_errors(self):
        for phase in ('write','close','rename'):
            self.assertEqual(expected('error',phase),('old',0))
        self.assertEqual(expected('normal','none'),('new',0))
    def test_invalid(self):
        self.assertRaises(ValueError,expected,'kill','unknown')
        self.assertRaises(ValueError,generate,'func writeCache(c modelsCache) {}')
