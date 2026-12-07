"""EXPERT buffer notation (main article p.10 and Supplementary Sheet S2, "Buffer format" tab).

Glycerol is written "GLY, 5% (w/v)" as in S2; the article's "GLY 5% (w/v)" is also accepted.

Concentrations carry explicit units. This codec validates syntax, not chemistry.
"""
import math
import re

CATEGORIES = ["BUFF", "SALT", "GLY", "DET", "RED", "OTHER"]
UNITS = ["mM", "% (w/v)", "% (v/v)"]
NUM = r"(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?"


def parse_buffer(text):
    if not isinstance(text, str):
        raise ValueError("Buffer must be text")
    parts = [x.strip() for x in text.split(";") if x.strip()]
    match = re.fullmatch(rf"pH\s+({NUM})", parts[0] if parts else "", re.I)
    if not match:
        raise ValueError("Buffer must start with pH, for example: pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 150 mM")
    ph = float(match[1])
    if not math.isfinite(ph) or not 0 <= ph <= 14:
        raise ValueError("Buffer pH must be between 0 and 14")
    components = []
    for part in parts[1:]:
        m = re.match(r"([A-Za-z]+)\s*(,?)\s*(.*)$", part)
        cat = m[1].upper() if m else ""
        if cat not in CATEGORIES:
            raise ValueError(f"Unknown buffer component: {part}")
        rest = m[3]
        if cat == "GLY" and (m[2] or "," not in rest):
            # S2 writes "GLY, 5% (w/v)"; the article writes "GLY 5% (w/v)".
            name, amount = "Glycerol", rest
        elif not m[2] and not rest:
            raise ValueError(f"Expected component identity, concentration and unit: {part}")
        else:
            name, sep, amount = rest.rpartition(",")
            if not sep or not name.strip():
                raise ValueError(f"Expected component identity, concentration and unit: {part}")
        match = re.fullmatch(rf"\s*({NUM})\s*(mM|%\s*\(\s*[wv]/v\s*\))\s*", amount)
        if not match:
            raise ValueError(f"Use mM, % (w/v) or % (v/v): {part}")
        concentration = float(match[1])
        if not math.isfinite(concentration) or concentration < 0:
            raise ValueError("Buffer concentrations must be finite and nonnegative")
        unit = "mM" if match[2] == "mM" else "% (w/v)" if "w" in match[2] else "% (v/v)"
        components.append({"category": cat, "identity": name.strip(), "concentration": concentration, "unit": unit})
    return {"ph": ph, "components": components}


def format_buffer(buffer):
    ph = float(buffer["ph"])
    parts = [f'pH {ph:.1f}' if ph.is_integer() else f'pH {ph:g}']
    for c in buffer["components"]:
        amount = f'{float(c["concentration"]):g}'
        unit = c["unit"]
        suffix = f'{amount} mM' if unit == "mM" else f'{amount}{unit}'
        prefix = "GLY, " if c["category"] == "GLY" and c["identity"].lower() == "glycerol" else f'{c["category"]} {c["identity"]}, '
        parts.append(prefix + suffix)
    return "; ".join(parts)


def canonical_buffer(text):
    return format_buffer(parse_buffer(text))
