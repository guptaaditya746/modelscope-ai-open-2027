import unittest
from prefix import replay


class Isolation(unittest.TestCase):
    def test_tenants(self):
        for mode in ("lru","twice","partition"):
            self.assertEqual(replay([(0,("x",)),(1,("x",))], 4, mode)["hit"],0)

    def test_divergence(self):
        self.assertEqual(replay([(0,("x","b")),(0,("y","b"))],4,"lru")["hit"],0)
        self.assertEqual(replay([(0,("x","b")),(0,("x","c"))],4,"lru")["hit"],.25)


if __name__=="__main__":
    unittest.main()
