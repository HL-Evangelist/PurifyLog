"""Protein sequence properties and in-house similarity search (standard library only).

Properties follow ExPASy ProtParam conventions so values can be compared with it:
average residue masses plus one water; pI with the Bjellqvist pK set
(terminal pKs depend on the terminal residue); extinction coefficient at 280 nm
in water from Pace et al. (1995): 5500 per Trp, 1490 per Tyr, 125 per cystine;
GRAVY with the Kyte-Doolittle scale.

Similarity search: candidates are shortlisted by shared 3-mers on one diagonal, then aligned
with Smith-Waterman (affine gaps, BLOSUM62, gap open 11 / extend 1 as in
BLASTP). Identity = identical positions / alignment columns (gaps included).
Matches are kept when their E-value (Karlin-Altschul statistics, as in BLAST,
for the size of this database) is 0.001 or lower.
"""
from __future__ import annotations

import math
import re
from functools import lru_cache

RESIDUE_MASS = {  # average masses of residues (Da), as used by ProtParam
    "G": 57.0519, "A": 71.0788, "S": 87.0782, "P": 97.1167, "V": 99.1326, "T": 101.1051, "C": 103.1388,
    "L": 113.1594, "I": 113.1594, "N": 114.1038, "D": 115.0886, "Q": 128.1307, "K": 128.1741, "E": 129.1155,
    "M": 131.1926, "H": 137.1411, "F": 147.1766, "R": 156.1875, "Y": 163.1760, "W": 186.2132,
    "U": 150.0388, "O": 237.3018,
}
WATER = 18.01524
KYTE_DOOLITTLE = {"A": 1.8, "R": -4.5, "N": -3.5, "D": -3.5, "C": 2.5, "Q": -3.5, "E": -3.5, "G": -0.4, "H": -3.2, "I": 4.5,
                  "L": 3.8, "K": -3.9, "M": 1.9, "F": 2.8, "P": -1.6, "S": -0.8, "T": -0.7, "W": -0.9, "Y": -1.3, "V": 4.2}
# Bjellqvist pK values (as in ProtParam and Biopython's IsoelectricPoint)
PK_POSITIVE = {"K": 10.0, "R": 12.0, "H": 5.98}
PK_NEGATIVE = {"D": 4.05, "E": 4.45, "C": 9.0, "Y": 10.0}
PK_NTERM_DEFAULT, PK_CTERM_DEFAULT = 7.5, 3.55
PK_NTERM = {"A": 7.59, "M": 7.0, "S": 6.93, "P": 8.36, "T": 6.82, "V": 7.44, "E": 7.7}
PK_CTERM = {"D": 4.55, "E": 4.75}
STANDARD = set("ACDEFGHIKLMNPQRSTVWY")


def clean_protein(text: str) -> str:
    """One protein sequence from plain text or FASTA; whitespace, digits and a final * removed."""
    lines = [ln for ln in str(text or "").splitlines() if not ln.lstrip().startswith(">")]
    seq = re.sub(r"[\s\d]", "", "".join(lines)).upper().rstrip("*")
    if not seq:
        raise ValueError("Paste a protein sequence (one-letter code or FASTA)")
    bad = sorted(set(seq) - set("ACDEFGHIKLMNPQRSTVWYBXZJUO"))
    if bad:
        raise ValueError("Sequence contains characters that are not amino-acid codes: " + "".join(bad))
    return seq


def looks_like_dna(seq: str) -> bool:
    s = seq.upper()
    return len(s) >= 30 and sum(ch in "ACGTUN" for ch in s) / len(s) > 0.95


# Standard genetic code (NCBI table 1), codons ordered TCAG.
_BASES = "TCAG"
_AA = "FFLLSSSSYY**CC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSSRRVVVVAAAADDEEGGGG"
CODON = {a + b + c: _AA[16 * i + 4 * j + k] for i, a in enumerate(_BASES) for j, b in enumerate(_BASES) for k, c in enumerate(_BASES)}


def translate(dna: str) -> str:
    """Translate frame 1 up to the first stop codon."""
    dna = "".join(str(dna).upper().replace("U", "T").split())
    protein = "".join(CODON.get(dna[i:i + 3], "X") for i in range(0, len(dna) - 2, 3))
    return protein.split("*")[0]


def _charge(seq: str, counts: dict[str, int], ph: float) -> float:
    nterm = PK_NTERM.get(seq[0], PK_NTERM_DEFAULT)
    cterm = PK_CTERM.get(seq[-1], PK_CTERM_DEFAULT)
    pos = 1.0 / (10 ** (ph - nterm) + 1.0)
    pos += sum(counts.get(a, 0) / (10 ** (ph - pk) + 1.0) for a, pk in PK_POSITIVE.items())
    neg = 1.0 / (10 ** (cterm - ph) + 1.0)
    neg += sum(counts.get(a, 0) / (10 ** (pk - ph) + 1.0) for a, pk in PK_NEGATIVE.items())
    return pos - neg


def isoelectric_point(seq: str) -> float:
    counts = {a: seq.count(a) for a in set(seq)}
    low, high = 0.0, 14.0
    for _ in range(60):  # bisection; charge decreases monotonically with pH
        mid = (low + high) / 2
        if _charge(seq, counts, mid) > 0:
            low = mid
        else:
            high = mid
    return (low + high) / 2


def properties(sequence: str) -> dict:
    """Calculated properties of a protein sequence. Non-standard letters are reported, not guessed."""
    result = _properties(clean_protein(sequence))
    return {**result, "notes": list(result["notes"])}


@lru_cache(maxsize=4096)
def _properties(seq: str) -> dict:
    counts = {a: seq.count(a) for a in set(seq)}
    nonstandard = sum(n for a, n in counts.items() if a not in STANDARD and a not in ("U", "O"))
    known = [a for a in seq if a in RESIDUE_MASS]
    mw = sum(RESIDUE_MASS[a] for a in known) + WATER if known else None
    w, y, c = counts.get("W", 0), counts.get("Y", 0), counts.get("C", 0)
    eps_reduced = 5500 * w + 1490 * y
    eps_cystines = eps_reduced + 125 * (c // 2)
    standard = [a for a in seq if a in STANDARD]
    result = {
        "length": len(seq),
        "molecular_weight_da": round(mw, 2) if mw else None,
        "molecular_weight_kda": round(mw / 1000, 3) if mw else None,
        "theoretical_pi": round(isoelectric_point(seq), 2),
        "charge_ph7_4": round(_charge(seq, counts, 7.4), 2),
        "extinction_coefficient_reduced": eps_reduced,
        "extinction_coefficient_cystines": eps_cystines,
        "abs_0_1_percent_reduced": round(eps_reduced / mw, 3) if mw and eps_reduced else None,
        "abs_0_1_percent_cystines": round(eps_cystines / mw, 3) if mw and eps_cystines else None,
        "gravy": round(sum(KYTE_DOOLITTLE[a] for a in standard) / len(standard), 3) if standard else None,
        "aromaticity": round(sum(counts.get(a, 0) for a in "FWY") / len(seq), 4),
        "cysteines": c, "tryptophans": w, "tyrosines": y,
        "nonstandard_residues": nonstandard,
        "notes": [],
    }
    if nonstandard:
        result["notes"].append(f"{nonstandard} ambiguous residue(s) (B, Z, J or X) were left out of the mass and pI.")
    if not w and not y:
        result["notes"].append("No Trp or Tyr: A280 will not give a reliable concentration; use another method.")
    elif not w:
        result["notes"].append("No Trp: the extinction coefficient may be off by 10% or more.")
    return result


# ---------------------------------------------------------------- alignment
_B62_ORDER = "ARNDCQEGHILKMFPSTWYVBZX*"
_B62_ROWS = """
 4 -1 -2 -2  0 -1 -1  0 -2 -1 -1 -1 -1 -2 -1  1  0 -3 -2  0 -2 -1  0 -4
-1  5  0 -2 -3  1  0 -2  0 -3 -2  2 -1 -3 -2 -1 -1 -3 -2 -3 -1  0 -1 -4
-2  0  6  1 -3  0  0  0  1 -3 -3  0 -2 -3 -2  1  0 -4 -2 -3  3  0 -1 -4
-2 -2  1  6 -3  0  2 -1 -1 -3 -4 -1 -3 -3 -1  0 -1 -4 -3 -3  4  1 -1 -4
 0 -3 -3 -3  9 -3 -4 -3 -3 -1 -1 -3 -1 -2 -3 -1 -1 -2 -2 -1 -3 -3 -2 -4
-1  1  0  0 -3  5  2 -2  0 -3 -2  1  0 -3 -1  0 -1 -2 -1 -2  0  3 -1 -4
-1  0  0  2 -4  2  5 -2  0 -3 -3  1 -2 -3 -1  0 -1 -3 -2 -2  1  4 -1 -4
 0 -2  0 -1 -3 -2 -2  6 -2 -4 -4 -2 -3 -3 -2  0 -2 -2 -3 -3 -1 -2 -1 -4
-2  0  1 -1 -3  0  0 -2  8 -3 -3 -1 -2 -1 -2 -1 -2 -2  2 -3  0  0 -1 -4
-1 -3 -3 -3 -1 -3 -3 -4 -3  4  2 -3  1  0 -3 -2 -1 -3 -1  3 -3 -3 -1 -4
-1 -2 -3 -4 -1 -2 -3 -4 -3  2  4 -2  2  0 -3 -2 -1 -2 -1  1 -4 -3 -1 -4
-1  2  0 -1 -3  1  1 -2 -1 -3 -2  5 -1 -3 -1  0 -1 -3 -2 -2  0  1 -1 -4
-1 -1 -2 -3 -1  0 -2 -3 -2  1  2 -1  5  0 -2 -1 -1 -1 -1  1 -3 -1 -1 -4
-2 -3 -3 -3 -2 -3 -3 -3 -1  0  0 -3  0  6 -4 -2 -2  1  3 -1 -3 -3 -1 -4
-1 -2 -2 -1 -3 -1 -1 -2 -2 -3 -3 -1 -2 -4  7 -1 -1 -4 -3 -2 -2 -1 -2 -4
 1 -1  1  0 -1  0  0  0 -1 -2 -2  0 -1 -2 -1  4  1 -3 -2 -2  0  0  0 -4
 0 -1  0 -1 -1 -1 -1 -2 -2 -1 -1 -1 -1 -2 -1  1  5 -2 -2  0 -1 -1  0 -4
-3 -3 -4 -4 -2 -2 -3 -2 -2 -3 -2 -3 -1  1 -4 -3 -2 11  2 -3 -4 -3 -2 -4
-2 -2 -2 -3 -2 -1 -2 -3  2 -1 -1 -2 -1  3 -3 -2 -2  2  7 -1 -3 -2 -1 -4
 0 -3 -3 -3 -1 -2 -2 -3 -3  3  1 -2  1 -1 -2 -2  0 -3 -1  4 -3 -2 -1 -4
-2 -1  3  4 -3  0  1 -1  0 -3 -4  0 -3 -3 -2  0 -1 -4 -3 -3  4  1 -1 -4
-1  0  0  1 -3  3  4 -2  0 -3 -3  1 -1 -3 -1  0 -1 -3 -2 -2  1  4 -1 -4
 0 -1 -1 -1 -2 -1 -1 -1 -1 -1 -1 -1 -1 -1 -2  0  0 -2 -1 -1 -1 -1 -1 -4
-4 -4 -4 -4 -4 -4 -4 -4 -4 -4 -4 -4 -4 -4 -4 -4 -4 -4 -4 -4 -4 -4 -4  1
"""
BLOSUM62 = {a: {b: int(v) for b, v in zip(_B62_ORDER, row.split())}
            for a, row in zip(_B62_ORDER, [r for r in _B62_ROWS.strip().splitlines()])}
GAP_OPEN, GAP_EXTEND = 11, 1
# Karlin-Altschul parameters for gapped BLOSUM62 with gap costs 11/1 (as used by BLASTP).
KA_LAMBDA, KA_K = 0.267, 0.041
DEFAULT_MAX_EVALUE = 1e-3


def bit_score(raw: int) -> float:
    return (KA_LAMBDA * raw - math.log(KA_K)) / math.log(2)


def evalue(raw: int, query_length: int, database_length: int) -> float:
    """Expected number of chance hits this good in a database of this size (no edge correction)."""
    return query_length * database_length * 2 ** (-bit_score(raw))


def _code(a: str) -> str:
    return a if a in BLOSUM62 else "X"


def align(query: str, subject: str, gap_open: int = GAP_OPEN, gap_extend: int = GAP_EXTEND, with_alignment: bool = False) -> dict:
    """Smith-Waterman local alignment with affine gaps (Gotoh). Returns score and alignment statistics."""
    q, s = [_code(a) for a in query], [_code(a) for a in subject]
    n, m = len(q), len(s)
    if not n or not m:
        return {"score": 0, "identities": 0, "length": 0, "q_start": 0, "q_end": 0, "s_start": 0, "s_end": 0}
    first = gap_open + gap_extend
    neg = -10 ** 9
    profile = {a: [BLOSUM62[a][b] for b in s] for a in set(q)}
    width = m + 1
    tb = bytearray((n + 1) * width)
    h_prev = [0] * width
    f = [neg] * width
    best = bi = bj = 0
    for i in range(1, n + 1):
        row = profile[q[i - 1]]
        h_cur = [0] * width
        e = neg
        base = i * width
        for j in range(1, width):
            hl = h_cur[j - 1] - first
            el = e - gap_extend
            if el > hl:
                e, flag = el, 4
            else:
                e, flag = hl, 0
            hu = h_prev[j] - first
            fu = f[j] - gap_extend
            if fu > hu:
                fj = fu
                flag |= 8
            else:
                fj = hu
            f[j] = fj
            h = h_prev[j - 1] + row[j - 1]
            src = 1
            if e > h:
                h, src = e, 2
            if fj > h:
                h, src = fj, 3
            if h <= 0:
                h, src = 0, 0
            h_cur[j] = h
            tb[base + j] = src | flag
            if h > best:
                best, bi, bj = h, i, j
        h_prev = h_cur
    # traceback (aligned strings are built backwards, BLAST-style match line: | identical, + similar)
    i, j, state = bi, bj, 0
    identities = length = 0
    qa, ma, sa = [], [], []
    while i > 0 and j > 0:
        cell = tb[i * width + j]
        if state == 0:
            src = cell & 3
            if src == 0:
                break
            if src == 1:
                a, b = q[i - 1], s[j - 1]
                same = a == b and a != "X"
                identities += same
                length += 1
                if with_alignment:
                    qa.append(query[i - 1]); sa.append(subject[j - 1])
                    ma.append("|" if same else "+" if BLOSUM62[a][b] > 0 else " ")
                i, j = i - 1, j - 1
                continue
            state = 1 if src == 2 else 2
        if state == 1:      # gap in the query (consumes subject)
            length += 1
            if with_alignment:
                qa.append("-"); ma.append(" "); sa.append(subject[j - 1])
            state = 1 if cell & 4 else 0
            j -= 1
        else:               # gap in the subject (consumes query)
            length += 1
            if with_alignment:
                qa.append(query[i - 1]); ma.append(" "); sa.append("-")
            state = 2 if cell & 8 else 0
            i -= 1
    out = {"score": best, "identities": identities, "length": length,
           "q_start": i + 1, "q_end": bi, "s_start": j + 1, "s_end": bj}
    if with_alignment:
        out["alignment"] = {"query": "".join(reversed(qa)), "match": "".join(reversed(ma)), "target": "".join(reversed(sa))}
    return out


DIAGONAL_MIN = 9
DIAGONAL_BAND = 8


def _diagonal_score(query_positions: dict[str, list[int]], target: str) -> int:
    """Most shared 3-mers on one diagonal band (FASTA-style pre-filter; tolerates small indels)."""
    bins: dict[int, int] = {}
    for j in range(len(target) - 2):
        for i in query_positions.get(target[j:j + 3], ()):
            b = (j - i) // DIAGONAL_BAND
            bins[b] = bins.get(b, 0) + 1
    return max((n + bins.get(b + 1, 0) for b, n in bins.items()), default=0)


def search(query: str, targets: list[dict], limit: int = 10, shortlist: int = 30, max_cells: int = 40_000_000,
           max_evalue: float = DEFAULT_MAX_EVALUE) -> dict:
    """Rank targets ({'id', 'sequence', ...}) by local alignment to the query.

    Returns {'query_length', 'translated', 'hits': [...]}; each hit has score, bit score, E-value,
    identity (%), coverage of query and target (%), and the aligned ranges. Hits with an E-value
    above max_evalue (computed for the size of this database) are left out as chance matches.
    """
    text = str(query or "")
    plain = re.sub(r"[\s\d]", "", "".join(ln for ln in text.splitlines() if not ln.lstrip().startswith(">")))
    translated = False
    if looks_like_dna(plain):
        plain = translate(plain)
        translated = True
    q = clean_protein(plain)
    positions: dict[str, list[int]] = {}
    for i in range(len(q) - 2):
        positions.setdefault(q[i:i + 3], []).append(i)
    scored = []
    for t in targets:
        seq = t.get("sequence") or ""
        if seq:
            scored.append((_diagonal_score(positions, seq), t))
    database_length = sum(len(t.get("sequence") or "") for _, t in scored) or 1
    # Align constructs whose shared 3-mers line up on one diagonal (as related sequences do),
    # plus the three best-scoring ones. Unrelated proteins score <= ~7; 45%-identical variants >= ~14.
    ranked = sorted(scored, key=lambda x: -x[0])
    shortlisted = [t for score, t in ranked if score >= DIAGONAL_MIN][:shortlist]
    for score, t in ranked[:3]:
        if t not in shortlisted and (score > 0 or len(q) < 12):
            shortlisted.append(t)
    hits, cells = [], 0
    for t in shortlisted:
        seq = t["sequence"]
        cells += len(q) * len(seq)
        if cells > max_cells:
            break
        a = align(q, seq, with_alignment=True)
        if a["score"] <= 0 or a["length"] == 0:
            continue
        e = evalue(a["score"], len(q), database_length)
        if e > max_evalue:
            continue
        hits.append({**{k: v for k, v in t.items() if k != "sequence"},
                     "score": a["score"], "bits": round(bit_score(a["score"]), 1), "evalue": float(f"{e:.2g}"),
                     "identity_percent": round(100 * a["identities"] / a["length"], 1),
                     "aligned_length": a["length"],
                     "query_coverage_percent": round(100 * (a["q_end"] - a["q_start"] + 1) / len(q), 1),
                     "target_coverage_percent": round(100 * (a["s_end"] - a["s_start"] + 1) / len(seq), 1),
                     "query_range": [a["q_start"], a["q_end"]], "target_range": [a["s_start"], a["s_end"]], "alignment": a["alignment"],
                     "target_length": len(seq)})
    hits.sort(key=lambda h: (-h["score"], -h["identity_percent"]))
    return {"query_length": len(q), "translated": translated, "hits": hits[:limit], "searched": len(scored), "aligned": len(shortlisted)}


def blosum_is_symmetric() -> bool:
    return all(BLOSUM62[a][b] == BLOSUM62[b][a] for a in _B62_ORDER for b in _B62_ORDER)

