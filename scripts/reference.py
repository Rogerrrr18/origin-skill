"""Measure a supplied plot image, without altering the input or extracting data."""
import sys, json
from PIL import Image
import numpy as np
from collections import Counter

im = Image.open(sys.argv[1]).convert("RGBA")
bg = Image.new("RGBA", im.size, "white")
bg.alpha_composite(im)
rgb = np.array(bg.convert("RGB")).astype(int)
h, w = rgb.shape[:2]
dark = rgb.max(2) < 115


def runs(indices):
    if not len(indices):
        return []
    return [
        (int(a[0]), int(a[-1]))
        for a in np.split(indices, np.where(np.diff(indices) > 1)[0] + 1)
    ]


vertical = runs(np.flatnonzero(dark.mean(0) > 0.35))
horizontal = runs(np.flatnonzero(dark.mean(1) > 0.35))
out = dict(
    pixels=[w, h], dpi=im.info.get("dpi"), vertical=vertical, horizontal=horizontal
)
if len(vertical) == len(horizontal) == 2:
    l, r = [sum(a) / 2 for a in vertical]
    t, b = [sum(a) / 2 for a in horizontal]
    out["rect_pct"] = [
        round(f, 4)
        for f in [100 * l / w, 100 * t / h, 100 * (r - l) / w, 100 * (b - t) / h]
    ]
colors = rgb[np.ptp(rgb, axis=2) > 45]
palette = []
for c, count in Counter(map(tuple, colors.tolist())).most_common(180):
    if any(np.linalg.norm(np.subtract(c, p)) < 36 for p in palette):
        continue
    if count < max(5, len(colors) * 0.003):
        break
    palette.append(c)
    if len(palette) >= 12:
        break
out["color_candidates"] = []
for c in palette:
    mask = np.abs(rgb - c).max(2) < 25
    spans = [
        b - a + 1
        for x in np.linspace(0, w - 1, min(450, w), dtype=int)
        for a, b in runs(np.flatnonzero(mask[:, x]))
    ]
    out["color_candidates"].append(
        dict(
            rgb="#%02X%02X%02X" % c,
            vertical_run_px=float(np.median(spans)) if spans else None,
        )
    )
print(json.dumps(out, indent=2))
