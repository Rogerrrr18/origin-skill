"""Preset for upward H2-TPR-SHC signals recorded at 1 Hz, ramp to 800 C."""
import json, sys
from pathlib import Path
from datetime import datetime
import numpy as np
from scipy.signal import savgol_filter, find_peaks
from scipy.ndimage import median_filter
from scipy.sparse import diags
from scipy.sparse.linalg import spsolve


def baseline(y, lam=3e8, p=0.01, nit=15):
    m = len(y)
    D = diags([1.0, -2.0, 1.0], [0, 1, 2], shape=(m - 2, m), format="csc")
    H = lam * (D.T @ D).tocsc()
    w = np.ones(m)
    for _ in range(nit):
        w[:45] = 2
        w[-25:] = 2
        z = spsolve(H + diags(w, format="csc"), w * y)
        w = np.where(y > z, p, 1 - p)
    return z


def parse(path):
    lines = path.read_bytes().decode("utf-8-sig", errors="replace").splitlines()
    start = lines.index("TCD Signal\tTemperature\tTime")
    meta = dict(
        (k.strip().rstrip(":"), v.strip())
        for k, _, v in (l.partition("\t") for l in lines[:start] if l.strip())
    )
    if "H2-TPR" not in meta.get("NameOfExperiment", "").upper() or meta.get(
        "Frequenecy", ""
    ).upper().split() != ["1", "HZ"]:
        raise ValueError(f"Check protocol and frequency in {path}")
    raw = []
    for row in lines[start + 1 :]:
        if not row.strip():
            continue
        y, x, t = row.split("\t")
        dt = datetime.strptime(t, "%Y%m%d%H%M%S")
        raw.append(
            [float(x), float(y), (dt - datetime(1899, 12, 30)).total_seconds() / 86400]
        )
    a = np.array(raw)
    if not np.isfinite(a).all() or not np.any(a[:, 0] >= 800):
        raise ValueError(f"Check ramp {path}")
    n = int(np.argmax(a[:, 0] >= 800)) + 1
    if n < 101:
        raise ValueError("Ramp too short")
    x, y = a[:n, :2].T
    med = median_filter(y, 7)
    bad = abs(y - med) > 1
    if any(
        j == 0
        or j == n - 1
        or bad[j - 1]
        or bad[j + 1]
        or abs(y[j - 1] - y[j + 1]) >= 0.4
        for j in np.flatnonzero(bad)
    ):
        raise ValueError(f"Inspect non-isolated changes in {path}")
    clean = np.where(bad, med, y)
    ys = savgol_filter(clean, 101, 3)
    z = baseline(ys, 1e8, 0.01, 15)
    v = ys - z
    peaks, _ = find_peaks(v, prominence=max(0.45, np.ptp(v) * 0.06), distance=95)
    if not len(peaks) or v.max() <= 0 or np.argmax(v) not in peaks:
        raise ValueError(f"Inspect weak signal or boundary maximum in {path}")
    print(path.name, len(raw), n, int(sum(bad)), x[peaks], meta.get("SampleQuality"))
    dx = {str(int(j)): -22 for j in peaks if v[j] < 0.35 * v.max() and x[j] > 120}
    return dict(
        name=path.stem.replace("%Ni", "% Ni"),
        source=path.name,
        meta=meta,
        raw=raw,
        x=x.tolist(),
        y=ys.tolist(),
        shape=(v / v.max()).tolist(),
        baseline=z.tolist(),
        spikes=np.flatnonzero(bad).tolist(),
        peaks=peaks.tolist(),
        dx=dx,
    )


if __name__ == "__main__":
    samples = [parse(Path(p)) for p in sys.argv[2:]]
    if not samples:
        raise ValueError("Provide ordered SAT files")
    spec = dict(
        xlim=[min(50, min(min(d["x"]) for d in samples)), 810, 100],
        xlabel="Temperature (°C)",
        ylabel="TCD signal (a.u.)",
        shape_label=r"Normalized H\-(2) consumption",
        peak_suffix=" °C",
        samples=samples,
    )
    with open(sys.argv[1], "x", encoding="utf8") as f:
        json.dump(spec, f, ensure_ascii=False, allow_nan=False)
