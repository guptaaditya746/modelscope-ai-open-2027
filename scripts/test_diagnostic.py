import json
from pathlib import Path
import random
import unittest

from diagnostic import reference, relabel
from recorded import BLOCK, replay


class Reference(unittest.TestCase):
    def test_random_branches(self):
        rng = random.Random(12)
        items = []
        paths = [(1,2,3),(1,4,5),(6,7,8),(1,4,9),(),(1,2,10,11)]
        for t in range(160):
            blocks = rng.choice(paths)
            items.append((t*1600,rng.randrange(2),len(blocks)*BLOCK+1,blocks))
        for cap in (1,3,7):
            for seconds in (None,10):
                self.assertEqual(reference(items,cap,seconds),len(items))
            self.assertEqual(replay(items,cap),replay(relabel(items,19),cap))

    def test_gate_and_paired_counts(self):
        root = Path(__file__).resolve().parents[1]
        report=json.loads((root/"results/recorded.json").read_bytes())
        contrasts=[]
        for name in ("toolagent","filtered"):
            for row in report["panels"][name]:
                if row["kib"]!=64:
                    continue
                a,b=row["lru"],row["candidate"]
                self.assertEqual(a["group_total"],b["group_total"])
                self.assertEqual(b["history_bytes"],65536)
                self.assertAlmostEqual(row["change"],(b["saved"]-a["saved"])/a["total"])
                contrasts.append(row["change"])
        self.assertEqual(len(contrasts),6)
        self.assertEqual(report["advance"],min(contrasts)>0)


if __name__=="__main__":
    unittest.main()
