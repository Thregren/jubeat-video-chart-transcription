"""Find repeated game claps, then subtract only reviewed hits from a copy."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile


def load(path):
    rate, audio = wavfile.read(path)
    if rate != 48000 or audio.ndim != 2 or audio.shape[1] != 2 or audio.dtype.kind != 'f':
        raise ValueError("Use stereo 48 kHz floating-point WAV")
    if not np.isfinite(audio).all():
        raise ValueError("Non-finite samples")
    return audio.astype(np.float32)


def high(x, hz=1500):
    return signal.sosfilt(signal.butter(4, hz, fs=48000, btype='high', output='sos'), x).astype('f')


def detect(audio, seed, threshold=.42, distance=1400):
    x = high(audio.mean(1))
    energy = seed @ seed
    if energy < 1e-8 or len(seed) > len(x) or not 0 < threshold <= 1:
        raise ValueError("Check seed length, energy and threshold")
    scores = signal.oaconvolve(x, seed[::-1], 'valid') / energy
    peaks = signal.find_peaks(scores, height=threshold, distance=distance)[0]
    return peaks, scores[peaks]


def shift(x, samples):
    phase = np.exp(2j * np.pi * samples[:, None] * np.fft.rfftfreq(x.shape[1]))
    return np.fft.irfft(np.fft.rfft(x, axis=1) * phase, axis=1)


def train(audio, hits):
    if len(hits) < 12 or np.any(np.diff(hits) <= 0):
        raise ValueError("Need at least 12 distinct reviewed hits in ascending order")
    j = hits[:, None] + np.arange(-1900, 6292)
    if j.min() < 0 or j.max() >= len(audio):
        raise ValueError("Pad edges and update anchors, or omit boundary hits")
    x = audio.mean(1)[j]
    v = high(x, 1800)
    d = np.zeros(len(x))
    for _ in range(3):
        aligned = shift(v, d)
        p = aligned.mean(0)
        p[:1500] = p[5200:] = 0
        left, center, right = [aligned @ np.roll(p, n) for n in (-1, 0, 1)]
        curvature = 2 * center - left - right
        if np.any(curvature <= 1e-8):
            raise ValueError("Inconsistent hits. Recheck anchors and seed")
        d += np.clip(.5 * (right - left) / curvature, -.5, .5)
    return j, d, shift(x, d).mean(0)


def reduce(audio, hits, helpers=()):
    j, d, template = train(audio, hits)
    total = len(hits)
    for other, anchors in helpers:
        extra = train(other, anchors)[2]
        template += (extra - template) * (len(anchors) / (total + len(anchors)))
        total += len(anchors)
    template = signal.sosfiltfilt(signal.butter(3, 140, fs=48000, btype='high', output='sos'), template)
    template *= np.interp(np.arange(8192), [1400, 1650, 5810, 6300], [0, 1, 1, 0])
    waves = shift(template[None], -d)
    ref = high(waves)
    energy = (ref ** 2).sum(1)
    if energy.min() < 1e-8:
        raise ValueError("No stable guide signal")

    def measure(a):
        return (high(a.mean(1))[j] * ref).sum(1) / energy

    before = measure(audio)
    result = audio.copy()
    for idx, wave in zip(j, waves):
        result[idx] -= wave[:, None]
    after = measure(result)
    if np.median(abs(after)) >= np.median(abs(before)):
        raise ValueError("No improvement. Check the input hits")
    return result, dict(hits=len(hits), training_hits=total, before=before.tolist(),
                        after=after.tolist(), residual_p50_p95_max=np.percentile(
                            abs(after), [50, 95, 100]).tolist(), peak=float(abs(result).max()))


def digest(a):
    return hashlib.sha256(a.tobytes()).hexdigest()


def reviewed(path, audio):
    doc = json.loads(Path(path).read_text())
    if doc['sha256_pcm'] != digest(audio) or doc.get('reviewed') is not True:
        raise ValueError("Check recording identity and mark verified hits as reviewed")
    hits = np.array(doc['samples'])
    if hits.dtype.kind != 'i':
        raise ValueError("Expected integer sample offsets")
    return hits


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('audio', type=Path)
    parser.add_argument('output', type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--seed', type=Path, help='short stereo WAV with isolated guide')
    mode.add_argument('--hits', type=Path, help='reviewed detection JSON')
    parser.add_argument('--helper', nargs=2, action='append', default=[], metavar=('WAV', 'JSON'))
    parser.add_argument('--threshold', type=float, default=.42)
    parser.add_argument('--distance', type=int, default=1400)
    args = parser.parse_args()
    a = load(args.audio)
    if args.seed:
        seed = high(load(args.seed).mean(1))
        hits, scores = detect(a, seed, args.threshold, args.distance)
        stats = dict(reviewed=False, samples=hits.tolist(), scores=scores.tolist())
        report = args.output
    else:
        report = args.output.with_suffix('.report.json')
        if report.exists() or args.output.suffix.lower() != '.wav':
            parser.error("Choose a new WAV and report path")
        helpers = ((x, reviewed(p, x)) for f, p in args.helper for x in [load(f)])
        clean, stats = reduce(a, reviewed(args.hits, a), helpers)
        with args.output.open('xb') as out:
            wavfile.write(out, 48000, clean)
    with report.open('x') as out:
        json.dump(dict(sha256_pcm=digest(a), **stats), out, indent=2)


if __name__ == '__main__':
    main()
