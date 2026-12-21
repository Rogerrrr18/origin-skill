"""Author or duplicate an editable graph inside a copy of an Origin project."""
import sys, json, math, re, shutil
from pathlib import Path
import numpy as np
import originpro as op


def check(ok, msg):
    if not ok:
        raise RuntimeError(msg)


def number(x):
    v = float(x)
    check(math.isfinite(v), "Non-finite style parameter")
    return v


def snapshot(g):
    g.activate()
    result = {
        "page": [op.lt_float("page." + k) for k in ("width", "height", "resx", "resy")],
        "layers": [],
    }
    for layer in g:
        layer.activate()
        props = {}
        for key in (
            "left",
            "top",
            "width",
            "height",
            "unit",
            "x.thickness",
            "y.thickness",
            "x.label.pt",
            "y.label.pt",
            "x.ticks",
            "y.ticks",
        ):
            v = op.lt_float("layer." + key)
            if math.isfinite(v):
                props[key] = v
        curves = []
        for i, p in enumerate(layer.plot_list(), 1):
            rec = {"color": list(p.color)}
            for k in (
                "line.width",
                "line.style",
                "symbol.kind",
                "symbol.size",
                "symbol.interior",
            ):
                v = layer.get_float(f"plot{i}.{k}")
                if math.isfinite(v):
                    rec[k] = v
            curves.append(rec)
        result["layers"].append(
            dict(rect=props, plots=curves, x=layer.xlim, y=layer.ylim)
        )
    g[0].activate()
    return result


def numlist(vals):
    return [number(x) for x in vals]


def configure(g, style):
    g.activate()
    if "mm" in style:
        w, h = numlist(style["mm"])
        check(w > 0 and h > 0, "Dimensions must be positive")
        op.lt_exec(
            f"page.kar=0;page.width={w}*page.resx/25.4;page.height={h}*page.resy/25.4;"
        )
    for item in style.get("layers", []):
        lay = g[int(item.get("layer", 1)) - 1]
        lay.activate()
        if "rect" in item:
            l, t, w, h = numlist(item["rect"])
            op.lt_exec(
                f"layer.unit=1;layer.left={l};layer.top={t};layer.width={w};layer.height={h};"
            )
        if "xlim" in item:
            lay.set_xlim(*numlist(item["xlim"]))
        if "ylim" in item:
            lay.set_ylim(*numlist(item["ylim"]))
        for key in ("x", "y", "x2", "y2"):
            for prop, v in item.get(key, {}).items():
                check(
                    prop
                    in (
                        "showaxes",
                        "showlabels",
                        "thickness",
                        "ticks",
                        "minorticks",
                        "ticklength",
                        "label.pt",
                        "label.bold",
                        "label.font",
                    ),
                    "Unknown axis property",
                )
                if prop == "label.font":
                    check(re.fullmatch(r"[\w -]+", v), "Invalid font")
                    arg = f"font({v})"
                else:
                    arg = number(v)
                op.lt_exec(f"layer.{key}.{prop}={arg};")
        for name in item.get("remove_labels", []):
            if lay.label(name):
                lay.remove_label(name)
        for i, row in enumerate(item.get("guides", [])):
            x1, y1, x2, y2 = numlist(row["xy"])
            name = f"RefMark{i+1}"
            check(not lay.label(name), "Guide already exists")
            op.lt_exec(
                f"draw -n {name} -l {{{x1},{y1},{x2},{y2}}};{name}.linewidth={number(row.get('pt',1))};{name}.linetype={int(row.get('style',3))};{name}.attach=2;"
            )


def main(plan, out):
    out.mkdir(exist_ok=False, parents=True)
    if plan.get("project"):
        f = Path(plan["project"]).resolve(strict=True)
        check(f.suffix.lower() in (".opj", ".opju"), "Expected Origin project")
        copy = out / ("input" + f.suffix)
        shutil.copyfile(f, copy)
        check(op.open(str(copy), asksave=False), "Cannot open copy")
    else:
        op.new(asksave=False)
    pages = {p.name for p in op.pages()}
    report = dict(original_pages=sorted(pages))
    if plan.get("inspect"):
        for page in list(op.pages()):
            if isinstance(page, op.GPage):
                report[page.name] = snapshot(page)
                page.save_fig(str(out / (page.name + ".png")), width=1200)
        (out / "inventory.json").write_text(json.dumps(report, indent=2), "utf8")
        return
    src = plan.get("graph")
    if src:
        ref = op.find_graph(src)
        check(ref and ref.name == src, "Specify source graph short name")
        report["reference"] = snapshot(ref)
        ref.save_fig(str(out / "reference.png"), width=1600)
        ref.activate()
        g = ref.duplicate()
        check(g.name not in pages, "Graph duplication failed")
    else:
        g = op.new_graph(template=plan.get("template", "line"))
    name = plan.get("name", "Replica")
    check(
        re.fullmatch("[A-Za-z][A-Za-z0-9]{0,24}", name)
        and name.lower() not in {s.lower() for s in pages},
        "Choose a unique graph short name",
    )
    g.name = name
    check(g.name == name, "Name conflict")
    report["graph"] = name
    series = plan.get("series", [])
    if series:
        b = op.new_book("w", lname="Data for " + name)
        bookname = b.name
        report["book"] = bookname
    for idx, d in enumerate(series):
        sheet = b[0] if idx == 0 else b.add_sheet()
        xx, yy = numlist(d["x"]), numlist(d["y"])
        check(len(xx) == len(yy) > 0, "Mismatched X/Y")
        sheet.from_list(0, xx, d.get("xname", "X"), axis="X")
        sheet.from_list(1, yy, d["name"], axis="Y")
        if "text" in d:
            check(len(d["text"]) == len(xx), "Mismatched labels")
            sheet.from_list(2, d["text"], "Label", axis="L")
        g.activate()
        lay = g[int(d.get("layer", 1)) - 1]
        lay.activate()
        if "plot" in d:
            p = lay.plot_list()[int(d["plot"]) - 1]
            p.change_data(sheet, x="A", y="B")
        else:
            p = lay.add_plot(
                sheet, colx=0, coly=1, type=d.get("type", "s" if "text" in d else "l")
            )
        check(p, "Failed to create plot")
        if "color" in d:
            check(re.fullmatch("#[0-9a-fA-F]{6}", d["color"]), "Expected RGB hex")
            p.color = d["color"]
        for key, attr in [
            ("symbol", "symbol_kind"),
            ("size_pt", "symbol_size"),
            ("interior", "symbol_interior"),
        ]:
            if key in d:
                setattr(p, attr, number(d[key]) if key == "size_pt" else int(d[key]))
        if "line_style" in d:
            p.set_cmd("-d " + str(int(d["line_style"])))
        if "width_pt" in d:
            prop = f"plot{p.index()+1}.line.width"
            target = number(d["width_pt"])
            lay.set_float(prop, target)
            check(abs(lay.get_float(prop) - target) < 0.01, "Unexpected line width")
        if "text" in d:
            font = d.get("font", "Arial")
            check(re.fullmatch(r"[\w -]+", font), "Invalid font")
            p.set_cmd(
                "-z 0.01",
                "-q 1",
                "-qm 5",
                "-j -qms %(col(C)[i]$)",
                f"-qf font({font})",
                "-qb " + str(int(d.get("bold", 1))),
                "-qs " + str(number(d.get("pt", 12))),
                "-qp 1",
                "-qc " + str(int(d.get("text_color", 1))),
                "-qr " + str(number(d.get("angle", 0))),
            )
    configure(g, plan)
    report["before_save"] = snapshot(g)
    project = out / "Result.opju"
    check(op.save(str(project)), "Save failed")
    op.new(asksave=False)
    check(op.open(str(project), asksave=False), "Reopen failed")
    check(pages.issubset({p.name for p in op.pages()}), "Missing original page")
    if series:
        b = op.find_book("w", bookname)
        for i, d in enumerate(series):
            for j, k in enumerate(("x", "y")):
                np.testing.assert_allclose(b[i].to_list(j), d[k])
    g = op.find_graph(name)
    report["reopened"] = snapshot(g)
    if src:
        check(
            snapshot(op.find_graph(src)) == report["reference"],
            "Original graph changed",
        )
        report["same_recorded_style"] = report["reference"] == report["reopened"]
    (out / "audit.json").write_text(json.dumps(report, indent=2), "utf8")
    check(report["before_save"] == report["reopened"], "Compare saved style with audit")
    g.activate()
    for ext, width in [
        ("png", 1600),
        ("pdf", 0),
        ("hi.png", int(plan.get("pixels", 4200))),
    ]:
        check(g.save_fig(str(out / ("Result." + ext)), width=width), "Export failed")
    print(name, "verified", report.get("same_recorded_style"))


if __name__ == "__main__":
    plan = json.loads(Path(sys.argv[1]).read_text("utf-8-sig"))
    if op.get_lt_str("%X") or op.get_lt_str("%G").upper() not in ("UNTITLED", ""):
        op.detach()
        raise RuntimeError("Expected independent Origin instance")
    try:
        op.set_show(False)
        main(plan, Path(sys.argv[2]).resolve())
    finally:
        op.exit()
