"""Create a new editable Origin project from a UTF-8 JSON stack specification."""
import json, sys, math
from pathlib import Path
import numpy as np
import originpro as op

spec = json.loads(Path(sys.argv[1]).read_text("utf-8-sig"))
samples = spec["samples"]
N = len(samples)
if not N:
    raise ValueError("No samples")
local = Path(sys.argv[2]).resolve()
local.mkdir(parents=True, exist_ok=False)
xmin, xmax, step = map(float, spec["xlim"])
span = xmax - xmin
if not np.isfinite([xmin, xmax, step]).all() or span == 0 or step * span <= 0:
    raise ValueError("Check axis limits and step sign")
two = all("shape" in d for d in samples)
if not two and any("shape" in d for d in samples):
    raise ValueError("Supply shape for all samples or none")
for d in samples:
    for key in ["x", "y"] + (["shape"] if two else []):
        a = np.array(d[key], float)
        if (
            a.ndim != 1
            or len(a) != len(d["x"])
            or len(a) < 2
            or not np.isfinite(a).all()
        ):
            raise ValueError((d["name"], key))
    if two and (max(d["shape"]) > 1.01 or min(d["shape"]) < -0.28):
        raise ValueError("Review normalized range and baseline")
    if any(not 0 <= j < len(d["x"]) for j in d.get("peaks", [])):
        raise ValueError("Invalid peak index")
palette = ["#EF5F61", "#F48A40", "#D9A229", "#23996F", "#139BAF", "#4077C9", "#8257B4"]
gap = max(max(np.ptp(d["y"]) for d in samples) * 0.12, 1e-10)
base = 0
for d in samples:
    d["offset"] = float(base - min(d["y"]))
    base = max(d["y"]) + d["offset"] + gap
top = base + gap * 0.3


def run():
    bk = op.find_book("w") or op.new_book("w")
    bk.name = "Signals"
    ss = []
    for i, d in enumerate(samples):
        w = bk[0] if i == 0 else bk.add_sheet()
        w.name = f"S{i+1}"
        w.cols = 5 if two else 3
        w.from_list(0, d["x"], "X", comments=d["name"], axis="X")
        w.from_list(1, d["y"], "Signal", comments=d["name"], axis="Y")
        w.from_list(2, (np.array(d["y"]) + d["offset"]).tolist(), "Shifted", axis="Y")
        w.set_formula(2, f"col(B)+({d['offset']:.15g})")
        if two:
            w.from_list(3, d["shape"], "Normalized", axis="Y")
            w.from_list(
                4, (np.array(d["shape"]) + 1.63 * i).tolist(), "Shape", axis="Y"
            )
            w.set_formula(4, f"col(D)+{1.63*i:.5f}")
        ss.append(w)

    def lt(ss):
        for c in ss.split(";"):
            if c.strip():
                op.lt_exec(c + ";")

    def labdata(sht, rows):
        sht.cols = 3
        for jj, items in enumerate(zip(*rows)):
            sht.from_list(
                jj,
                list(items),
                ["Position X", "Position Y", "Text"][jj],
                axis="XYL"[jj],
            )

    def addlbl(lay, sht, sz=21, rot=0):
        p = lay.add_plot(sht, colx=0, coly=1, type="s")
        p.set_cmd(
            "-z 0.01",
            "-q 1",
            "-qm 5",
            "-j -qms %(col(C)[i]$)",
            "-qf font(Arial)",
            "-qb 1",
            f"-qs {sz}",
            "-qp 1",
            "-qc 1",
            f"-qr {rot}",
        )

    lbk = op.new_book("w", lname="Editable labels")
    lbk.name = "Labels"

    def makesheet(name, rows, first=False):
        sht = lbk[0] if first else lbk.add_sheet()
        sht.name = name
        labdata(sht, rows)
        sht.lt_exec("wks.col1.width=14;wks.col2.width=14;wks.col3.width=38;")
        return sht

    main_names = []
    sec_names = []
    peaks = []
    lines = []
    for i, d in enumerate(samples):
        px = d.get("label_x", xmin + 0.90 * span)
        mask = np.abs(np.array(d["x"]) - px) < abs(span) * 0.067
        if not mask.any():
            mask[:] = True
        main_names.append((px, 1.63 * i + d.get("label_height", 0.445), d["name"]))
        sec_names.append(
            (
                px,
                d["offset"] + float(np.max(np.array(d["y"])[mask])) + gap * 0.49,
                d["name"],
            )
        )
        if two:
            for j in d.get("peaks", []):
                x = d["x"][j]
                yp = d["shape"][j] + 1.63 * i
                dx = d.get("dx", {}).get(str(j), 0)
                peaks.append(
                    (x + dx, yp + 0.367, f"{x:.0f}" + spec.get("peak_suffix", ""))
                )
                lines.append((x, yp))
    wsec = makesheet("SamplesScale", sec_names, True)
    if two:
        wmain = makesheet("SamplesNorm", main_names)
    if peaks:
        wpeak = makesheet("PeakLabels", peaks)
    wx = makesheet("XAxis", [(53, 2.76, spec["xlabel"])])
    if two:
        wyn = makesheet("YNorm", [(4.64, 53.45, spec["shape_label"])])
    wys = makesheet("YScale", [(4.64, 53.45, spec["ylabel"])])

    def tidy(lay):
        for nm in ("Legend", "XB", "YL", "XT", "YR"):
            if lay.label(nm):
                lay.remove_label(nm)

    def figure(norm=True):
        g = op.new_graph(
            template="line",
            lname="" + ("Normalized profiles" if norm else "Common scale"),
        )
        g.name = "Normalized" if norm else "SameScale"
        gl = g[0]
        lt(
            "page.kar=0;page.width=6800;page.height="
            + str(max(5250, 7150 + max(0, N - 7) * 830))
            + ";layer.left=10;layer.top=2.8;layer.width=86;layer.height=87.3;layer.maxpts=0;"
        )
        for i, d in enumerate(samples):
            dp = gl.add_plot(ss[i], colx=0, coly=(4 if norm else 2), type="l")
            dp.color = d.get("color", palette[i % len(palette)])
            dp.set_cmd("-w 1580")
        addlbl(gl, wmain if norm else wsec, 18.5)
        if norm and peaks:
            addlbl(gl, wpeak, 15.4)
        gl.rescale()
        gl.set_xlim(xmin, xmax, step)
        gl.set_ylim(
            *(
                (-0.44, 1.63 * N + 0.13, 1)
                if norm
                else (-gap * 0.55, top, (top + gap * 0.55) / 10)
            )
        )
        tidy(gl)
        lt(
            "layer.x.showaxes=3;layer.y.showaxes=3;layer.y.showlabels=0;layer.x.showlabels=1;layer.x.thickness=3;layer.y.thickness=3;layer.x2.thickness=3;layer.y2.thickness=3;layer.x.ticks=5;layer.y.ticks=0;layer.x2.ticks=0;layer.y2.ticks=0;layer.x.minorticks=1;layer.x.ticklength=10;layer.x.label.font=font(Arial);layer.x.label.bold=1;layer.x.label.pt=20;"
        )

        if norm:
            for ii, (x, yp) in enumerate(lines):
                ln = "Guide" + str(ii + 1)
                lt(
                    f"draw -n {ln} -l {{{x},{yp-.192:.4f},{x},{yp+.204:.4f}}};{ln}.linewidth=1.15;{ln}.linetype=3;{ln}.attach=2;"
                )
        lay = g.add_layer(0)
        lay.activate()
        lt(
            "layer.unit=1;layer.left=0;layer.top=0;layer.width=100;layer.height=100;layer.x.showaxes=0;layer.y.showaxes=0;layer.x.showlabels=0;layer.y.showlabels=0;"
        )
        addlbl(lay, wx, 24)
        addlbl(lay, wyn if norm else wys, 24, 90)
        lay.set_xlim(0, 100, 10)
        lay.set_ylim(0, 100, 10)
        tidy(lay)
        gl.activate()
        print(g.name, len(gl.plot_list()), gl.xlim, gl.ylim)

        return g

    gc = figure(False)
    if two:
        gm = figure(True)
    project = local / "Stack.opju"
    if not op.save(str(project)):
        raise IOError("Origin save failed")
    op.new(asksave=False)
    if not op.open(str(project), asksave=False):
        raise IOError("Cannot reopen")
    book = op.find_book("w", "Signals")
    for i, d in enumerate(samples):
        w = book[i]
        np.testing.assert_allclose(w.to_list(0), d["x"])
        np.testing.assert_allclose(
            w.to_list(2), np.array(d["y"]) + d["offset"], atol=1e-9
        )
        if two:
            np.testing.assert_allclose(
                w.to_list(4), np.array(d["shape"]) + 1.63 * i, atol=1e-9
            )
    for nm in ["SameScale"] + (["Normalized"] if two else []):
        g = op.find_graph(nm)
        if len(g[0].plot_list()) < N + 1:
            raise RuntimeError("Missing traces")
        for ext, width in [("png", 4200), ("pdf", 0)]:
            dest = local / (nm + "." + ext)
            if not g.save_fig(str(dest), width=width) or not dest.stat().st_size:
                raise IOError(dest)
        print(nm, N, "verified")


# Only use the independent Application instance. Never attach to the user's session.
if op.get_lt_str("%X") or op.get_lt_str("%G").upper() not in ("UNTITLED", ""):
    op.detach()
    raise RuntimeError("Expected an independent blank Origin project")
try:
    op.set_show(False)
    op.new(asksave=False)
    run()
finally:
    op.exit()
