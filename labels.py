"""Printable tube labels: QR code of the persistent ID, sample code and a few facts, sized in millimetres.

The QR code holds only the tube's persistent ID (a UUID, 29 x 29 modules), so a 2D barcode scanner
typing into PurifyLog's search box opens that tube. Everything a person needs is printed as text.
"""
from __future__ import annotations

from html import escape

import db
import qr

MAX_LABELS = 1000

FORMATS = {
    "sheet-38x21": {"name": "A4 sheet: 65 labels of 38.1 × 21.2 mm (Avery L7651 / J8651 layout)",
                    "w": 38.1, "h": 21.2, "cols": 5, "rows": 13, "top": 10.7, "left": 4.75, "hgap": 2.5, "vgap": 0.0},
    "roll-38x13": {"name": "Label printer: 38 × 13 mm (1.5–2 mL tubes, cryovials)", "w": 38.0, "h": 13.0},
    "roll-50x25": {"name": "Label printer: 50 × 25 mm (boxes, bags, 15–50 mL tubes)", "w": 50.0, "h": 25.0},
}


def _fmt_num(v) -> str:
    if v is None or v == "":
        return ""
    try:
        x = float(v)
    except (TypeError, ValueError):
        return str(v)
    return f"{x:g}"


def label_data(sample_ids: list[int]) -> list[dict]:
    """Facts printed on each label, in the order the ids were given."""
    state = db.state_payload()
    constructs = {c["id"]: c for c in state["constructs"]}
    pools = {p["id"]: p for p in state["pools"]}
    samples = {s["id"]: s for s in state["physical_samples"]}
    out = []
    for sid in sample_ids:
        s = samples.get(sid)
        if not s:
            continue
        c = constructs.get(s.get("construct_id")) or {}
        amount = " ".join(x for x in (_fmt_num(s.get("amount_value")), s.get("amount_unit") or "") if x).strip()
        pool = pools.get(s.get("pool_id")) or {}
        conc = _fmt_num(pool.get("concentration_mg_ml"))
        facts = [x for x in (amount, f"{conc} mg/mL" if conc and s.get("pool_id") else "", (s.get("created_at") or "")[:10]) if x]
        loc = s.get("location") or {}
        place = " ".join(x for x in (loc.get("box"), loc.get("position")) if x)
        out.append({"id": sid, "uid": s.get("uid") or "", "code": s["sample_code"], "type": s.get("sample_type") or "",
                    "target": c.get("target_name") or "", "facts": " · ".join(facts), "place": place})
    return out


def _split_code(code: str) -> list[str]:
    """Break a long sample code at the hyphen nearest its middle (DEMO001-E002- / PUR01-P02-A05)."""
    cuts = [i for i, ch in enumerate(code) if ch == "-"]
    if not cuts:
        return [code]
    mid = len(code) / 2
    i = min(cuts, key=lambda c: abs(c + 1 - mid))
    return [code[:i + 1], code[i + 1:]]


def _label_html(d: dict, w: float, h: float) -> str:
    pad = 1.0
    q = min(h - 2 * pad, w * 0.36)                    # square QR code; leaves room for readable text
    text_w = w - q - 3 * pad
    big = h >= 20
    cap = 3.0 if big else 2.3
    small_mm = 2.0 if big else 1.6
    one_line = text_w / max(len(d["code"]), 1) / 0.6  # monospace ≈ 0.6 em per character
    code_lines = [d["code"]] if one_line >= min(cap, 1.9) else _split_code(d["code"])
    code_mm = min(cap, text_w / max(len(x) for x in code_lines) / 0.6)
    lines = [f'<div class="code" style="font-size:{code_mm:.2f}mm">{escape(x)}</div>' for x in code_lines]
    if d["target"]:
        lines.append(f'<div class="ln b" style="font-size:{small_mm:.2f}mm">{escape(d["target"])}</div>')
    facts = d["facts"].split(" · ") if d["facts"] else []
    if big:   # amount and concentration, then date, then box and position, each on its own line
        date = [f for f in facts if len(f) == 10 and f[4] == "-"]
        rest = [f for f in facts if f not in date]
        extra = [" · ".join(rest), " · ".join(date), d["place"]]
    else:
        extra = [d["facts"]]
    for text in extra:
        if text:
            lines.append(f'<div class="ln" style="font-size:{small_mm:.2f}mm">{escape(text)}</div>')
    code = qr.svg(d["uid"], quiet=2) if d["uid"] else ""   # 2-module margin inside, plus the label padding
    return (f'<div class="label" style="width:{w}mm;height:{h}mm;padding:{pad}mm">'
            f'<div class="qr" style="width:{q:.2f}mm;height:{q:.2f}mm">{code}</div>'
            f'<div class="txt" style="width:{text_w:.2f}mm;margin-left:{pad}mm">{"".join(lines)}</div></div>')


def page(sample_ids: list[int], fmt: str = "sheet-38x21", skip: int = 0) -> dict:
    if fmt not in FORMATS:
        raise ValueError(f"Unknown label format {fmt!r}.")
    ids = [int(i) for i in sample_ids][: MAX_LABELS + 1]
    if len(ids) > MAX_LABELS:
        raise ValueError(f"At most {MAX_LABELS} labels at a time. Filter the inventory to fewer tubes.")
    data = label_data(ids)
    if not data:
        raise ValueError("No tubes selected.")
    f = FORMATS[fmt]
    w, h = f["w"], f["h"]
    css = ["*{box-sizing:border-box;margin:0}", "body{font-family:Arial,Helvetica,sans-serif;color:#000;background:#e9eef0}",
           ".label{display:flex;align-items:center;overflow:hidden;background:#fff;page-break-inside:avoid;break-inside:avoid}",
           ".qr{flex:none}.qr svg{display:block;width:100%;height:100%}",
           ".txt{overflow:hidden;line-height:1.15}",
           ".code{font-family:'DejaVu Sans Mono',Consolas,'Courier New',monospace;font-weight:700;white-space:nowrap;letter-spacing:-.02em}",
           ".ln{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.b{font-weight:700}",
           ".bar{font:14px system-ui,sans-serif;background:#13232c;color:#fff;padding:12px 16px;display:flex;gap:14px;align-items:center;flex-wrap:wrap}",
           ".bar button{font:inherit;font-weight:700;border:0;border-radius:8px;padding:8px 14px;background:#1d7a70;color:#fff;cursor:pointer}",
           ".bar span{opacity:.85}", "@media print{.bar{display:none}body{background:#fff}}"]
    labels = [_label_html(d, w, h) for d in data]
    if "cols" in f:
        per_page = f["cols"] * f["rows"]
        skip = max(0, min(int(skip or 0), per_page - 1))
        cells = [""] * skip + labels
        sheets = []
        for start in range(0, len(cells), per_page):
            chunk = cells[start:start + per_page]
            chunk += [""] * (per_page - len(chunk))
            grid = "".join(c or f'<div class="label empty" style="width:{w}mm;height:{h}mm"></div>' for c in chunk)
            sheets.append(f'<div class="sheet">{grid}</div>')
        css += ["@page{size:A4;margin:0}",
                f".sheet{{width:210mm;height:297mm;padding:{f['top']}mm {f['left']}mm 0;display:grid;"
                f"grid-template-columns:repeat({f['cols']},{w}mm);grid-auto-rows:{h}mm;column-gap:{f['hgap']}mm;row-gap:{f['vgap']}mm;"
                "background:#fff;margin:16px auto;box-shadow:0 2px 12px rgba(0,0,0,.15);page-break-after:always;break-after:page}",
                ".label.empty{background:transparent}",
                "@media print{.sheet{margin:0;box-shadow:none}.sheet:last-child{page-break-after:auto;break-after:auto}}"]
        body = "".join(sheets)
        n_pages = len(sheets)
    else:
        css += [f"@page{{size:{w}mm {h}mm;margin:0}}",
                ".roll{display:flex;flex-direction:column;align-items:center;gap:6px;padding:16px}",
                ".roll .label{box-shadow:0 1px 4px rgba(0,0,0,.25)}",
                "@media print{.roll{display:block;padding:0}.roll .label{box-shadow:none;page-break-after:always;break-after:page}"
                ".roll .label:last-child{page-break-after:auto;break-after:auto}}"]
        body = f'<div class="roll">{"".join(labels)}</div>'
        n_pages = len(labels)
    bar = (f'<div class="bar"><button id="print" type="button">Print {len(data)} label{"s" if len(data) != 1 else ""}</button>'
           f'<span>{escape(f["name"])}. Print at 100% (actual size), not “fit to page”.</span></div>')
    html = (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>PurifyLog labels ({len(data)})</title>'
            f'<style>{"".join(css)}</style></head><body>{bar}{body}</body></html>')
    return {"html": html, "count": len(data), "pages": n_pages, "format": fmt}
