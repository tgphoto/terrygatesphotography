#!/usr/bin/env python3
"""Extract a scroll-scrub image sequence from a clip.

Usage: python3 tools/make_frames.py <slot-id> <clip.mp4>

Writes media/frames/<slot-id>/<width>/f001.webp ... for each width in the slot's profile and
removes width folders the profile no longer has. The player (assets/paper.js) loads the smallest
width that covers the slot's displayed width x devicePixelRatio, so the widths follow the sizes the
slots are shown at. Uses the most frames the profile allows at which every width fits its byte
budget at WebP quality 48 or better, then the best quality that fits. The player draws the nearest
frame, so a short sequence over a scroll of about two screens still reads as motion. Prints the
per-width totals and the "frames" entry to paste into that slot in assets/slots.js.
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
QUALITIES = (72, 64, 56, 48)   # below 48 the frames visibly band and smear
# widths: width -> byte budget for the whole sequence; counts: frame counts to try, most first
# (drop frames before dropping quality).
PROFILES = {
    # Home and Photography slots: shown up to 864 CSS px on desktop, 330 CSS px (660 at DPR 2) on phones.
    "photo": {"widths": {720: 1_000_000, 1280: 2_200_000}, "counts": (36, 30, 24)},
    # 360 tiles: 356 CSS px in the desktop grid, 864-1132 for the two big ones (their posters are 960
    # wide), 330 CSS px (660 at DPR 2) on phones. Eight on one page, so the sets are smaller.
    "360": {"widths": {480: 400_000, 640: 560_000, 960: 1_300_000}, "counts": (24, 20, 16)},
}
COUNTS = sorted({c for prof in PROFILES.values() for c in prof["counts"]}, reverse=True)


def profile(slot_id):
    return PROFILES["360" if slot_id.startswith("360-") else "photo"]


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
    args = ap.parse_args()
    prof = profile(args.slot_id)
    VARIANTS, counts = prof["widths"], prof["counts"]
    base = ROOT / "media" / "frames" / args.slot_id
    for stale in [d for d in base.glob("*") if d.is_dir() and d.name.isdigit() and int(d.name) not in VARIANTS]:
        shutil.rmtree(stale)
    with tempfile.TemporaryDirectory() as t:
        pngs = extract(args.clip, counts[0], Path(t))
        sizes = {w: resized(pngs, w) for w in VARIANTS}
        for count in [c for c in counts if c <= len(pngs)]:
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
