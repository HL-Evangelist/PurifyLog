import unittest

import sequtils

UBIQUITIN = "MQIFVKTLTGKTITLEVEPSDTIENVKAKIQDKEGIPPDQQRLIFAGKQLEDGRTLSDYNIQKESTLHLVLRLRGG"
LYSOZYME = ("KVFGRCELAAAMKRHGLDNYRGYSLGNWVCAAKFESNFNTQATNRNTDGSTDYGILQINSRWWCNDGRTPGSRNLCNIPCSALLSSDITASVNCAKKIVSDGNG"
            "MNAWVAWRNRCKGTDVQAWIRGCRL")


class PropertyTests(unittest.TestCase):
    def test_matches_protparam_reference_values(self):
        # ExPASy ProtParam values for human ubiquitin and mature hen egg-white lysozyme.
        u = sequtils.properties(UBIQUITIN)
        self.assertAlmostEqual(u["molecular_weight_da"], 8564.84, places=1)
        self.assertAlmostEqual(u["theoretical_pi"], 6.56, places=2)
        self.assertEqual(u["extinction_coefficient_reduced"], 1490)
        self.assertAlmostEqual(u["gravy"], -0.489, places=3)
        k = sequtils.properties(LYSOZYME)
        self.assertAlmostEqual(k["molecular_weight_da"], 14313.14, places=1)
        self.assertAlmostEqual(k["theoretical_pi"], 9.32, places=2)
        self.assertEqual(k["extinction_coefficient_reduced"], 6 * 5500 + 3 * 1490)
        self.assertEqual(k["extinction_coefficient_cystines"], 6 * 5500 + 3 * 1490 + 4 * 125)

    def test_fasta_ambiguous_and_notes(self):
        p = sequtils.properties(">x\nMKX*\n")
        self.assertEqual(p["length"], 3)
        self.assertEqual(p["nonstandard_residues"], 1)
        self.assertTrue(any("ambiguous" in n for n in p["notes"]))
        self.assertTrue(any("No Trp or Tyr" in n for n in p["notes"]))
        with self.assertRaises(ValueError):
            sequtils.properties("MK1!")
        # cached results are not shared mutable objects
        p["notes"].append("changed")
        self.assertNotIn("changed", sequtils.properties(">x\nMKX*\n")["notes"])


class AlignmentTests(unittest.TestCase):
    def test_blosum62_is_symmetric_with_known_values(self):
        self.assertTrue(sequtils.blosum_is_symmetric())
        b = sequtils.BLOSUM62
        self.assertEqual((b["W"]["W"], b["C"]["C"], b["F"]["Y"], b["I"]["V"], b["D"]["E"], b["W"]["G"]), (11, 9, 3, 3, 2, -2))

    def test_identity_coverage_and_gaps(self):
        same = sequtils.align(UBIQUITIN, UBIQUITIN)
        self.assertEqual((same["identities"], same["length"], same["q_start"], same["q_end"]), (76, 76, 1, 76))
        tagged = "MGSSHHHHHH" + UBIQUITIN + "LEHHHHHH"
        part = sequtils.align(UBIQUITIN[10:60], tagged)
        self.assertEqual((part["identities"], part["s_start"], part["s_end"]), (50, 21, 70))
        deleted = UBIQUITIN[:30] + "W" + UBIQUITIN[31:50] + UBIQUITIN[55:]   # one substitution, five-residue deletion
        d = sequtils.align(UBIQUITIN, deleted, with_alignment=True)
        self.assertEqual((d["identities"], d["length"]), (70, 76))
        aln = d["alignment"]
        self.assertEqual((aln["query"].replace("-", ""), aln["target"].replace("-", "")), (UBIQUITIN, deleted))
        self.assertEqual(aln["target"].count("-"), 5)
        self.assertEqual(aln["match"].count("|"), 70)
        self.assertEqual(aln["match"][30], " ")      # Q -> W scores negative in BLOSUM62

    def test_search_ranks_and_translates_dna(self):
        targets = [{"id": 1, "sequence": "MGSSHHHHHH" + UBIQUITIN}, {"id": 2, "sequence": LYSOZYME}, {"id": 3, "sequence": UBIQUITIN[:40]}]
        r = sequtils.search(UBIQUITIN, targets)
        self.assertEqual([h["id"] for h in r["hits"]], [1, 3])
        self.assertEqual(r["hits"][0]["identity_percent"], 100.0)
        self.assertEqual(r["hits"][1]["query_coverage_percent"], round(100 * 40 / 76, 1))
        codon = {"M": "ATG", "Q": "CAG", "I": "ATT", "F": "TTT", "V": "GTG", "K": "AAA", "T": "ACC", "L": "CTG", "G": "GGC", "E": "GAA",
                 "P": "CCG", "S": "AGC", "D": "GAT", "N": "AAC", "A": "GCG", "R": "CGT", "H": "CAT", "Y": "TAT"}
        dna = "".join(codon[a] for a in UBIQUITIN) + "TAA"
        r = sequtils.search(dna, targets)
        self.assertTrue(r["translated"])
        self.assertEqual(r["query_length"], 76)
        self.assertEqual(r["hits"][0]["id"], 1)


    def test_search_finds_distant_variants_but_not_unrelated_proteins(self):
        import random
        import demo
        rng = random.Random(11)
        base = demo.invented_protein(320, 501)
        unrelated = [{"id": i, "sequence": demo.invented_protein(rng.randint(150, 500), 600 + i)} for i in range(60)]
        variant = list(base[15:300])
        for i in range(len(variant)):
            if rng.random() > 0.45:
                variant[i] = rng.choice("ACDEFGHIKLMNPQRSTVWY")
        r = sequtils.search("".join(variant), unrelated + [{"id": "base", "sequence": base}])
        self.assertEqual([h["id"] for h in r["hits"]], ["base"])
        self.assertLessEqual(r["aligned"], 5)          # unrelated proteins are not aligned at all
        self.assertEqual(sequtils.search(base, unrelated)["hits"], [])

if __name__ == "__main__":
    unittest.main()
