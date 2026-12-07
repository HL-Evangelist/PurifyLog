from __future__ import annotations

import hashlib
import io
import json
import re
import zipfile
import xml.etree.ElementTree as ET
from typing import Any

PARSER_VERSION = "0.1.0"


def _text(node: ET.Element | None, tag: str, default: str = "") -> str:
    if node is None:
        return default
    e = node.find(f".//{tag}")
    return (e.text or "").strip() if e is not None else default


def _direct(node: ET.Element | None, tag: str, default: str = "") -> str:
    if node is None:
        return default
    for c in list(node):
        if c.tag.split("}")[-1] == tag:
            return (c.text or "").strip()
    return default


def _root(xml_bytes: bytes | str | None) -> ET.Element | None:
    if not xml_bytes:
        return None
    if isinstance(xml_bytes, str):
        xml_bytes = xml_bytes.encode("utf-8", "ignore")
    # Some UNICORN nested Xml payloads include a short binary serialization
    # prefix before the actual XML document. Trim to the first XML marker.
    first = xml_bytes.find(b"<")
    if first > 0:
        xml_bytes = xml_bytes[first:]
    last = xml_bytes.rfind(b">")
    if last >= 0 and last < len(xml_bytes)-1:
        xml_bytes = xml_bytes[:last+1]
    try:
        return ET.fromstring(xml_bytes)
    except Exception:
        return None


def _tag(el: ET.Element) -> str:
    return el.tag.split("}")[-1]


def _find_all(root: ET.Element | None, tag: str) -> list[ET.Element]:
    if root is None:
        return []
    return [el for el in root.iter() if _tag(el) == tag]


def _first_text(root: ET.Element | None, tag: str, default: str = "") -> str:
    els = _find_all(root, tag)
    return ((els[0].text or "").strip() if els else default)


def _nested_zip_xml(raw: bytes | None) -> bytes | None:
    if not raw:
        return None
    if raw[:2] != b"PK":
        return raw
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            for candidate in ("Xml", "XML", "xml"):
                if candidate in z.namelist():
                    return z.read(candidate)
            for name in z.namelist():
                if name.lower().endswith(".xml"):
                    return z.read(name)
    except Exception:
        return None
    return None


def _num(value: str | None) -> float | None:
    if value is None:
        return None
    s = str(value).strip().replace(",", ".")
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        m = re.search(r"[-+]?\d+(?:\.\d+)?", s)
        return float(m.group()) if m else None


def _technique_friendly(value: str) -> str:
    return {
        "AnionExchange": "Ion exchange",
        "CationExchange": "Ion exchange",
        "IonExchange": "Ion exchange",
        "Affinity": "Affinity",
        "GelFiltration": "Size-exclusion (SEC)",
        "SizeExclusion": "Size-exclusion (SEC)",
        "HydrophobicInteraction": "Hydrophobic interaction (HIC)",
        "Desalting": "Desalting",
    }.get(value, value or "")


def _parse_column(root: ET.Element | None) -> dict[str, Any]:
    if root is None:
        return {}
    ctype = next((x for x in root.iter() if _tag(x) == "ColumnType"), root)
    hardware = next((x for x in ctype.iter() if _tag(x) == "Hardware"), None)
    media = next((x for x in ctype.iter() if _tag(x) == "Media"), None)
    out = {
        "column_name": _direct(ctype, "Name") or _first_text(root, "Name"),
        "article_number": _direct(ctype, "ArticleNumber"),
        "column_volume_ml": _num(_direct(ctype, "ColumnVolume") or _direct(ctype, "ActualColumnVolume") or _direct(ctype, "TotalLiquidVolume")),
        "total_liquid_volume_ml": _num(_direct(ctype, "TotalLiquidVolume")),
        "default_flow_ml_min": _num(_direct(ctype, "DefaultFlowrate")),
        "max_flow_ml_min": _num(_direct(ctype, "MaxFlowrate")),
        "delta_pressure_mpa": _num(_direct(ctype, "DeltaColumnPressure")),
        "precolumn_pressure_mpa": _num(_direct(hardware, "PreColumnPressure")),
        "bed_height_cm": _num(_direct(ctype, "BedHeight")),
        "media_name": _direct(media, "Name") if media is not None else "",
        "particle_diameter_um": _num(_direct(media, "ParticleDiameter")) if media is not None else None,
    }
    return {k: v for k, v in out.items() if v not in (None, "")}


def _parse_method(root: ET.Element | None) -> dict[str, Any]:
    if root is None:
        return {}
    phase_names = []
    for p in _find_all(root, "MethodPhase"):
        name = _first_text(p, "PhaseName") or _first_text(p, "Description")
        if name:
            phase_names.append(name)
    if not phase_names:
        phase_names = [(el.text or "").strip() for el in _find_all(root, "PhaseName") if (el.text or "").strip()]
    # Keep order while de-duplicating only exact adjacent duplicates.
    compact = []
    for n in phase_names:
        if not compact or compact[-1] != n:
            compact.append(n)

    variables: dict[str, str] = {}
    # Result exports often expose execution variable values separately; method
    # exports vary by format. We still capture obvious name/value pairs.
    for v in _find_all(root, "Variable"):
        name = _first_text(v, "Name") or _direct(v, "Name")
        value = _first_text(v, "Value") or _direct(v, "Value") or _first_text(v, "DefaultValue")
        if name and value:
            variables[name] = value

    phases = [{"type": n, "name": n, "source": "imported"} for n in compact]
    return {
        "method_name": _first_text(root, "Description"),
        "system_name": _first_text(root, "SystemName"),
        "technique": _technique_friendly(_first_text(root, "TechniqueName")),
        "created": _first_text(root, "Created"),
        "last_modified": _first_text(root, "LastModified"),
        "normal_volume_unit": _first_text(root, "NormalVolumeUnit"),
        "normal_flow_unit": _first_text(root, "NormalFlowUnit"),
        "normal_pressure_unit": _first_text(root, "NormalPressureUnit"),
        "phase_names": compact,
        "phases": phases,
        "variables": variables,
    }


def _result_search_criteria(root: ET.Element | None) -> dict[str, str]:
    out: dict[str, str] = {}
    if root is None:
        return out
    for n in _find_all(root, "ResultSearchCriteria"):
        k = _direct(n, "Keyword1")
        v = _direct(n, "Keyword2")
        if k:
            out[k] = v
    return out


def _parse_chrom_events(root: ET.Element | None) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    events: list[dict[str, Any]] = []
    if root is None:
        return events, {}
    for idx, e in enumerate(_find_all(root, "Event"), start=1):
        desc = _first_text(e, "EventText") or _direct(e, "EventText") or _first_text(e, "Text")
        event_type = e.attrib.get("EventType") or _first_text(e, "EventType")
        event_time = _first_text(e, "Time") or _first_text(e, "EventTime") or _first_text(e, "Created")
        volume = _num(_first_text(e, "Volume"))
        if desc or event_type or event_time:
            events.append({
                "sequence_no": idx,
                "event_time": event_time,
                "event_type": event_type,
                "description": desc,
                "volume_ml": volume,
            })
    texts = [str(e.get("description") or "") for e in events]
    pause_count = sum(1 for t in texts if re.search(r"\bPause\b", t, re.I))
    continue_count = sum(1 for t in texts if re.search(r"\bContinue\b", t, re.I))
    manual_count = sum(1 for e in events if str(e.get("event_type") or "").lower() == "manual")
    return events, {
        "start_time": _first_text(root, "Created"),
        "pause_count": pause_count,
        "continue_count": continue_count,
        "manual_event_count": manual_count,
    }


def parse_unicorn_bytes(data: bytes, filename: str = "upload.zip") -> dict[str, Any]:
    sha = hashlib.sha256(data).hexdigest()
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        names = set(z.namelist())
        if "Result.xml" in names:
            kind = "result"
            result_root = _root(z.read("Result.xml"))
            method_root = _root(_nested_zip_xml(z.read("MethodData")) if "MethodData" in names else None)
            column_root = _root(_nested_zip_xml(z.read("ColumnTypeData")) if "ColumnTypeData" in names else None)
            system_root = _root(_nested_zip_xml(z.read("SystemData")) if "SystemData" in names else None)
            config_root = _root(_nested_zip_xml(z.read("InstrumentConfigurationData")) if "InstrumentConfigurationData" in names else None)
            chrom_root = _root(z.read("Chrom.1.Xml")) if "Chrom.1.Xml" in names else None

            method = _parse_method(method_root)
            column = _parse_column(column_root)
            criteria = _result_search_criteria(result_root)
            events, chrom_meta = _parse_chrom_events(chrom_root)

            # Prefer execution/result metadata; use method/column snapshots as enrichment.
            seg = {
                "filename": filename,
                "sha256": sha,
                "import_status": "parsed-server",
                "result_name": _first_text(result_root, "Name"),
                "result_state": _first_text(result_root, "ResultState"),
                "system_name": _first_text(result_root, "SystemName") or method.get("system_name", ""),
                "method_name": method.get("method_name", ""),
                "technique": method.get("technique", ""),
                "phase_names": method.get("phase_names", []),
                "variables": criteria or method.get("variables", {}),
                "instrument_configuration": _first_text(config_root, "Description") or _first_text(config_root, "InstrumentConfigDescription"),
                "firmware_version": _first_text(config_root, "FirmwareVersion"),
                "events": events,
                **chrom_meta,
                **column,
            }
            if not seg.get("column_name"):
                seg["column_name"] = criteria.get("Column type", "")
            if not seg.get("column_volume_ml"):
                seg["column_volume_ml"] = _num(criteria.get("Column volume"))
            state = str(seg.get("result_state") or "")
            texts = " ".join(e.get("description", "") for e in events)
            if re.search(r"manual.*end|end.*manual|stopped", texts, re.I):
                seg["execution_status"] = "Manually stopped"
            elif seg.get("pause_count"):
                seg["execution_status"] = "Paused / resumed"
            elif state.lower() == "normal":
                seg["execution_status"] = "Completed"
            else:
                seg["execution_status"] = "Unknown"
            return {"kind": kind, "sha256": sha, "filename": filename, "method": method, "column": column, "run_segment": seg}

        if "Method.xml" in names:
            kind = "method"
            method_root = _root(z.read("Method.xml"))
            column_root = _root(z.read("ColumnType.xml")) if "ColumnType.xml" in names else None
            manifest_root = _root(z.read("Manifest.xml")) if "Manifest.xml" in names else None
            method = _parse_method(method_root)
            column = _parse_column(column_root)
            config = {
                "instrument_configuration": manifest_root.attrib.get("InstrumentConfigDescription", "") if manifest_root is not None else "",
                "instrument_configuration_version": manifest_root.attrib.get("InstrumentConfigVersion", "") if manifest_root is not None else "",
                "unicorn_version": method_root.attrib.get("UNICORNVersion", "") if method_root is not None else "",
            }
            return {"kind": kind, "sha256": sha, "filename": filename, "method": method, "column": column, "configuration": config}

        raise ValueError("ZIP does not look like a supported UNICORN Method or Result export")


def method_for_frontend(parsed: dict[str, Any]) -> dict[str, Any]:
    method = dict(parsed.get("method") or {})
    column = dict(parsed.get("column") or {})
    return {
        "imported_method": {
            "method_name": method.get("method_name", ""),
            "entry_mode": "imported-unicorn-method",
            "detail_level": "detailed",
            "phases": method.get("phases") or [],
        },
        "system_name": method.get("system_name", ""),
        "technique": method.get("technique", ""),
        **column,
    }
