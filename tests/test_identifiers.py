import unittest

import identifiers as ids


class IdentifierTests(unittest.TestCase):
    def test_orcid_check_digit_and_forms(self):
        # Published examples, including one whose check character is X.
        for raw, expected in [("0000-0002-1825-0097", "0000-0002-1825-0097"),
                              ("https://orcid.org/0000-0001-5109-3700", "0000-0001-5109-3700"),
                              ("0000-0002-1694-233x", "0000-0002-1694-233X"),
                              ("0000000218250097", "0000-0002-1825-0097"),
                              (" orcid.org/0000-0002-1825-0097 ", "0000-0002-1825-0097")]:
            self.assertEqual(ids.normalize("orcid", raw), expected)
        for bad in ["0000-0002-1825-0098", "0000-0002-1825-009", "1234", "0000-0002-1825-00X7"]:
            with self.assertRaises(ValueError):
                ids.normalize("orcid", bad)
        self.assertEqual(ids.url("orcid", "0000-0002-1825-0097"), "https://orcid.org/0000-0002-1825-0097")

    def test_google_scholar_profile_link_or_id(self):
        self.assertEqual(ids.normalize("scholar", "https://scholar.google.co.uk/citations?user=AbCdEfGhIjKl&hl=en"), "AbCdEfGhIjKl")
        self.assertEqual(ids.normalize("scholar", "AbCdEfGhIjKl"), "AbCdEfGhIjKl")
        for bad in ["https://scholar.google.com/citations?hl=en", "short"]:
            with self.assertRaises(ValueError):
                ids.normalize("scholar", bad)

    def test_ror_checksum(self):
        for known in ["05gq02987", "013meh722", "052gg0110", "02jx3x895", "041kmwe10", "02catss52"]:
            self.assertEqual(ids.normalize("ror", "https://ror.org/" + known), known)
        with self.assertRaises(ValueError):
            ids.normalize("ror", "05gq02988")

    def test_biological_identifiers(self):
        self.assertEqual(ids.normalize("uniprot", "p00918"), "P00918")
        self.assertEqual(ids.normalize("uniprot", "A0A023GPI8"), "A0A023GPI8")
        self.assertEqual(ids.normalize("uniprot", "P00918-2"), "P00918-2")
        with self.assertRaisesRegex(ValueError, "entry name"):
            ids.normalize("uniprot", "CAH2_HUMAN")
        self.assertEqual(ids.normalize_list("pdb", "3ks3; 1abc,3KS3"), "3KS3, 1ABC")
        self.assertEqual(ids.normalize("pdb", "pdb_00003KS3"), "pdb_00003ks3")
        with self.assertRaises(ValueError):
            ids.normalize("pdb", "0ABC")
        self.assertEqual(ids.normalize("taxonomy", "NCBI:txid9606"), "9606")
        self.assertEqual(ids.normalize("taxonomy", "NCBITaxon:562"), "562")
        self.assertEqual(ids.normalize("addgene", "Addgene #26094"), "26094")
        self.assertEqual(ids.normalize("cellosaurus", "RRID:CVCL_0045"), "CVCL_0045")
        self.assertEqual(ids.normalize("sequence", "mn908947.3"), "MN908947.3")
        self.assertEqual(ids.normalize("doi", "https://doi.org/10.1016/j.jbc.2026.113610"), "10.1016/j.jbc.2026.113610")

    def test_chemical_identifiers(self):
        for raw in ["CHEBI:15377", "chebi:15377", "15377", "CHEBI_15377", "http://purl.obolibrary.org/obo/CHEBI_15377"]:
            self.assertEqual(ids.normalize("chebi", raw), "CHEBI:15377")
        self.assertEqual(ids.normalize("pubchem", "https://pubchem.ncbi.nlm.nih.gov/compound/962"), "962")
        self.assertEqual(ids.curie("chebi", "15377"), "CHEBI:15377")
        self.assertEqual(ids.url("pubchem", "962"), "https://pubchem.ncbi.nlm.nih.gov/compound/962")
        for kind, bad in [("chebi", "CHEBI:abc"), ("pubchem", "water")]:
            with self.assertRaises(ValueError):
                ids.normalize(kind, bad)

    def test_links_and_curies(self):
        self.assertEqual(ids.url("uniprot", "P00918"), "https://www.uniprot.org/uniprotkb/P00918")
        self.assertEqual(ids.url("sequence", "NP_000058.1"), "https://www.ncbi.nlm.nih.gov/protein/NP_000058.1")
        self.assertEqual(ids.url("sequence", "MN908947.3"), "https://www.ncbi.nlm.nih.gov/nuccore/MN908947.3")
        self.assertEqual(ids.url("doi", "10.1016/j.jbc.2026.113610"), "https://doi.org/10.1016/j.jbc.2026.113610")
        self.assertEqual(ids.curie("taxonomy", "9606"), "NCBITaxon:9606")
        self.assertEqual(ids.curie("sequence", "NM_000067.3"), "refseq:NM_000067.3")
        self.assertIsNone(ids.url("uniprot", "not an id"))
        self.assertEqual(set(ids.describe()), set(ids.TYPES))


if __name__ == "__main__":
    unittest.main()
