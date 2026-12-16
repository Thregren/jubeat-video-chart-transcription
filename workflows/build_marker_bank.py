"""Build the calibration bank from a viewer marker directory and local extraction."""
import argparse
import hashlib
import json
import re
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image
from .marker_match import fingerprint


def build(viewer, extra, out):
    designs, frames, features = {}, [], []
    official = viewer / "jubeat_official"
    community = viewer / "jubeat_marker_frames"
    spec = json.loads((official / "manifest.json").read_bytes())
    other = json.loads((community / "manifest.json").read_bytes())

    def add(key, phase, number, path, root=viewer):
        raw = path.read_bytes()
        with Image.open(BytesIO(raw)) as im:
            features.append(fingerprint(im))
        source = ("marker/" if root == viewer else "extract/") + path.relative_to(root).as_posix()
        frames.append([key, phase, number, source, hashlib.sha256(raw).hexdigest()])

    for row in spec["designs"]:
        key = row["id"]
        designs[key] = dict(name=row["name"], zh=row["name_zh"], ja=row["name_ja"],
                            group="official", timing=row.get("timing", "standard"))
        paths = sorted((official / row["dir"]).glob("*.png"))
        assert len(paths) == row["ma"] + sum(row["h"].values()) + row["fr"], key
        for p in paths:
            tag = p.stem.split("_")[-1]
            add(key, tag[:2], int(tag[2:]), p)

    for row in other["markers"] + other["effects"]:
        key = row["id"]
        designs[key] = dict(name=row["name"], group=row["kind"], fps=row["fps"],
                            estimated_anchor=row["anchor"], source=row.get("source"))
        folder = community / (row["kind"] + "s") / key / "frames"
        paths = sorted(folder.rglob("frame_*.png"))
        assert len(paths) >= row["frames"]
        for p in paths:
            phase = p.parent.name if p.parent != folder else row["kind"]
            add(key, phase, int(p.stem[6:]), p)

    for folder in sorted(extra.glob("tex_l44_tm????_m")):
        base = folder.name.split("_")[2]
        if base in ("tm0041", "tm0043"):
            continue  # placeholder graphics in this extraction
        key = base + "_mini"
        designs[key] = dict(name=designs[base]["name"] + " mini", group="mini")
        for p in sorted(folder.glob("*.png")):
            tag = p.stem.split("_")[-1].removeprefix("M")
            add(key, tag[:2], int(tag[2:]), p, extra)

    for folder, key in [("tex_l44pr_ln0001", "hold"), ("tex_l44_play_foreground", "first"),
                        ("tex_l44_play_background", "last")]:
        designs[key] = dict(name=key, group="auxiliary")
        for p in sorted((extra / folder).glob("*.png")):
            phase, number = re.fullmatch(r"(.+?)(\d{2})", p.stem).groups()
            add(key, phase, int(number), p, extra)
    # Keep the two additional festo frames as visual references only.
    for tag in ("MA24", "H416"):
        path = extra / "tex_l44_tm0046" / ("TM0046_" + tag + ".png")
        if path.exists() and not (official / path.relative_to(extra)).exists():
            add("tm0046", tag[:2], int(tag[2:]), path, extra)
    assert len(set(tuple(r[:3]) for r in frames)) == len(frames)
    assert set(designs) == {r[0] for r in frames}
    out.mkdir(exist_ok=True, parents=True)
    bank = dict(version=1, viewer_manifest_sha256=hashlib.sha256((official / "manifest.json").read_bytes()).hexdigest(), standard={k: spec[k] for k in
                ("unit_ms", "units_per_frame", "ma", "h", "judge_tiers", "fr")}, designs=designs, frames=frames)
    (out / "index.json").write_text(json.dumps(bank, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    np.save(out / "features.npy", np.stack(features), allow_pickle=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("viewer", "extra", "out"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    build(args.viewer, args.extra, args.out)
