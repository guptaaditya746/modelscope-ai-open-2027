"""Hand-made checks for the AgentX simulator (standard library). Run: python -m unittest discover -s tests"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from agentx import RadixLRU, flatten, is_heldout, schedule, tokens  # noqa: E402


class TestRadix(unittest.TestCase):
    def test_repeat_hits_all_but_last(self):
        c = RadixLRU(100)
        self.assertEqual(c.request([1, 2, 3, 4]), 0)
        self.assertEqual(c.request([1, 2, 3, 4]), 3)  # last token is always recomputed
        self.assertEqual(c.request([1, 2, 3, 4, 5, 6]), 4)
        self.assertEqual(c.used, 6)

    def test_branch_shares_prefix(self):
        c = RadixLRU(100)
        c.request([1, 2, 3, 4])
        self.assertEqual(c.request([1, 2, 9, 9]), 2)
        self.assertEqual(c.used, 6)

    def test_lru_evicts_oldest_leaf(self):
        c = RadixLRU(8)
        c.request([1, 2, 3, 4])
        c.request([5, 6, 7, 8])
        c.request([1, 2, 3, 4, 10])  # touches the first chain, needs room for one token
        self.assertEqual(c.request([5, 6, 7, 8, 11]), 0)  # oldest chain was evicted whole

    def test_token_granular_trims_tail(self):
        c = RadixLRU(8, whole_node=False)
        c.request([1, 2, 3, 4])
        c.request([5, 6, 7, 8])
        c.request([1, 2, 3, 4, 10])  # only one token of [5..8] is trimmed
        self.assertEqual(c.request([5, 6, 7, 8, 11]), 3)

    def test_chunk_boundaries_survive_eviction(self):
        # With chunks of 2, the prompt [1..5] is stored as nodes [1,2] [3,4] [5].
        c = RadixLRU(7, chunk=2)
        c.request([1, 2, 3, 4, 5])
        c.request([7])  # fits: 6 of 7 used
        c.request([8, 9])  # needs 1 more: evicts only the oldest leaf node, [5]
        self.assertEqual(c.request([1, 2, 3, 4, 5]), 4)

    def test_no_keep_last(self):
        c = RadixLRU(100, keep_last=False)
        c.request([1, 2, 3])
        self.assertEqual(c.request([1, 2, 3]), 3)

    def test_too_long(self):
        with self.assertRaises(ValueError):
            RadixLRU(3).request([1, 2, 3, 4])


class TestTrace(unittest.TestCase):
    def test_namespace(self):
        self.assertNotEqual(tokens(1, [1, 2]), tokens(2, [1, 2]))
        self.assertEqual(tokens(1, [1, 2], False), tokens(2, [1, 2], False))
        self.assertEqual(tokens(3, [7]), tokens(3, [7]))

    def test_flatten_and_schedule(self):
        raw = {"id": "trace_0002", "requests": [
            {"t": 0.0, "hash_ids": [1, 2]},
            {"t": 5.0, "type": "subagent", "agent_id": "a1", "requests": [{"t": 1.0, "hash_ids": [9]}]},
            {"t": 8.0, "hash_ids": [1, 2, 3]}]}
        tr = flatten(raw)
        self.assertEqual([r[0] for r in tr["requests"]], [0.0, 6.0, 8.0])
        other = flatten({"id": "trace_0001", "requests": [{"t": 6.0, "hash_ids": [4]}]})
        order = [(r["trace"], r["pos"]) for r in schedule([tr, other])]
        self.assertEqual(order, [("trace_0002", 0), ("trace_0001", 0), ("trace_0002", 1), ("trace_0002", 2)])

    def test_split_is_fixed(self):
        self.assertEqual(is_heldout("trace_0001"), is_heldout("trace_0001"))


if __name__ == "__main__":
    unittest.main()
