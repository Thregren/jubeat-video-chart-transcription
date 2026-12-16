import unittest
from collections import Counter
from pathlib import PurePosixPath

from PIL import Image
from workflows.marker_match import cue_window, load_bank, rank


class MarkerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bank, cls.features = load_bank()

    def test_inventory(self):
        groups = Counter(d["group"] for d in self.bank["designs"].values())
        self.assertEqual(groups, dict(official=59, mini=45, marker=12, effect=1, auxiliary=3))
        frames = self.bank["frames"]
        self.assertEqual(len(frames), 10048)
        self.assertEqual(len({tuple(r[:3]) for r in frames}), len(frames))
        for key, _, _, path, sha in frames:
            self.assertIn(key, self.bank["designs"])
            self.assertIn(PurePosixPath(path).parts[0], {"marker", "extract"})
            self.assertNotIn("..", PurePosixPath(path).parts)
            self.assertRegex(sha, "^[0-9a-f]{64}$")

    def test_timing(self):
        lo, hi = cue_window(self.bank, "tm0004", "MA", 15)
        self.assertLess(lo, 0)
        self.assertGreater(hi, 0)
        for key, phase, frame in [("tm1001","MA",30), ("tm0046","MA",24),
                                  ("tm0002","H4",0), ("tm0001_mini","MA",15)]:
            self.assertIsNone(cue_window(self.bank, key, phase, frame))

    def test_ranking(self):
        crop = Image.new("RGB", (32, 32))
        self.assertFalse(rank(crop, self.bank, self.features))
        crop.paste("orange", (0, 0, 12, 29))
        hits = rank(crop, self.bank, self.features, "tm0004", "MA", 3)
        self.assertEqual(len(hits), 3)
        self.assertTrue(all(h["channel"] == "MA" and h["design"] == "tm0004" for h in hits))
        self.assertEqual(hits, sorted(hits, key=lambda h: -h["similarity"]))
