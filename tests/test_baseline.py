import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from modelscope_ai_open_2027.baseline import replay


class BaselineTests(unittest.TestCase):
    def test_known_result(self):
        self.assertAlmostEqual(replay("ABACB", 2)["hits"], 1)

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            replay("A", 0)
