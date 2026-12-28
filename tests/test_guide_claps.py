import unittest
import numpy as np
from workflows.guide_claps import detect, high, reduce, shift


class GuideTests(unittest.TestCase):
    def test_stereo_and_overlap(self):
        rng = np.random.default_rng(17)
        music = rng.normal(0, .006, (190000, 2)).astype('f')
        samples = np.arange(3000, 150000, 9000)
        samples = np.r_[samples, 156000, 158400]
        x = music.copy()
        pulse = np.zeros(8192)
        pulse[1900:4800] = rng.normal(0, .12, 2900)
        for start, wave in zip(samples, shift(pulse[None], rng.uniform(-.4, .4, len(samples)))):
            x[start-1900:start+6292] += wave[:, None]
        found, _ = detect(x, high(pulse[1900:3500]))
        np.testing.assert_array_equal(found, samples)
        cleaned, stats = reduce(x, found)
        self.assertEqual(cleaned.shape, music.shape)
        np.testing.assert_allclose(cleaned[:, 0]-cleaned[:, 1], x[:, 0]-x[:, 1], atol=1e-7)
        self.assertLess(np.linalg.norm(cleaned-music), .2*np.linalg.norm(x-music))
        self.assertLess(stats['residual_p50_p95_max'][1], .1)
        np.testing.assert_array_equal(cleaned[-10000:], music[-10000:])

    def test_no_signal(self):
        x = np.zeros((30000, 2), dtype='f')
        with self.assertRaises(ValueError):
            detect(x, np.zeros(100))
        self.assertEqual(len(detect(x, np.ones(100))[0]), 0)
        with self.assertRaises(ValueError):
            reduce(x, np.array([5000]))

    def test_review_required_and_cli(self):
        import json
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from scipy.io import wavfile
        from workflows.guide_claps import main, load

        with tempfile.TemporaryDirectory() as folder:
            base, seed, hits, out = [Path(folder) / n for n in
                                     ('base.wav', 'seed.wav', 'hits.json', 'clean.wav')]
            rng = np.random.default_rng(3)
            a = rng.normal(0, .002, (150000, 2)).astype('f')
            pulse = rng.normal(0, .1, (1600, 1)).astype('f')
            for start in range(4000, 140000, 10000):
                a[start:start+1600] += pulse
            wavfile.write(base, 48000, a)
            wavfile.write(seed, 48000, np.repeat(pulse, 2, axis=1))
            with patch('sys.argv', ['guide_claps', str(base), str(hits), '--seed', str(seed)]):
                main()
            args = ['guide_claps', str(base), str(out), '--hits', str(hits)]
            with patch('sys.argv', args):
                with self.assertRaises(ValueError):
                    main()
                self.assertFalse(out.exists())
                doc = json.loads(hits.read_text())
                self.assertEqual(len(doc['samples']), 14)
                doc['reviewed'] = True
                hits.write_text(json.dumps(doc))
                main()
            self.assertLess(load(out).std(), a.std() / 5)
            np.testing.assert_array_equal(load(base), a)
