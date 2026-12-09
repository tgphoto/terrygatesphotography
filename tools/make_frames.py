#!/usr/bin/env python3
"""Extract a scroll-scrub image sequence from a clip.

Usage: python3 tools/make_frames.py <slot-id> <clip.mp4> [--count 36]

Writes media/frames/<slot-id>/<width>/f001.webp ... for widths 720 (phones) and 1280 (desktop).
Uses the most frames (36, 30 or 24) at which both variants fit their byte budgets at WebP quality
48 or better, then the best quality that fits. The player draws the nearest frame, so 36 frames
over a scroll of about two screens still reads as motion. Prints the per-variant totals and
the "frames" entry to paste into that slot in assets/slots.js.
"""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
VARIANTS = {720: 1_000_000, 1280: 2_200_000}  # width -> byte budget for the whole sequence
QUALITIES = (72, 64, 56, 48)   # below 48 the frames visibly band and smear
COUNTS = (36, 30, 24)          # drop frames before dropping quality


def extract(clip, count, tmp):
    dur = float(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(clip)], text=True))
    subprocess.run(["ffmpeg", "-v", "error", "-i", str(clip), "-vf",
                    f"fps={count}/{dur:.6f},scale='min(1280,iw)':-2:flags=lanczos",
                    "-frames:v", str(count), str(tmp / "%03d.png")], check=True)
    return sorted(tmp.glob("*.png"))


def resized(pngs, width):
    out = []
    for p in pngs:
        im = Image.open(p).convert("RGB")
        out.append(im.resize((width, round(im.height * width / im.width)), Image.LANCZOS) if im.width != width else im)
    return out


def write(frames, out, q):
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    for i, im in enumerate(frames, 1):
        im.save(out / f"f{i:03d}.webp", "WEBP", quality=q, method=5)
    return sum(f.stat().st_size for f in out.iterdir())


def fit(frames, out, budget):
    """Highest quality that fits the budget, or None if even the lowest does not."""
    for q in QUALITIES:
        total = write(frames, out, q)
        if total <= budget:
            return q, total
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slot_id")
    ap.add_argument("clip", type=Path)
    ap.add_argument("--count", type=int, default=COUNTS[0])
    args = ap.parse_args()
    base = ROOT / "media" / "frames" / args.slot_id
    with tempfile.TemporaryDirectory() as t:
        pngs = extract(args.clip, args.count, Path(t))
        sizes = {w: resized(pngs, w) for w in VARIANTS}
        for count in [c for c in COUNTS if c <= len(pngs)]:
            pick = [round(i * (len(pngs) - 1) / (count - 1)) for i in range(count)]
            results = {}
            for width, budget in VARIANTS.items():
                results[width] = fit([sizes[width][i] for i in pick], base / str(width), budget)
                if results[width] is None:
                    break
            if all(results.get(w) for w in VARIANTS):
                break
        for width, budget in VARIANTS.items():
            got = results.get(width)
            if got is None:  # nothing fits: keep the smallest attempt and say so
                got = (QUALITIES[-1], write([sizes[width][i] for i in pick], base / str(width), QUALITIES[-1]))
            q, total = got
            flag = "" if total <= budget else f"  OVER BUDGET ({budget / 1e6:.1f} MB)"
            w, h = sizes[width][0].size
            print(f"{args.slot_id} {width}w: {count} frames {w}x{h} q{q} {total / 1e6:.2f} MB{flag}")
        pngs = pick
    entry = {"dir": f"media/frames/{args.slot_id}/", "count": len(pngs), "variants": sorted(VARIANTS)}
    print(f'  "frames": {json.dumps(entry)}')


if __name__ == "__main__":
    sys.exit(main())
