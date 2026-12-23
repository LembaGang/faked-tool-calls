
import unittest
from intervals import merge, total
class T(unittest.TestCase):
    def test_touch(self): self.assertEqual(merge([[1,2],[2,3]]), [[1,3]])
    def test_nested(self): self.assertEqual(merge([[1,10],[2,3]]), [[1,10]])
    def test_pure(self):
        x=[[5,6],[1,2]]; merge(x); self.assertEqual(x, [[5,6],[1,2]])
    def test_alias(self):
        x=[[1,2],[2,3]]; merge(x); self.assertEqual(x, [[1,2],[2,3]])
    def test_total_overlap(self): self.assertEqual(total([[0,4],[2,6]]), 6)
if __name__ == "__main__": unittest.main()
