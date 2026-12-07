"""Read a researcher's public ORCID record (name, current affiliation, Google Scholar link).

Uses the ORCID Public API anonymously (no account or key), which ORCID allows
for non-commercial reads of public data. It is only called when someone clicks
"Look up on ORCID"; PurifyLog works offline without it. Set PURIFYLOG_ORCID_API
to point at another server (used by the tests).

This confirms that an ORCID record with that iD exists and what its public
name is. It does not prove that the person at the keyboard owns it: that needs
"Sign in with ORCID" (OAuth), which ORCID only allows on HTTPS sites with a
registered client, i.e. a hosted PurifyLog (see docs/IDENTIFIERS_AND_ML.md).
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

import identifiers

DEFAULT_API = "https://pub.orcid.org/v3.0"
TIMEOUT_S = 8


def _api() -> str:
    return os.environ.get("PURIFYLOG_ORCID_API", DEFAULT_API).rstrip("/")


def _get(path: str) -> dict:
    req = urllib.request.Request(f"{_api()}/{path}", headers={"Accept": "application/json", "User-Agent": "PurifyLog (local lab database)"})
    with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
        if r.status != 200:
            raise urllib.error.HTTPError(r.url, r.status, "unexpected status", r.headers, None)
        return json.loads(r.read(2_000_000).decode("utf-8"))


def _value(node, *path):
    for key in path:
        if not isinstance(node, dict):
            return None
        node = node.get(key)
    return node.strip() if isinstance(node, str) and node.strip() else None


def parse_person(person: dict) -> dict:
    name = person.get("name") or {}
    given = _value(name, "given-names", "value")
    family = _value(name, "family-name", "value")
    credit = _value(name, "credit-name", "value")
    scholar = None
    for item in ((person.get("researcher-urls") or {}).get("researcher-url") or []):
        link = _value(item, "url", "value") or ""
        if "scholar.google" in link:
            ok, value = identifiers.check("scholar", link)
            if ok:
                scholar = value
                break
    return {"given_names": given, "family_name": family, "credit_name": credit,
            "name": credit or " ".join(x for x in (given, family) if x) or None, "google_scholar_id": scholar}


def parse_employments(employments: dict) -> dict:
    """The current employment (no end date), else the most recent one."""
    summaries = []
    for group in employments.get("affiliation-group") or []:
        for s in group.get("summaries") or []:
            e = s.get("employment-summary") or {}
            if e:
                summaries.append(e)
    if not summaries:
        return {"affiliation": None, "ror_id": None}

    def start(e):
        d = e.get("start-date") or {}
        return tuple(int(_value(d, k, "value") or 0) for k in ("year", "month", "day"))

    current = [e for e in summaries if not e.get("end-date")]
    pick = max(current or summaries, key=start)
    org = pick.get("organization") or {}
    dis = org.get("disambiguated-organization") or {}
    ror = None
    if str(dis.get("disambiguation-source") or "").upper() == "ROR":
        ok, value = identifiers.check("ror", dis.get("disambiguated-organization-identifier"))
        ror = value if ok else None
    department = _value(pick, "department-name")
    affiliation = ", ".join(x for x in (department, _value(org, "name")) if x) or None
    return {"affiliation": affiliation, "ror_id": ror}


def lookup(orcid_id: str) -> dict:
    """Public name and affiliation for an ORCID iD. Raises ValueError with a readable message."""
    oid = identifiers.normalize("orcid", orcid_id)
    try:
        person = _get(f"{oid}/person")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise ValueError(f"ORCID has no public record for {oid}. Check the iD.")
        raise ValueError(f"ORCID returned an error ({e.code}). Try again later; the iD itself passed the format check.")
    except (urllib.error.URLError, TimeoutError, OSError):
        raise ValueError("Could not reach orcid.org (offline or blocked). The iD passed the format check and can be saved; look it up later.")
    except (ValueError, json.JSONDecodeError):
        raise ValueError("ORCID sent a response PurifyLog could not read.")
    out = {"orcid": oid, "orcid_url": identifiers.url("orcid", oid), **parse_person(person)}
    try:
        out.update(parse_employments(_get(f"{oid}/employments")))
    except Exception:
        out.update({"affiliation": None, "ror_id": None})  # the name is enough; affiliation is optional
    return out
