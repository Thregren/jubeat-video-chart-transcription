"""Rank panel crops against the marker calibration bank. No network required."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

BANK = Path(__file__).resolve().parents[1] / "markers"


def fingerprint(image):
    # Compare spatial contrast, downweighting overall exposure and background.
    rgba = image.convert("RGBA").resize((32, 32), Image.Resampling.LANCZOS)
    x = np.asarray(rgba, dtype=np.float32) / 255
    rgb = x[:, :, :3] * x[:, :, 3:]
    gray = rgb.mean(axis=2)
    blocks = gray.reshape(8, 4, 8, 4).mean(axis=(1, 3))
    colors = rgb.reshape(4, 8, 4, 8, 3).mean(axis=(1, 3))
    chroma = colors - colors.mean(axis=2, keepdims=True)
    vec = np.r_[(blocks - blocks.mean()).ravel(), chroma.ravel()]
    return np.rint(127 * vec / max(np.linalg.norm(vec), 1e-8)).astype(np.int8)


def load_bank():
    data = json.loads((BANK / "index.json").read_bytes())
    vectors = np.load(BANK / "features.npy", allow_pickle=False).astype(np.float32)
    if vectors.shape != (len(data["frames"]), 112):
        raise ValueError("Inconsistent marker bank")
    norm = np.linalg.norm(vectors, axis=1, keepdims=True)
    return data, vectors / np.maximum(norm, 1)


def cue_window(data, key, phase, frame):
    """Nominal visible interval relative to chart judgment, in ms."""
    info = data["designs"][key]
    if phase != "MA" or info["group"] != "official":
        return None
    timing = info["timing"]
    if timing != "standard":
        # Viewer adaptations have no verified arcade interval.
        return None
    standard = data["standard"]
    if not 0 <= frame < standard["ma"]["frames"]:
        return None
    start = standard["ma"]["start_units"] + frame * standard["units_per_frame"]
    return [round(x * standard["unit_ms"], 3)
            for x in (start, start + standard["units_per_frame"])]


def rank(image, data, vectors, design=None, channel=None, limit=5):
    vec = fingerprint(image).astype(np.float32)
    if not vec.any():
        return []
    scores = vectors @ (vec / np.linalg.norm(vec))
    hits = []
    for i in np.argsort(-scores):
        key, phase, frame, source, digest = data["frames"][i]
        if design and key != design or channel and phase != channel or not vectors[i].any():
            continue
        hits.append(dict(design=key, name=data["designs"][key]["name"],
                         channel=phase, frame=frame, similarity=round(float(scores[i]), 5),
                         cue_ms=cue_window(data, key, phase, frame),
                         source=source, sha256=digest))
        if len(hits) >= limit:
            break
    return hits


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("images", nargs="+", type=Path)
    parser.add_argument("--design")
    parser.add_argument("--channel")
    parser.add_argument("--limit", type=int, default=5)
    args = parser.parse_args()
    data, vectors = load_bank()
    if args.limit < 1 or (args.design and args.design not in data["designs"]):
        parser.error("invalid limit or design")
    for path in args.images:
        with Image.open(path) as image:
            hits = rank(image, data, vectors, args.design, args.channel, args.limit)
        print(json.dumps(dict(image=str(path), candidates=hits), ensure_ascii=False))


if __name__ == "__main__":
    main()
