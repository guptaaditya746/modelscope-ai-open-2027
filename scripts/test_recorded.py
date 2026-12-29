import unittest

from recorded import Cache, replay, select, HORIZONS, SIZES


class Recorded(unittest.TestCase):
    def test_isolation_and_expiry(self):
        cache = Cache(3,10)
        self.assertEqual(len(cache.index)*8,65536)
        self.assertEqual(cache.request(0,0,(1,2)),0)
        self.assertEqual(cache.request(1,1,(1,2)),0)
        self.assertEqual(cache.request(10001,0,(1,2)),0)
        self.assertEqual(cache.request(10002,0,(1,2)),0)
        self.assertEqual(cache.request(10003,0,(1,2)),1024)
        self.assertEqual(cache.request(10004,1,(1,2)),0)

    def test_partial_and_long_prompts(self):
        requests = [(0,0,500,()),(1,0,1537,(1,2,3)),(2,0,1536,(1,2,3))]
        x = replay(requests,2)
        self.assertEqual(x["saved"],1024)
        self.assertEqual(x["total"],3573)
        self.assertEqual(x["resident"],2)
        self.assertEqual(x["history_bytes"],0)

    def test_parents_and_collisions(self):
        cache = Cache(2)
        for t,blocks in enumerate([(1,2),(1,3),(4,5),(1,3)]):
            self.assertEqual(cache.request(t,0,blocks),512 if t==1 else 0)
        cache = Cache(2,60,4)
        collisions = {}
        for i in range(1,258):
            slot = hash((0,i)) & 255
            if slot in collisions:
                a = collisions[slot]
                break
            collisions[slot] = i
        for t,block in enumerate((a,i,a)):
            self.assertEqual(cache.request(t,0,(block,)),0)
        self.assertEqual(cache.replacements,2)
        self.assertFalse(cache.resident)

    def test_other_root_evicts_leaf_before_parent(self):
        cache = Cache(2)
        cache.request(0,0,(1,2))
        cache.request(1,0,(3,))
        self.assertEqual(cache.request(2,0,(1,2)),512)
        self.assertEqual(set(cache.resident),{1,2})

    def test_warm_and_clock(self):
        sample = [(n,0,512,(1,)) for n in range(5)]
        self.assertEqual(replay(sample,1)["fraction"],1)
        with self.assertRaises(ValueError):
            replay(sample[::-1],1)
        with self.assertRaises(ValueError):
            replay([(0,0,511,(1,))],1)

    def test_frozen_selection(self):
        rows = [dict(seconds=h,capacity=n,kib=64,change=0) for h in HORIZONS for n in SIZES]
        self.assertEqual(select(rows)[0],10)
        with self.assertRaises(ValueError):
            select(rows[:-1])


if __name__=="__main__":
    unittest.main()
