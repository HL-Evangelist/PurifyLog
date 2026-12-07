"""Vendor-neutral chromatogram reader.

Reads the curve exports that FPLC software can write, whatever the brand:

* text tables (CSV, TSV, TXT, ASC), for example
    - Cytiva UNICORN "ASCII (.asc)" curve export (ÄKTA): one volume column
      per curve, a curve-name row and a unit row;
    - Bio-Rad ChromLab "Export as .csv" (NGC): one volume column per curve,
      headers such as ``UV1 (280 nm)_volume`` / ``UV1 (280 nm)_mAU``;
    - Bio-Rad BioLogic / QuadTec ".TXT" export: ``key,value`` lines, trace
      definitions, then one shared Time column;
    - any spreadsheet saved as CSV with a volume or time column;
* AIA / ANDI chromatography files (``.cdf``, ASTM E1947, netCDF classic),
  which UNICORN, OpenLab, Chromeleon, Clarity, LabSolutions and Empower can
  write.

The original file is kept unchanged by the caller; this module only extracts
a summary for search, review and machine learning: which curves exist, the
run length, the UV maximum, an approximate peak list, fraction marks and a
small down-sampled trace for display. Peak positions are approximate and are
not a replacement for integration in the instrument software.

Standard library only.
"""
from __future__ import annotations

import bisect
import csv
import hashlib
import io
import math
import re
import struct
from typing import Any

PARSER_VERSION = "1.0.0"
MAX_TRACE_POINTS = 400
MAX_PEAKS = 8

ACCEPTED_EXTENSIONS = (".csv", ".tsv", ".txt", ".asc", ".dat", ".cdf", ".xlsx", ".ods")


class ChromatogramError(ValueError):
    """The file could not be read as a chromatogram."""


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------

_NUM_RE = re.compile(r"^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$")
_NUM_COMMA_RE = re.compile(r"^[+-]?\d+,\d+(?:[eE][+-]?\d+)?$")
_MISSING = {"", "nan", "-nan", "na", "n/a", "null", "none", "inf", "-inf"}


def _decode(data: bytes) -> str:
    if data.startswith(b"\xef\xbb\xbf"):
        return data[3:].decode("utf-8", "replace")
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16", "replace")
    # UTF-16 without a BOM: every other byte is zero in the first lines.
    head = data[:400]
    if head and head.count(b"\x00") > len(head) // 3:
        enc = "utf-16-le" if head[1:2] == b"\x00" else "utf-16-be"
        return data.decode(enc, "replace")
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("cp1252", "replace")


def _round(v: float | None, sig: int = 5) -> float | None:
    if v is None or not math.isfinite(v):
        return None
    if v == 0:
        return 0.0
    return round(v, max(0, sig - 1 - int(math.floor(math.log10(abs(v))))))


class _Num:
    """Parses numbers with either a decimal point or a decimal comma."""

    def __init__(self, decimal_comma: bool):
        self.decimal_comma = decimal_comma

    def __call__(self, cell: str) -> float | None:
        s = cell.strip().strip('"').strip()
        if s.lower() in _MISSING:
            return None
        if self.decimal_comma and _NUM_COMMA_RE.match(s):
            s = s.replace(",", ".")
        if not _NUM_RE.match(s):
            return None
        v = float(s)
        return v if math.isfinite(v) else None

    def is_num(self, cell: str) -> bool:
        return self(cell) is not None


# ---------------------------------------------------------------------------
# Curve classification
# ---------------------------------------------------------------------------

def _wavelength(text: str) -> int | None:
    m = re.search(r"(\d{3})(?:\.\d+)?\s*nm", text, re.I)
    if not m:
        m = re.search(r"UV\s*\d?\s*_\s*(\d{3})\b", text, re.I)
    if m:
        wl = int(m.group(1))
        if 190 <= wl <= 900:
            return wl
    return None


def _unit_of(text: str) -> str:
    t = text
    for pat, unit in (
        (r"\bmAU\b", "mAU"), (r"\bAU\b", "AU"), (r"mS\s*/\s*cm", "mS/cm"), (r"\bmS\b", "mS/cm"),
        (r"\bMPa\b", "MPa"), (r"\bpsi\b", "psi"), (r"\bkPa\b", "kPa"), (r"\bbar\b", "bar"),
        (r"°\s*C|\bdeg\s*C\b", "°C"), (r"%", "%"), (r"ml\s*/\s*min", "mL/min"),
        (r"\bml\b|\bmL\b|_volume\b|\bvolume\b", "mL"), (r"\bmin(?:utes?)?\b", "min"),
        (r"\bs(?:ec(?:onds?)?)?\b", "s"), (r"\bpH\b", "pH"),
    ):
        if re.search(pat, t, re.I):
            return unit
    return ""


def _kind_of(text: str) -> str:
    t = text.lower()
    if "fraction" in t or "tube number" in t:
        return "Fractions"
    if re.search(r"logbook|inject|event|run log|marker", t):
        return "Events"
    if re.search(r"cond|ms/cm", t):
        return "Conductivity"
    if re.search(r"pressure|\bmpa\b|\bpsi\b|\bkpa\b|\bbar\b", t):
        return "Pressure"
    if re.search(r"\bph\b", t):
        return "pH"
    if re.search(r"temp|°c", t):
        return "Temperature"
    if re.search(r"%\s*b\b|conc\s*b|\bconc\b|gradient|\bbuffer b\b|^%$|_%$|\(%\)", t):
        return "%B"
    if re.search(r"\buv|mau|\bau\b|absorb|a280|a260|quadtec|\bnm\b|\buv\d", t):
        return "UV"
    if re.search(r"flow", t):
        return "Flow"
    return "Other"


def _x_kind(text: str) -> str | None:
    """'volume', 'time' or None for a header text."""
    t = text.lower().strip()
    if re.search(r"mau|\bau\b|ms/cm|/\s*min|/\s*h\b|flow", t):
        return None
    if re.search(r"(^|[\s_(])(ml|volume|vol)\b", t) or t in ("ml", "(ml)"):
        return "volume"
    if re.search(r"(^|[\s_(])(time|min|minutes?|sec|seconds?|retention)\b", t) or t in ("s", "(s)", "min", "(min)"):
        return "time"
    return None


def _clean_curve_name(name: str) -> tuple[str, str]:
    """Strip UNICORN 'Result:10_' prefixes and ChromLab '_volume' suffixes.

    Returns (curve name, run name found in the prefix or '')."""
    name = name.strip().strip('"').strip()
    run = ""
    if ":" in name:
        run, _, rest = name.rpartition(":")
        rest = re.sub(r"^\d+_", "", rest)
        name = rest or name
    name = re.sub(r"_(volume|time|ml|min)$", "", name, flags=re.I)
    name = re.sub(r"\s*\((?:mAU|AU|mS/cm|%|psi|MPa|kPa|bar|ml|mL|min|s|°C|ml/min|mL/min)\)$", "", name)
    return name.strip() or "Curve", run.strip()


# ---------------------------------------------------------------------------
# Text tables
# ---------------------------------------------------------------------------

def _sniff_delimiter(lines: list[str]) -> str:
    """Pick the delimiter that splits the data lines into the most numbers
    (a decimal comma counts as a number for ';' and tab), then the most
    consistent column count."""
    body = [ln for ln in lines[:400] if ln.strip()]
    sample = body[-80:] if len(body) > 80 else body
    best, best_score = ",", (-1.0, -1.0)
    for d in ("\t", ";", ","):
        num = _Num(decimal_comma=(d != ","))
        counts, numeric, total = [], 0, 0
        for ln in sample:
            cells = [c for c in ln.split(d)]
            counts.append(len(cells))
            filled = [c for c in cells if c.strip()]
            total += len(filled)
            numeric += sum(1 for c in filled if num.is_num(c))
        if not counts or max(counts) < 2:
            continue
        common = max(set(counts), key=counts.count)
        score = (round(numeric / total, 2) if total else 0.0, counts.count(common) / len(counts))
        if score > best_score:
            best, best_score = d, score
    return best


def _data_start(rows: list[list[str]], num: _Num) -> int:
    """First row of the numeric block: at least two numbers, and the next
    rows also hold numbers (this skips count rows such as UNICORN's '10  10')."""
    n = len(rows)
    for i in range(n):
        if sum(1 for c in rows[i] if num.is_num(c)) < 2:
            continue
        follow = [r for r in rows[i + 1:i + 4] if any(c.strip() for c in r)]
        if follow and all(any(num.is_num(c) for c in r) for r in follow):
            return i
        if not follow and i == n - 1:
            return i
    raise ChromatogramError("No block of numbers was found. Export the curves as text (CSV, TXT or ASC) with one row per data point.")


_UNIT_TOKENS = {"ml", "min", "s", "sec", "mau", "au", "ms/cm", "%", "mpa", "psi", "bar", "kpa", "°c", "c", "ph", "ml/min",
                "fractions", "fraction", "logbook", "injection", "nm", "cv", "mm", "mv", "a.u.", "%b", "units"}


def _is_units_row(cells: list[str]) -> bool:
    filled = [c.strip().strip("()").strip().lower() for c in cells if c.strip()]
    return bool(filled) and all(c in _UNIT_TOKENS for c in filled)


def _run_name_row(cells: list[str]) -> bool:
    filled = [c for c in cells if c]
    return len(filled) >= 3 and len(set(filled)) == 1


def _header_rows(rows: list[list[str]], start: int, num: _Num) -> tuple[list[list[str]], int]:
    """The text row just above the data block (column names), plus the row
    above it when the first one only holds units (UNICORN: names, then units).

    A row whose cells are all identical (ChromLab repeats the run name over
    every column) is metadata, not a header."""
    def usable(i: int) -> list[str] | None:
        if i < 0:
            return None
        cells = [c.strip() for c in rows[i]]
        filled = [c for c in cells if c]
        if not filled or _run_name_row(cells) or all(num.is_num(c) for c in filled):
            return None
        return cells
    first = usable(start - 1)
    if first is None:
        raise ChromatogramError("The numbers have no column names above them, so the curves cannot be identified.")
    if _is_units_row(first):
        names = usable(start - 2)
        if names is not None:
            return [names, first], start - 2
    return [first], start - 1


def _metadata(rows: list[list[str]], end: int) -> dict[str, str]:
    meta: dict[str, str] = {}
    for r in rows[:end][:80]:
        cells = [c.strip().strip('"').strip() for c in r]
        filled = [c for c in cells if c]
        if not filled:
            continue
        if _run_name_row(cells):
            meta.setdefault("Run name", filled[0])
            continue
        key = filled[0].rstrip(":").strip()
        if _NUM_RE.match(key):
            continue
        if len(filled) == 1:
            if ":" in key:
                key, _, val = key.partition(":")
                meta.setdefault(key.strip(), val.strip())
            continue
        if len(key) <= 60:
            meta.setdefault(key, " ".join(filled[1:]))
    return meta


def _column_label(hdr: list[list[str]], j: int) -> str:
    parts = [r[j].strip().strip('"').strip() for r in hdr if j < len(r) and r[j].strip()]
    return " ".join(parts)


def _cell(r: list[str], j: int) -> str:
    return r[j] if j < len(r) else ""


def _parse_text(data: bytes, filename: str) -> dict[str, Any]:
    text = _decode(data)
    lines = text.splitlines()
    if not any(ln.strip() for ln in lines):
        raise ChromatogramError("The file is empty.")
    delim = _sniff_delimiter(lines)
    rows = list(csv.reader(lines, delimiter=delim))
    sample_cells = [c.strip() for r in rows[:400] for c in r]
    comma_nums = sum(1 for c in sample_cells if _NUM_COMMA_RE.match(c))
    dot_nums = sum(1 for c in sample_cells if re.match(r"^[+-]?\d+\.\d+$", c))
    return _parse_rows(rows, filename, decimal_comma=(delim != "," and comma_nums > dot_nums), delim=delim)


def _parse_sheet(data: bytes, filename: str) -> dict[str, Any]:
    import xlsx_io
    try:
        sheets = xlsx_io.read_sheets(data, None, allow_formulas=True, max_rows=300000, max_cols=200)
    except ValueError as e:
        raise ChromatogramError(str(e))
    for name, rows in sheets.items():
        text_rows = [["" if v is None else (repr(v) if isinstance(v, float) else str(v)) for v in r] for r in rows]
        try:
            parsed = _parse_rows(text_rows, filename, decimal_comma=False, delim="sheet")
            parsed["metadata"].setdefault("Sheet", name)
            return parsed
        except ChromatogramError:
            continue
    raise ChromatogramError("No sheet in this workbook holds a curve table (a volume or time column followed by curve columns).")


def _parse_rows(rows: list[list[str]], filename: str, decimal_comma: bool, delim: str) -> dict[str, Any]:
    num = _Num(decimal_comma=decimal_comma)
    start = _data_start(rows, num)
    hdr, hdr_start = _header_rows(rows, start, num)
    meta = _metadata(rows, hdr_start)
    width = 0
    for r in rows[start:start + 200]:
        filled = [j for j, c in enumerate(r) if c.strip()]
        if filled:
            width = max(width, filled[-1] + 1)
    for r in hdr:
        filled = [j for j, c in enumerate(r) if c.strip()]
        if filled:
            width = max(width, filled[-1] + 1)
    labels = [_column_label(hdr, j) for j in range(width)]

    # Hints from metadata lines such as "QuadTec 1, (280.0 nm), AU" or "Time,Second".
    def hint(label: str) -> str:
        return meta.get(label, "") if label else ""

    full = [f"{lab} {hint(lab)}".strip() for lab in labels]
    xk = [_x_kind(f) for f in full]
    data_rows = rows[start:]

    # Paired layout: every even column is the volume/time axis of the next one.
    pairs = list(range(0, width - 1, 2))
    paired = (width >= 2 and width % 2 == 0 and all(xk[j] for j in pairs) and not any(xk[j + 1] for j in pairs))

    curves: list[dict[str, Any]] = []
    x_kind = None
    if paired:
        for j in pairs:
            if len(hdr) >= 2:
                raw_name = _cell(hdr[0], j).strip() or _cell(hdr[0], j + 1).strip()
                unit_text = _cell(hdr[-1], j + 1)
            else:
                raw_name = labels[j]
                y_label = labels[j + 1]
                unit_text = y_label.rpartition("_")[2] if "_" in y_label else y_label
                if not raw_name or _x_kind(raw_name) and not re.search(r"_(volume|time)$", raw_name, re.I):
                    raw_name = y_label.rpartition("_")[0] if "_" in y_label else y_label
            name, run = _clean_curve_name(raw_name)
            if run:
                meta.setdefault("Run name", run)
            xs, ys, texts = [], [], []
            for r in data_rows:
                xv = num(_cell(r, j))
                if xv is None:
                    continue
                cell = _cell(r, j + 1)
                yv = num(cell)
                raw = cell.strip().strip('"').strip()
                if yv is None and (not raw or raw.lower() in _MISSING):
                    continue
                xs.append(xv)
                ys.append(yv)
                texts.append(raw if yv is None else "")
            if xs:
                curves.append(_curve(name, f"{unit_text} {hint(labels[j + 1])}", xs, ys, texts, xk[j] or "volume", labels[j]))
        x_kind = "volume" if any(c["x_kind"] == "volume" for c in curves) else "time"
    else:
        candidates = [j for j in range(width) if xk[j]]
        if not candidates:
            raise ChromatogramError("No volume or time column was found. Name one column 'Volume (mL)' or 'Time (min)'.")
        def column_values(j: int) -> list[float | None]:
            return [num(_cell(r, j)) for r in data_rows]
        vol = [j for j in candidates if xk[j] == "volume"]
        xj = vol[0] if vol else candidates[0]
        xs_all = column_values(xj)
        if xk[xj] == "volume" and sum(1 for v in xs_all if v is not None) < 2 and len(candidates) > 1:
            xj = next(j for j in candidates if j != xj)
            xs_all = column_values(xj)
        x_kind = xk[xj]
        x_label = full[xj]
        for j in range(width):
            if j == xj or xk[j] or not labels[j]:
                continue
            h = hint(labels[j])
            if h.strip().lower().startswith("<not"):
                continue
            name, run = _clean_curve_name(labels[j])
            if run:
                meta.setdefault("Run name", run)
            xs, ys, texts = [], [], []
            for r, xv in zip(data_rows, xs_all):
                if xv is None:
                    continue
                cell = _cell(r, j)
                yv = num(cell)
                raw = cell.strip().strip('"').strip()
                if yv is None and (not raw or raw.lower() in _MISSING):
                    continue
                xs.append(xv)
                ys.append(yv)
                texts.append(raw if yv is None else "")
            if xs:
                curves.append(_curve(name, f"{labels[j]} {h}", xs, ys, texts, x_kind, x_label))
    if not curves:
        raise ChromatogramError("Columns were found, but none holds a curve with numbers.")

    fmt, vendor = _guess_vendor(filename, delim, paired, meta, labels)
    return {"format": fmt, "vendor_hint": vendor, "metadata": meta, "curves": curves, "x_kind": x_kind}


def _curve(name: str, unit_text: str, xs: list[float], ys: list[float | None], texts: list[str], x_kind: str, x_label: str) -> dict[str, Any]:
    kind = _kind_of(f"{name} {unit_text}")
    unit = _unit_of(unit_text) or _unit_of(name)
    if kind == "Other" and unit in ("mAU", "AU"):
        kind = "UV"
    x_unit = "mL" if x_kind == "volume" else ("s" if re.search(r"\bs(ec(onds?)?)?\b", x_label, re.I) and not re.search(r"\bmin", x_label, re.I) else "min")
    return {"name": name or kind, "kind": kind, "unit": unit, "wavelength_nm": _wavelength(f"{name} {unit_text}") if kind == "UV" else None,
            "x_kind": x_kind, "x_unit": x_unit, "x": xs, "y": ys, "labels": texts}


def _guess_vendor(filename: str, delim: str, paired: bool, meta: dict[str, str], labels: list[str]) -> tuple[str, str]:
    joined = " ".join(labels)
    if "Export Format Version" in meta or any(k.startswith("QuadTec") for k in meta) or "QuadTec" in joined:
        return "text", "Bio-Rad BioLogic / QuadTec text export"
    if paired and re.search(r"_volume\b", joined):
        return "text", "Bio-Rad ChromLab (NGC) CSV export"
    if paired and (filename.lower().endswith(".asc") or re.search(r":\d+_", joined)):
        return "text", "Cytiva UNICORN (ÄKTA) ASCII curve export"
    return "text", "Generic text table"


# ---------------------------------------------------------------------------
# AIA / ANDI (netCDF classic)
# ---------------------------------------------------------------------------

_NC_TYPES = {1: ("b", 1), 2: ("c", 1), 3: ("h", 2), 4: ("i", 4), 5: ("f", 4), 6: ("d", 8)}


class _NC:
    def __init__(self, data: bytes):
        if data[:3] != b"CDF" or data[3] not in (1, 2):
            raise ChromatogramError("Not an AIA/ANDI (.cdf, netCDF classic) file.")
        self.data = data
        self.offset64 = data[3] == 2
        self.pos = 4
        self.numrecs = self._int()
        self.dims = self._dims()
        self.gatts = self._atts()
        self.vars = self._vars()

    def _take(self, n: int) -> bytes:
        if self.pos + n > len(self.data):
            raise ChromatogramError("The .cdf file is truncated.")
        b = self.data[self.pos:self.pos + n]
        self.pos += n
        return b

    def _int(self) -> int:
        return struct.unpack(">i", self._take(4))[0]

    def _name(self) -> str:
        n = self._int()
        s = self._take(n).decode("utf-8", "replace")
        self._take((4 - n % 4) % 4)
        return s

    def _values(self, nc_type: int, n: int) -> Any:
        if nc_type not in _NC_TYPES:
            raise ChromatogramError(f"Unsupported netCDF type {nc_type}.")
        code, size = _NC_TYPES[nc_type]
        raw = self._take(n * size)
        self._take((4 - (n * size) % 4) % 4)
        if code == "c":
            return raw.decode("utf-8", "replace").rstrip("\x00").strip()
        vals = struct.unpack(f">{n}{code}", raw)
        return vals[0] if n == 1 else list(vals)

    def _list_header(self) -> int:
        tag = self._int()
        n = self._int()
        if tag == 0 and n == 0:
            return 0
        return n

    def _dims(self) -> list[tuple[str, int]]:
        return [(self._name(), self._int()) for _ in range(self._list_header())]

    def _atts(self) -> dict[str, Any]:
        out: dict[str, Any] = {}
        for _ in range(self._list_header()):
            name = self._name()
            t = self._int()
            n = self._int()
            out[name] = self._values(t, n)
        return out

    def _vars(self) -> dict[str, dict[str, Any]]:
        out: dict[str, dict[str, Any]] = {}
        for _ in range(self._list_header()):
            name = self._name()
            dimids = [self._int() for _ in range(self._int())]
            atts = self._atts()
            t = self._int()
            vsize = self._int()
            begin = struct.unpack(">q" if self.offset64 else ">i", self._take(8 if self.offset64 else 4))[0]
            out[name] = {"dimids": dimids, "atts": atts, "type": t, "vsize": vsize, "begin": begin}
        return out

    def is_record(self, v: dict[str, Any]) -> bool:
        return bool(v["dimids"]) and self.dims[v["dimids"][0]][1] == 0

    def read(self, name: str) -> Any:
        v = self.vars.get(name)
        if v is None:
            return None
        code, size = _NC_TYPES[v["type"]]
        if self.is_record(v):
            rec_vars = [x for x in self.vars.values() if self.is_record(x)]
            per = 1
            for d in v["dimids"][1:]:
                per *= self.dims[d][1]
            recsize = sum(x["vsize"] for x in rec_vars)
            if len(rec_vars) == 1:
                recsize = per * size
            raw = b"".join(self.data[v["begin"] + r * recsize: v["begin"] + r * recsize + per * size] for r in range(self.numrecs))
            n = per * self.numrecs
        else:
            n = 1
            for d in v["dimids"]:
                n *= self.dims[d][1]
            raw = self.data[v["begin"]: v["begin"] + n * size]
        if len(raw) < n * size:
            raise ChromatogramError(f"The .cdf variable {name} is truncated.")
        if code == "c":
            if len(v["dimids"]) >= 2:
                width = self.dims[v["dimids"][-1]][1]
                return [raw[i:i + width].decode("utf-8", "replace").rstrip("\x00").strip() for i in range(0, len(raw), width)]
            return raw.decode("utf-8", "replace").rstrip("\x00").strip()
        vals = list(struct.unpack(f">{n}{code}", raw))
        return vals


def _parse_aia(data: bytes, filename: str) -> dict[str, Any]:
    nc = _NC(data)
    y = nc.read("ordinate_values")
    if not isinstance(y, list) or len(y) < 2:
        raise ChromatogramError("The .cdf file has no 'ordinate_values' curve (it may be a mass-spectrometry AIA file).")
    def scalar(name: str, default: float) -> float:
        v = nc.read(name)
        if isinstance(v, list):
            v = v[0] if v else None
        try:
            f = float(v)
            return f if math.isfinite(f) and f > -1e30 else default
        except (TypeError, ValueError):
            return default
    interval = scalar("actual_sampling_interval", 0.0)
    delay = scalar("actual_delay_time", 0.0)
    if interval <= 0:
        run_len = scalar("actual_run_time_length", 0.0)
        interval = run_len / (len(y) - 1) if run_len > 0 else 1.0
    ret_unit = str(nc.gatts.get("retention_unit") or nc.vars.get("ordinate_values", {}).get("atts", {}).get("retention_unit") or "seconds").lower()
    det_unit = str(nc.gatts.get("detector_unit") or "")
    det_name = str(nc.gatts.get("detector_name") or "")
    if "ml" in ret_unit or "milliliter" in ret_unit:
        x_kind, factor, x_unit = "volume", 1.0, "mL"
    elif ret_unit.startswith("min"):
        x_kind, factor, x_unit = "time", 1.0, "min"
    else:
        x_kind, factor, x_unit = "time", 1 / 60.0, "min"
    xs = [(delay + i * interval) * factor for i in range(len(y))]
    ys = [v if (v is not None and math.isfinite(v) and abs(v) < 1e30) else None for v in y]
    name = det_name or "Detector signal"
    kind = _kind_of(f"{name} {det_unit}")
    if kind == "Other":
        kind = "UV"
    curve = {"name": name, "kind": kind, "unit": _unit_of(det_unit) or det_unit, "wavelength_nm": _wavelength(f"{name} {det_unit} {nc.gatts.get('detector_maximum_wavelength','')} nm"),
             "x_kind": x_kind, "x_unit": x_unit, "x": xs, "y": ys, "labels": [""] * len(ys)}
    meta = {}
    for key, label in (("experiment_title", "Run name"), ("sample_name", "Sample"), ("injection_date_time_stamp", "Run date"),
                       ("operator_name", "Operator"), ("source_file_reference", "Source file"), ("detector_name", "Detector"),
                       ("dataset_origin", "Origin"), ("aia_template_revision", "AIA revision")):
        v = nc.gatts.get(key)
        if v not in (None, ""):
            meta[label] = str(v)
    instrument_peaks = []
    rt = nc.read("peak_retention_time")
    if isinstance(rt, list) and rt:
        heights = nc.read("peak_height") or []
        names = nc.read("peak_name") or []
        for i, t in enumerate(rt[:50]):
            if t is None or not math.isfinite(t) or abs(t) > 1e30:
                continue
            p = {"position": _round(t * factor), "source": "instrument software"}
            if isinstance(heights, list) and i < len(heights) and heights[i] is not None and abs(heights[i]) < 1e30:
                p["height"] = _round(heights[i])
            if isinstance(names, list) and i < len(names) and names[i]:
                p["name"] = names[i]
            instrument_peaks.append(p)
    return {"format": "aia", "vendor_hint": "AIA / ANDI chromatography file (.cdf)", "metadata": meta,
            "curves": [curve], "x_kind": x_kind, "instrument_peaks": instrument_peaks}


# ---------------------------------------------------------------------------
# Summary: peaks, fractions, trace
# ---------------------------------------------------------------------------

def _clean_xy(c: dict[str, Any]) -> tuple[list[float], list[float]]:
    pts = [(x, y) for x, y in zip(c["x"], c["y"]) if x is not None and y is not None]
    pts.sort(key=lambda p: p[0])
    return [p[0] for p in pts], [p[1] for p in pts]


def _bin(xs: list[float], ys: list[float], n: int) -> tuple[list[float], list[float]]:
    if len(xs) <= n:
        return xs, ys
    step = len(xs) / n
    ox, oy = [], []
    for b in range(n):
        lo, hi = int(b * step), max(int((b + 1) * step), int(b * step) + 1)
        seg = ys[lo:hi]
        ox.append(sum(xs[lo:hi]) / len(seg))
        oy.append(sum(seg) / len(seg))
    return ox, oy


def _trace(xs: list[float], ys: list[float], n: int = MAX_TRACE_POINTS) -> list[list[float]]:
    """Down-sample keeping extremes, so peaks stay visible."""
    if len(xs) <= n:
        return [[_round(x), _round(y, 4)] for x, y in zip(xs, ys)]
    step = len(xs) / (n // 2)
    out = []
    for b in range(n // 2):
        lo, hi = int(b * step), max(int((b + 1) * step), int(b * step) + 1)
        seg = list(range(lo, min(hi, len(xs))))
        if not seg:
            continue
        i_min = min(seg, key=lambda i: ys[i])
        i_max = max(seg, key=lambda i: ys[i])
        for i in sorted({i_min, i_max}):
            out.append([_round(xs[i]), _round(ys[i], 4)])
    return out


def find_peaks(xs: list[float], ys: list[float], max_peaks: int = MAX_PEAKS) -> tuple[list[dict[str, Any]], float]:
    """Approximate peaks: local maxima of a lightly smoothed curve whose
    prominence is at least 5% of the signal range and well above noise."""
    if len(xs) < 5:
        return [], (min(ys) if ys else 0.0)
    bx, by = _bin(xs, ys, 2000)
    w = max(1, len(by) // 400)
    sm = []
    for i in range(len(by)):
        lo, hi = max(0, i - w), min(len(by), i + w + 1)
        sm.append(sum(by[lo:hi]) / (hi - lo))
    srt = sorted(sm)
    baseline = srt[max(0, len(srt) // 10)]
    top = srt[-1]
    rng = top - baseline
    if rng <= 0:
        return [], baseline
    diffs = sorted(abs(by[i + 1] - by[i]) for i in range(len(by) - 1))
    noise = diffs[len(diffs) // 2] * 1.4826 if diffs else 0.0
    threshold = max(0.05 * rng, 4 * noise)
    peaks = []
    n = len(sm)
    i = 1
    while i < n - 1:
        if sm[i] > sm[i - 1] and sm[i] >= sm[i + 1]:
            j = i
            while j + 1 < n and sm[j + 1] == sm[i]:
                j += 1
            k = (i + j) // 2
            # prominence: descend to the lowest point before a higher one on each side
            left_min, a = sm[k], k
            while a > 0 and sm[a - 1] <= sm[k]:
                a -= 1
                left_min = min(left_min, sm[a])
            right_min, b = sm[k], k
            while b < n - 1 and sm[b + 1] <= sm[k]:
                b += 1
                right_min = min(right_min, sm[b])
            prom = sm[k] - max(left_min, right_min)
            if prom >= threshold:
                half = sm[k] - prom / 2
                l = k
                while l > a and sm[l] > half:
                    l -= 1
                r = k
                while r < b and sm[r] > half:
                    r += 1
                # Refine the apex on the raw points inside the half-height window,
                # so narrow peaks are not flattened by binning and smoothing.
                lo_i, hi_i = bisect.bisect_left(xs, bx[l]), bisect.bisect_right(xs, bx[r])
                if hi_i > lo_i:
                    m = max(range(lo_i, hi_i), key=lambda q: ys[q])
                    apex_x, apex_y = xs[m], max(ys[m], sm[k])
                else:
                    apex_x, apex_y = bx[k], sm[k]
                peaks.append({"position": _round(apex_x), "height": _round(apex_y - baseline, 4), "apex": _round(apex_y, 4),
                              "prominence": _round(prom, 4), "width_half_height": _round(bx[r] - bx[l]),
                              "half_left": _round(bx[l]), "half_right": _round(bx[r])})
            i = j + 1
        else:
            i += 1
    peaks.sort(key=lambda p: -(p["height"] or 0))
    peaks = peaks[:max_peaks]
    peaks.sort(key=lambda p: p["position"] or 0)
    return peaks, baseline


def _fractions(c: dict[str, Any]) -> dict[str, Any] | None:
    marks = []
    if any(c["labels"]):
        # UNICORN: one mark per fraction start; labels are tube names or numbers.
        for x, y, lab in zip(c["x"], c["y"], c["labels"]):
            if not lab and y is not None:
                lab = str(int(y)) if float(y).is_integer() else str(y)
            if lab and not re.match(r"^waste$", lab, re.I):
                marks.append((x, lab))
    elif _strictly_marks(c):
        for x, y in zip(c["x"], c["y"]):
            if y is not None:
                marks.append((x, str(int(y)) if float(y).is_integer() else str(y)))
    else:
        prev = None
        for x, y in zip(c["x"], c["y"]):
            if y is None:
                continue
            if y != prev and y not in (0, 0.0):
                marks.append((x, str(int(y)) if float(y).is_integer() else str(y)))
            prev = y
    if not marks:
        return None
    return {"count": len(marks), "first": marks[0][1], "last": marks[-1][1],
            "start": _round(marks[0][0]), "end": _round(marks[-1][0]),
            "marks": [[_round(x), lab] for x, lab in marks[:400]]}


def _strictly_marks(c: dict[str, Any]) -> bool:
    """A sparse fraction curve (one row per fraction start, as UNICORN writes
    it) rather than a per-point tube-number column (BioLogic)."""
    ys = [y for y in c["y"] if y is not None]
    return 0 < len(ys) < 2000 and len(set(ys)) == len(ys)


def _interp(xs: list[float], ys: list[float], x: float) -> float | None:
    if not xs or x < xs[0] or x > xs[-1]:
        return None
    lo, hi = 0, len(xs) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if xs[mid] <= x:
            lo = mid
        else:
            hi = mid
    if xs[hi] == xs[lo]:
        return ys[lo]
    t = (x - xs[lo]) / (xs[hi] - xs[lo])
    return ys[lo] + t * (ys[hi] - ys[lo])


def _range(c: dict[str, Any]) -> dict[str, Any]:
    ys = [y for y in c["y"] if y is not None]
    if not ys:
        return {}
    return {"min": _round(min(ys), 4), "max": _round(max(ys), 4), "first": _round(ys[0], 4), "last": _round(ys[-1], 4)}


def summarise(parsed: dict[str, Any]) -> dict[str, Any]:
    curves = parsed["curves"]
    for c in curves:
        if c["x_unit"] == "s":
            c["x"] = [x / 60.0 if x is not None else None for x in c["x"]]
            c["x_unit"] = "min"
    uv = [c for c in curves if c["kind"] == "UV" and any(y is not None for y in c["y"])]
    main = None
    if uv:
        main = next((c for c in uv if c["wavelength_nm"] == 280), None) or uv[0]
    x_units = {c["x_unit"] for c in curves}
    x_unit = "mL" if "mL" in x_units else (next(iter(x_units)) if x_units else "")
    all_x = [x for c in curves for x in c["x"] if x is not None]
    out: dict[str, Any] = {
        "parser_version": PARSER_VERSION,
        "format": parsed["format"],
        "vendor_hint": parsed["vendor_hint"],
        "x_unit": x_unit,
        "x_start": _round(min(all_x)) if all_x else None,
        "x_end": _round(max(all_x)) if all_x else None,
        "curves": [],
        "metadata": {k: v for k, v in list(parsed.get("metadata", {}).items())[:40]},
    }
    for c in curves:
        info = {"name": c["name"], "kind": c["kind"], "unit": c["unit"], "x_unit": c["x_unit"],
                "points": sum(1 for y in c["y"] if y is not None) or len(c["x"])}
        if c["wavelength_nm"]:
            info["wavelength_nm"] = c["wavelength_nm"]
        if c["kind"] not in ("Fractions", "Events"):
            info.update(_range(c))
        out["curves"].append(info)
    if main is not None:
        xs, ys = _clean_xy(main)
        scale = 1000.0 if main["unit"] == "AU" else 1.0
        ys = [y * scale for y in ys]
        peaks, baseline = find_peaks(xs, ys)
        out["main_uv"] = {"name": main["name"], "wavelength_nm": main["wavelength_nm"], "unit": "mAU" if main["unit"] in ("AU", "mAU") else main["unit"],
                          "converted_from_AU": scale != 1.0, "max": _round(max(ys), 5) if ys else None, "baseline": _round(baseline, 4),
                          "x_unit": main["x_unit"]}
        out["peaks"] = peaks
        out["trace"] = _trace(xs, ys)
        if peaks:
            top = max(peaks, key=lambda p: p["height"] or 0)
            out["main_peak"] = {"position": top["position"], "height": top["height"], "x_unit": main["x_unit"]}
    for kind, key in (("%B", "percent_b"), ("Conductivity", "conductivity"), ("Pressure", "pressure"), ("pH", "ph")):
        c = next((c for c in curves if c["kind"] == kind and any(y is not None for y in c["y"])), None)
        if c is not None:
            xs, ys = _clean_xy(c)
            out[key] = {"unit": c["unit"], **_range(c)}
            if kind in ("%B", "Conductivity") and "secondary_trace" not in out and (max(ys) - min(ys)) > 0:
                out["secondary_trace"] = {"kind": kind, "unit": c["unit"], "points": _trace(xs, ys, 200)}
            # Value of this curve at each peak apex (same x axis only).
            if kind in ("%B", "Conductivity", "pH") and c["x_unit"] == (out.get("main_uv") or {}).get("x_unit"):
                for p in out.get("peaks") or []:
                    v = _interp(xs, ys, p["position"])
                    if v is not None:
                        p[f"{key}_at_apex"] = _round(v, 4)
    # For gradient elutions the tallest peak is often the flow-through; also
    # report the tallest peak eluted with buffer B present.
    eluted = [p for p in out.get("peaks") or [] if (p.get("percent_b_at_apex") or 0) >= 1]
    if eluted and (out.get("percent_b") or {}).get("max", 0) > 0:
        top = max(eluted, key=lambda p: p["height"] or 0)
        out["main_elution_peak"] = {"position": top["position"], "height": top["height"], "percent_b": top.get("percent_b_at_apex"),
                                    "conductivity": top.get("conductivity_at_apex"), "x_unit": out["main_uv"]["x_unit"]}
    frac = next((c for c in curves if c["kind"] == "Fractions"), None)
    if frac is not None:
        f = _fractions(frac)
        if f:
            out["fractions"] = f
    if parsed.get("instrument_peaks"):
        out["instrument_peaks"] = parsed["instrument_peaks"]
    return out


def is_spreadsheet(data: bytes, filename: str) -> bool:
    """True for an .xlsx/.ods workbook (both are ZIP files, like UNICORN exports)."""
    if data[:2] != b"PK":
        return False
    if (filename or "").lower().endswith((".xlsx", ".ods")):
        return True
    try:
        import zipfile
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            names = set(z.namelist())
            if "xl/workbook.xml" in names:
                return True
            if "mimetype" in names and z.read("mimetype").startswith(b"application/vnd.oasis.opendocument.spreadsheet"):
                return True
    except Exception:
        return False
    return False


def parse_chromatogram_bytes(data: bytes, filename: str = "chromatogram.csv") -> dict[str, Any]:
    """Parse a chromatogram export. Raises ChromatogramError with a message
    that tells the user what to export instead."""
    if not data:
        raise ChromatogramError("The file is empty.")
    if len(data) > 60 * 1024 * 1024:
        raise ChromatogramError("The file is larger than 60 MB. Export the curves only, without the 3D/spectral data.")
    sha = hashlib.sha256(data).hexdigest()
    if data[:3] == b"CDF":
        parsed = _parse_aia(data, filename)
    elif data[:2] == b"PK":
        if not is_spreadsheet(data, filename):
            raise ChromatogramError("This is a ZIP file. ÄKTA result ZIPs are read by the UNICORN importer; other ZIPs must be unpacked first.")
        parsed = _parse_sheet(data, filename)
    elif data[:8] == b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1":
        raise ChromatogramError("This is an old Excel .xls file. Open it and save it as .xlsx or .csv, or export the curves from the instrument software as CSV, TXT, ASC or AIA (.cdf).")
    elif data[:8] == b"\x89HDF\r\n\x1a\n":
        raise ChromatogramError("This is a netCDF-4/HDF5 file. Export as AIA/ANDI 'netCDF classic' (.cdf) or as CSV.")
    else:
        if b"\x00" in data[:2000] and not (data.startswith((b"\xff\xfe", b"\xfe\xff")) or data[:400].count(b"\x00") > 100):
            raise ChromatogramError("This is a binary file, not a text export. Export the curves as CSV, TXT, ASC or AIA (.cdf).")
        parsed = _parse_text(data, filename)
    summary = summarise(parsed)
    meta = summary.get("metadata", {})
    run_name = meta.get("Run name") or meta.get("Run Name") or meta.get("Result name") or ""
    return {
        "kind": "chromatogram",
        "sha256": sha,
        "filename": filename,
        "chromatogram": summary,
        "run_segment": {
            "filename": filename,
            "sha256": sha,
            "import_status": "parsed-chromatogram",
            "result_name": run_name,
            "start_time": meta.get("Run date") or meta.get("Run Date") or "",
            "method_name": meta.get("Method Name") or meta.get("Method name") or "",
            "execution_status": "Unknown",
            "phase_names": [],
            "chromatogram": summary,
        },
    }
