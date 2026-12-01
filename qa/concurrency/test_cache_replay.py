import unittest
from cache_replay import transition, cases
class ReplayTest(unittest.TestCase):
    def test_replay(self):
        self.assertEqual(transition(1,'old',1,'old','guarded'),(1,'old','already_current'))
    def test_newer(self):
        self.assertEqual(transition(2,'newer',1,'old','guarded'),(2,'newer','superseded'))
        self.assertEqual(transition(2,'newer',1,'old','blind'),(1,'old','applied'))
    def test_conflict(self):
        self.assertEqual(transition(1,'other',1,'old','guarded'),(1,'other','conflict'))
    def test_census(self):
        self.assertEqual(len(set(cases())),12)
