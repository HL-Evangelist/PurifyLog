"""Every field and every fixed option in the interface must be explained (help_texts.py).

The interface code is scanned for field names and literal option lists; EXPERT fields come from
reporting.py. A new field or option without an explanation makes this test fail.
"""
import json
import re
import unittest
from pathlib import Path

import help_texts
import reporting

try:  # science module (EXPERT): not in every edition
    import expert
except ImportError:  # pragma: no cover - exercised in the Lab Manager package
    expert = None

STATIC = Path(__file__).resolve().parents[1] / "static"
# Hidden inputs, the page's own meta tag and template fragments: not shown to the user.
NOT_FIELDS = {"viewport", "physical_sample_id", "purification_id", "phase_source", "column_manufacturer",
              "column_legacy_brand", "column_product_code", "pellet_loc", "expression_id", "scanned", "plan_step_uid"}


def interface_source():
    return "\n".join((STATIC / name).read_text(encoding="utf-8") for name in ("index.html", "ui.js", "reporting.js", "lab.js", "report.js", "plan.js")
                     if (STATIC / name).exists())


def scanned_names(src):
    names = set()
    for m in re.finditer(r"\b(?:input|select|textarea|rawSelect|rawInput|checkbox)\(\s*[`'\"]([^`'\"]+)[`'\"]", src):
        names.add(help_texts.normalize(m.group(1)))
    for m in re.finditer(r'name="([a-z_${}0-9+\- ]+)"', src):
        names.add(help_texts.normalize(m.group(1)))
    return {n for n in names if n and n not in NOT_FIELDS and not n.startswith("$")}


def scanned_option_lists(src):
    """(field, [option values]) for selects whose options are written out in the code."""
    out = []
    for m in re.finditer(r"(?:rawSelect|select)\(\s*[`'\"]([a-z_]+)(?:_\$\{[^}]*\})?[`'\"]\s*,\s*[`'\"][^`'\"]*[`'\"]\s*,\s*\[([^\]]*)\]", src):
        body = m.group(2)
        values = re.findall(r"value:'([^']*)'", body) or re.findall(r"'([^']*)'", body)
        out.append((help_texts.normalize(m.group(1)), values))
    for m in re.finditer(r'name="([a-z_]+)"[^>]*>\$\{\[([^\]]*)\]', src):
        out.append((help_texts.normalize(m.group(1)), re.findall(r"value:'([^']*)'", m.group(2)) or re.findall(r"'([^']*)'", m.group(2))))
    for fn, field in (("fplcPhaseTypes", "phase_type"), ("fplcTechniques", "fplc_technique")):
        m = re.search(r"function " + fn + r"\(\)\s*\{\s*return\s*\[([^\]]*)\]", src)
        if m:
            out.append((field, re.findall(r"'([^']*)'", m.group(1))))
    m = re.search(r"function operationTypeOptions\(\)\{.*?const preferred\s*=\s*\[([^\]]*)\]", src, re.S)
    if m:
        out.append(("operation_type", re.findall(r"'([^']*)'", m.group(1))))
    return out


def entries_for(key):
    return [v for k, v in help_texts.FIELDS.items() if k == key or k.endswith("/" + key)]


class HelpCoverageTests(unittest.TestCase):
    def test_every_interface_field_is_explained(self):
        names = scanned_names(interface_source())
        self.assertGreater(len(names), 150)                       # the scan really found the forms
        missing = sorted(n for n in names if not entries_for(n))
        self.assertEqual(missing, [], "fields without help in help_texts.py")

    def test_every_written_out_option_is_explained(self):
        lists = scanned_option_lists(interface_source())
        self.assertGreater(len(lists), 20)
        missing = []
        for field, values in lists:
            choices = {}
            for e in entries_for(field):
                choices.update(e.get("choices") or {})
            missing += [f"{field}: {v}" for v in values if v and v not in choices]
        self.assertEqual(sorted(set(missing)), [], "options without an explanation")

    @unittest.skipIf(expert is None, "this edition has no EXPERT module")
    def test_every_expert_field_and_option_is_explained(self):
        what = {f["id"] for s in expert.S2["systems"].values() for f in s["fields"]}
        missing, options = [], []
        for f in [f for fs in reporting.FIELDS.values() for f in fs] + reporting.COMMON:
            codes = [c.strip() for c in re.split(r"[,/]", str(f.get("expert") or "")) if c.strip()]
            if not (f.get("help") or any(c in what for c in codes) or entries_for(f["key"])):
                missing.append(f["key"])
            if f["kind"] == "select":
                choices = {}
                for e in entries_for(f["key"]):
                    choices.update(e.get("choices") or {})
                options += [f"{f['key']}: {o}" for o in f["options"] if o not in choices]
        self.assertEqual(missing, [])
        self.assertEqual(options, [])

    def test_texts_are_plain_and_complete(self):
        for key, e in help_texts.FIELDS.items():
            self.assertTrue(e["help"].strip(), key)
            self.assertLessEqual(len(e["help"]), 320, f"{key}: keep help to a short paragraph")
            for value, text in (e.get("choices") or {}).items():
                self.assertTrue(str(text).strip(), f"{key}: {value}")
        for form in help_texts.FORMS:
            for key in form["fields"]:
                self.assertIn(key, help_texts.FIELDS, f"field reference lists unknown key {key}")
        for d in help_texts.DECISIONS:
            for key in d["fields"]:
                self.assertTrue(help_texts.FIELDS[key].get("choices"), key)
        json.dumps(help_texts.payload())                           # served as JSON

    def test_lookup_prefers_the_most_specific_context(self):
        self.assertIn("Volume filtered", help_texts.lookup("starting_volume_ml", ["operation:Filtration", "operation"])["help"])
        self.assertIn("going into", help_texts.lookup("starting_volume_ml", ["operation:Centrifugation", "operation"])["help"])
        self.assertEqual(help_texts.normalize("plate_location_box"), "location_box")
        self.assertEqual(help_texts.normalize("stock_type_3"), "stock_type")
        self.assertEqual(help_texts.normalize("pellet_mass_tube_2_g"), "pellet_mass_tube_g")
        self.assertEqual(help_texts.normalize("starter_notes_0"), "starter_notes")
        self.assertEqual(help_texts.normalize("dest_box"), "location_box")             # scan into box

    def test_every_inventory_workbook_column_is_explained(self):
        import lab_inventory
        missing = [f"{name}.{c['key']}" for name, spec in lab_inventory.SHEETS.items() for c in spec["columns"] if not c.get("help")]
        self.assertEqual(missing, [], "add them to help_texts.INVENTORY")
        unused = sorted(k for k in help_texts.INVENTORY
                        if k.split(".", 1)[0] not in lab_inventory.SHEETS
                        or k.split(".", 1)[1] not in {c["key"] for c in lab_inventory.SHEETS[k.split(".", 1)[0]]["columns"]})
        self.assertEqual(unused, [], "help for workbook columns that no longer exist")

    @unittest.skipUnless((STATIC.parent / "docs" / "MANUAL_INVESTIGADOR.md").exists(), "edition without the researcher manual")
    def test_researcher_manual_covers_every_page_and_points_to_real_files(self):
        manual = (STATIC.parent / "docs" / "MANUAL_INVESTIGADOR.md").read_text(encoding="utf-8")
        nav = re.findall(r"navButton\('(\w+)','([^']+)'", (STATIC / "ui.js").read_text(encoding="utf-8"))
        self.assertGreater(len(nav), 10)
        missing = sorted({label for page, label in nav if page not in ("dashboard",) and label not in manual})
        self.assertEqual(missing, [], "pages the researcher manual does not mention")
        for ref in re.findall(r"`(docs/[^`]+\.md)`", manual):
            self.assertTrue((STATIC.parent / ref).exists(), ref)

    def test_glossary_texts_are_short_sentences(self):
        for term, text in {**help_texts.GLOSSARY, **help_texts.LAB_GLOSSARY}.items():
            self.assertTrue(text.strip().endswith((".", ")")), term)
            self.assertLessEqual(len(text), 320, term)


if __name__ == "__main__":
    unittest.main()
