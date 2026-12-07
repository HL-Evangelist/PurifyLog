"""External identifiers: validation, normalisation and links.

Every identifier PurifyLog stores for another database goes through
normalize(kind, value). It accepts the forms people paste (URLs, CURIEs,
lower case, spaces) and returns one canonical form, or raises ValueError with
a message that says what is wrong.

Checks are offline: format and, where the scheme has one, the check digit
(ORCID, ROR). They catch typos; they do not prove that the record exists.
"""
from __future__ import annotations

import re
from urllib.parse import parse_qs, quote, urlparse

# kind -> label, link template, CURIE prefix (Bioregistry / identifiers.org style), example
TYPES: dict[str, dict[str, str]] = {
    "orcid": {"label": "ORCID iD", "url": "https://orcid.org/{id}", "prefix": "orcid", "example": "0000-0002-1825-0097"},
    "scholar": {"label": "Google Scholar profile", "url": "https://scholar.google.com/citations?user={id}", "prefix": "google.scholar", "example": "AbCdEfGhIjKl"},
    "ror": {"label": "ROR (institution)", "url": "https://ror.org/{id}", "prefix": "ror", "example": "05gq02987"},
    "uniprot": {"label": "UniProt accession", "url": "https://www.uniprot.org/uniprotkb/{id}", "prefix": "uniprot", "example": "P00918"},
    "pdb": {"label": "PDB ID", "url": "https://www.rcsb.org/structure/{id}", "prefix": "pdb", "example": "3KS3"},
    "taxonomy": {"label": "NCBI Taxonomy ID", "url": "https://www.ncbi.nlm.nih.gov/Taxonomy/Browser/wwwtax.cgi?id={id}", "prefix": "NCBITaxon", "example": "9606"},
    "addgene": {"label": "Addgene plasmid", "url": "https://www.addgene.org/{id}/", "prefix": "addgene", "example": "26094"},
    "cellosaurus": {"label": "Cellosaurus (RRID)", "url": "https://www.cellosaurus.org/{id}", "prefix": "cellosaurus", "example": "CVCL_0045"},
    "sequence": {"label": "GenBank / ENA / RefSeq accession", "url": "https://www.ncbi.nlm.nih.gov/{db}/{id}", "prefix": "insdc", "example": "MN908947.3"},
    "doi": {"label": "DOI", "url": "https://doi.org/{id}", "prefix": "doi", "example": "10.1016/j.jbc.2026.113610"},
    "chebi": {"label": "ChEBI", "url": "https://www.ebi.ac.uk/chebi/searchId.do?chebiId={id}", "prefix": "CHEBI", "example": "CHEBI:15377"},
    "pubchem": {"label": "PubChem CID", "url": "https://pubchem.ncbi.nlm.nih.gov/compound/{id}", "prefix": "pubchem.compound", "example": "962"},
}

_CROCKFORD = "0123456789abcdefghjkmnpqrstvwxyz"
_UNIPROT = re.compile(r"^(?:[OPQ][0-9][A-Z0-9]{3}[0-9]|[A-NR-Z][0-9](?:[A-Z][A-Z0-9]{2}[0-9]){1,2})(?:-[0-9]+)?$")
_REFSEQ = re.compile(r"^(?:AC|AP|NC|NG|NM|NP|NR|NT|NW|NZ|XM|XP|XR|YP|WP)_[A-Z]{0,4}[0-9]+(?:\.[0-9]+)?$")
_GENBANK = re.compile(r"^(?:[A-Z][0-9]{5}|[A-Z]{2}[0-9]{6}|[A-Z]{2}[0-9]{8}|[A-Z]{3}[0-9]{5}|[A-Z]{3}[0-9]{7}|[A-Z]{4}[0-9]{8,10}|[A-Z]{6}[0-9]{9,11})(?:\.[0-9]+)?$")
_PROTEIN_REFSEQ = ("AP_", "NP_", "XP_", "YP_", "WP_")


def _strip(value) -> str:
    return str(value or "").strip()


def _strip_prefixes(text: str, prefixes) -> str:
    low = text.lower()
    for p in prefixes:
        if low.startswith(p):
            return text[len(p):].strip()
    return text


def orcid_check_digit(base15: str) -> str:
    """ISO 7064 MOD 11-2 check character for the first 15 digits of an ORCID iD."""
    total = 0
    for ch in base15:
        total = (total + int(ch)) * 2
    result = (12 - total % 11) % 11
    return "X" if result == 10 else str(result)


def _orcid(text: str) -> str:
    raw = _strip_prefixes(text, ("https://orcid.org/", "http://orcid.org/", "https://sandbox.orcid.org/", "orcid.org/", "orcid:"))
    compact = re.sub(r"[\s-]", "", raw).upper()
    if not re.fullmatch(r"[0-9]{15}[0-9X]", compact):
        raise ValueError("An ORCID iD has 16 characters, e.g. 0000-0002-1825-0097")
    if orcid_check_digit(compact[:15]) != compact[15]:
        raise ValueError(f"{text} is not a valid ORCID iD (check digit does not match; look for a typo)")
    return "-".join(compact[i:i + 4] for i in range(0, 16, 4))


def _scholar(text: str) -> str:
    candidate = text
    if "scholar.google" in text or "?" in text or "user=" in text:
        url = text if "://" in text else "https://" + text
        users = parse_qs(urlparse(url).query).get("user")
        if not users:
            raise ValueError("Paste the Google Scholar profile link (it contains user=…)")
        candidate = users[0]
    candidate = candidate.strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]{12}", candidate):
        raise ValueError("A Google Scholar profile ID has 12 characters (the user=… part of the profile link)")
    return candidate


def _ror(text: str) -> str:
    raw = _strip_prefixes(text, ("https://ror.org/", "http://ror.org/", "ror.org/", "ror:")).lower()
    if not re.fullmatch(r"0[0-9a-hjkmnp-tv-z]{6}[0-9]{2}", raw):
        raise ValueError("A ROR ID looks like 05gq02987 (9 characters, starting with 0)")
    n = 0
    for ch in raw[:7]:
        n = n * 32 + _CROCKFORD.index(ch)
    if 98 - (n * 100) % 97 != int(raw[7:]):
        raise ValueError(f"{text} is not a valid ROR ID (check digits do not match)")
    return raw


def _uniprot(text: str) -> str:
    raw = _strip_prefixes(text, ("https://www.uniprot.org/uniprotkb/", "https://www.uniprot.org/uniprot/", "https://rest.uniprot.org/uniprotkb/", "uniprot:", "uniprotkb:"))
    raw = raw.split("/")[0].split(".")[0].strip().upper()
    if "_" in raw:
        raise ValueError(f"{text} looks like a UniProt entry name; use the accession instead (e.g. P00918, not CAH2_HUMAN)")
    if not _UNIPROT.fullmatch(raw):
        raise ValueError(f"{text} is not a UniProt accession (e.g. P00918, A0A023GPI8)")
    return raw


def _pdb(text: str) -> str:
    raw = _strip_prefixes(text, ("https://www.rcsb.org/structure/", "https://www.ebi.ac.uk/pdbe/entry/pdb/", "pdb:"))
    raw = raw.split("/")[0].strip()
    if re.fullmatch(r"[1-9][A-Za-z0-9]{3}", raw):
        return raw.upper()
    if re.fullmatch(r"(?i)pdb_[0-9]{4}[0-9a-z]{4}", raw):
        return "pdb_" + raw[4:].lower()
    raise ValueError(f"{text} is not a PDB ID (4 characters such as 3KS3, or the extended form pdb_00003ks3)")


def _taxonomy(text: str) -> str:
    raw = _strip_prefixes(text, ("ncbitaxon:", "ncbi:txid", "taxon:", "taxonomy:", "txid"))
    raw = raw.replace("txid", "").strip()
    if not re.fullmatch(r"[1-9][0-9]{0,8}", raw):
        raise ValueError(f"{text} is not an NCBI Taxonomy ID (a number, e.g. 9606 for human, 562 for E. coli)")
    return raw


def _addgene(text: str) -> str:
    raw = _strip_prefixes(text, ("https://www.addgene.org/", "http://www.addgene.org/", "www.addgene.org/", "addgene.org/", "rrid:addgene_", "addgene_", "addgene:", "addgene #", "addgene#", "addgene "))
    raw = raw.strip().strip("/").lstrip("#")
    if not re.fullmatch(r"[1-9][0-9]{0,7}", raw):
        raise ValueError(f"{text} is not an Addgene plasmid ID (a number, e.g. 26094)")
    return raw


def _cellosaurus(text: str) -> str:
    raw = _strip_prefixes(text, ("https://www.cellosaurus.org/", "https://web.expasy.org/cellosaurus/", "rrid:", "cellosaurus:"))
    raw = raw.strip().strip("/").upper()
    if not re.fullmatch(r"CVCL_[A-Z0-9]{4}", raw):
        raise ValueError(f"{text} is not a Cellosaurus accession (e.g. CVCL_0045 for HEK293)")
    return raw


def _sequence(text: str) -> str:
    raw = _strip_prefixes(text, ("https://www.ncbi.nlm.nih.gov/nuccore/", "https://www.ncbi.nlm.nih.gov/protein/", "https://www.ebi.ac.uk/ena/browser/view/", "insdc:", "refseq:", "genbank:"))
    raw = raw.strip().strip("/").upper()
    if _REFSEQ.fullmatch(raw) or _GENBANK.fullmatch(raw):
        return raw
    raise ValueError(f"{text} is not a GenBank/ENA/RefSeq accession (e.g. MN908947.3, NM_000067.3)")


def _doi(text: str) -> str:
    raw = _strip_prefixes(text, ("https://doi.org/", "http://doi.org/", "https://dx.doi.org/", "http://dx.doi.org/", "doi.org/", "doi:"))
    raw = raw.strip()
    if not re.fullmatch(r"10\.[0-9]{4,9}/\S+", raw):
        raise ValueError(f"{text} is not a DOI (it starts with 10., e.g. 10.1016/j.jbc.2026.113610)")
    return raw


def _chebi(text: str) -> str:
    raw = _strip_prefixes(text, ("https://www.ebi.ac.uk/chebi/searchid.do?chebiid=", "http://purl.obolibrary.org/obo/chebi_"))
    m = re.fullmatch(r"(?i)(?:chebi[:_ ]?)?([1-9][0-9]{0,7})", raw.strip())
    if not m:
        raise ValueError(f"{text} is not a ChEBI ID (e.g. CHEBI:15377)")
    return f"CHEBI:{m.group(1)}"


def _pubchem(text: str) -> str:
    raw = _strip_prefixes(text, ("https://pubchem.ncbi.nlm.nih.gov/compound/", "pubchem.compound:", "pubchem:", "cid:", "cid "))
    raw = raw.strip().strip("/")
    if not re.fullmatch(r"[1-9][0-9]{0,9}", raw):
        raise ValueError(f"{text} is not a PubChem compound ID (a number, e.g. 962)")
    return raw


_NORMALIZERS = {"orcid": _orcid, "scholar": _scholar, "ror": _ror, "uniprot": _uniprot, "pdb": _pdb, "taxonomy": _taxonomy,
                "addgene": _addgene, "cellosaurus": _cellosaurus, "sequence": _sequence, "doi": _doi, "chebi": _chebi, "pubchem": _pubchem}


def normalize(kind: str, value) -> str:
    """Canonical form of one identifier. Raises ValueError with a readable message."""
    if kind not in _NORMALIZERS:
        raise ValueError(f"Unknown identifier type {kind}")
    text = _strip(value)
    if not text:
        raise ValueError(f"{TYPES[kind]['label']} is empty")
    return _NORMALIZERS[kind](text)


def split_list(value) -> list[str]:
    return [x for x in re.split(r"[,;\s]+", _strip(value)) if x]


def normalize_list(kind: str, value) -> str:
    """Several identifiers separated by commas, semicolons or spaces -> 'A, B'."""
    out = []
    for item in split_list(value):
        n = normalize(kind, item)
        if n not in out:
            out.append(n)
    if not out:
        raise ValueError(f"{TYPES[kind]['label']} is empty")
    return ", ".join(out)


def check(kind: str, value) -> tuple[bool, str]:
    """(True, canonical) or (False, message). Never raises."""
    try:
        return True, normalize(kind, value)
    except ValueError as e:
        return False, str(e)


def url(kind: str, value) -> str | None:
    ok, ident = check(kind, value)
    if not ok:
        return None
    if kind == "sequence":
        db = "protein" if ident.startswith(_PROTEIN_REFSEQ) or re.fullmatch(r"[A-Z]{3}[0-9]{5,7}(?:\.[0-9]+)?", ident) else "nuccore"
        return TYPES[kind]["url"].format(db=db, id=ident)
    return TYPES[kind]["url"].format(id=quote(ident, safe="/:._-()"))


def curie(kind: str, value) -> str | None:
    ok, ident = check(kind, value)
    if not ok:
        return None
    if kind == "sequence" and _REFSEQ.fullmatch(ident):
        return f"refseq:{ident}"
    if kind == "chebi":
        return ident
    return f"{TYPES[kind]['prefix']}:{ident}"


def describe() -> dict[str, dict[str, str]]:
    """Link templates for the user interface (single source of truth)."""
    return {k: dict(v) for k, v in TYPES.items()}
