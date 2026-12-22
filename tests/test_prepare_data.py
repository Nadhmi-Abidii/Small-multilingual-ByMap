import csv
import hashlib
import io
import unittest
from collections import Counter
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts import prepare_data as prep
from scripts.validate_dataset import LABELS, SCRIPTS

LATIN = "abcdefghijklmnop"
ARABIC = "ابتثجحخدذرزسشصضط"
CODES = {"french": "FR", "arabic": "AR", "arabizi": "AZ"}
OPTIONS = {"per_cell": 4, "variants": 2, "val_per_cell": 2}  # 2 scénarios par couple


def fake_text(seed, script):
    """Texte pseudo-aléatoire : deux textes différents ne se ressemblent pas."""
    digest = hashlib.sha256(seed.encode()).hexdigest()[:30]
    alphabet = ARABIC if script == "arabic" else LATIN
    return "".join(alphabet[int(c, 16)] for c in digest)


class PrepareDataTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.dir = Path(directory.name)
        self.pool = {}
        for script in SCRIPTS:
            rows = []
            for label in LABELS:
                for n in range(1, 3):
                    scenario = f"{CODES[script]}-{label[:2].upper()}-{n:02}"
                    for variant in "ab":
                        uid = scenario + variant
                        rows.append({"id": uid, "scenario": scenario, "text": fake_text(uid, script),
                                     "label": label, "script": script})
            self.pool[script] = rows
        self.test_rows = [["1", "Bonjour tout le monde, le marché ouvre à huit heures", "acceptable", "french"],
                          ["2", "Paie les frais de dossier avant de recevoir ton lot", "scam", "french"]]

    def write_files(self):
        paths = []
        for script, rows in self.pool.items():
            path = self.dir / f"{script}.csv"
            with path.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, prep.POOL_COLUMNS)
                writer.writeheader()
                writer.writerows(rows)
            paths.append(path)
        test = self.dir / "test.csv"
        with test.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["id", "text", "label", "script"])
            writer.writerows(self.test_rows)
        return paths, test

    def prepare(self, **extra):
        paths, test = self.write_files()
        options = {**OPTIONS, "expected_test_hash": None, **extra}
        return prep.prepare(paths, test, **options)

    def assert_error(self, fragment, **extra):
        _, _, _, errors = self.prepare(**extra)
        self.assertTrue(any(fragment in e for e in errors), errors)

    def test_valid_pool_is_stratified_and_grouped(self):
        train, validation, report, errors = self.prepare()
        self.assertEqual(errors, [])
        self.assertEqual((len(train), len(validation)), (24, 24))
        for rows in (train, validation):
            counts = Counter((r["script"], r["label"]) for r in rows)
            self.assertEqual(set(counts.values()), {2})
            self.assertEqual(len(counts), 12)
        self.assertFalse({r["scenario"] for r in train} & {r["scenario"] for r in validation})
        self.assertIn("Scénarios communs à l'entraînement et à la validation : 0.", report)

    def test_split_is_reproducible_and_depends_on_seed(self):
        first = self.prepare()[1]
        second = self.prepare()[1]
        other = self.prepare(seed=7)[1]
        self.assertEqual([r["id"] for r in first], [r["id"] for r in second])
        self.assertNotEqual([r["id"] for r in first], [r["id"] for r in other])

    def test_exact_and_normalized_copies_of_test_are_rejected(self):
        self.pool["french"][0]["text"] = self.test_rows[0][1]
        self.pool["french"][2]["text"] = "  PAIE les frais de DOSSIER  avant de recevoir ton lot "
        self.pool["french"][4]["text"] = "Paie les frais de dossier avant de recevoir ton lot !!!!"
        _, _, _, errors = self.prepare()
        self.assertEqual(sum("recopie le test" in e for e in errors), 2, errors)
        # La ponctuation reste dans la vue normalisée : quasi-copie, rejetée par Jaccard.
        self.assertTrue(any(e.startswith("FR-IN-01a trop proche du test n° 2") for e in errors), errors)

    def test_near_duplicate_of_test_is_rejected(self):
        self.pool["french"][0]["text"] = "Bonjour tout le monde, le marché ouvre à neuf heures"
        self.assert_error("trop proche du test n° 1")

    def test_shared_words_give_a_warning_not_an_error(self):
        # Cas réel de l'étape 2 : un texte court presque contenu dans un texte
        # de test plus long. Trigrammes 0,419 (< 0,50) mais mots entiers 0,600.
        self.test_rows.append(["3", "Tais-toi espèce de clown ridicule", "insult", "french"])
        self.pool["french"][0]["text"] = "espèce de clown"
        _, _, report, errors = self.prepare()
        self.assertEqual(errors, [])  # non bloquant : la préparation réussit
        self.assertIn("FR-AC-01a partage beaucoup de mots avec le test n° 3 (0.600)", report)
        self.assertNotIn("Tais-toi", report)  # le texte du test n'est jamais affiché

    def test_report_never_shows_test_text(self):
        self.pool["french"][0]["text"] = "Bonjour tout le monde, le marché ouvre à neuf heures"
        report = self.prepare()[2]
        self.assertNotIn(self.test_rows[0][1], report)
        self.assertNotIn(self.test_rows[1][1], report)

    def test_similar_scenarios_inside_pool_are_rejected(self):
        self.pool["arabizi"][0]["text"] = "Nbi3 karhba golf b soum behi fi sousse lyoum"
        self.pool["arabizi"][2]["text"] = "Nbi3 karhba golf b soum behi fi sousse ghodwa"
        self.assert_error("Scénarios trop proches")

    def test_variants_of_one_scenario_may_be_similar(self):
        self.pool["arabizi"][0]["text"] = "Nbi3 karhba golf b soum behi fi sousse lyoum"
        self.pool["arabizi"][1]["text"] = "Nbi3 karhba golf b soum behi fi sousse ghodwa"
        self.assertEqual(self.prepare()[3], [])

    def test_scenario_with_mixed_labels_is_rejected(self):
        self.pool["arabic"][1]["label"] = "spam"
        self.assert_error("variantes de classes ou d'écritures différentes")
        self.assert_error("arabic / acceptable : 3 au lieu de 4")

    def test_wrong_variant_count_and_duplicate_id(self):
        self.pool["french"][1]["scenario"] = "FR-AC-02"
        self.pool["french"][3]["id"] = self.pool["french"][0]["id"]
        self.assert_error("variante(s) au lieu de 2")
        self.assert_error("Identifiant répété")

    def test_invisible_text_is_rejected(self):
        self.pool["arabizi"][0]["text"] = "\u200b"
        self.assert_error("texte invisible")

    def test_unexpected_test_version_is_rejected(self):
        self.assert_error("version figée attendue", expected_test_hash="0" * 64)

    def run_cli(self):
        paths, test = self.write_files()
        outputs = [self.dir / name for name in ("train.csv", "validation.csv", "report.md")]
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = prep.run(paths, test, *outputs, expected_test_hash=None, **OPTIONS)
        return code, test, outputs

    def test_run_writes_identical_files_and_preserves_test(self):
        code, test, outputs = self.run_cli()
        source = test.read_bytes()
        first = [p.read_bytes() for p in outputs]
        code_again, _, _ = self.run_cli()
        self.assertEqual((code, code_again), (0, 0))
        self.assertEqual([p.read_bytes() for p in outputs], first)
        self.assertEqual(test.read_bytes(), source)
        header = first[0].decode("utf-8").splitlines()[0]
        self.assertEqual(header, ",".join(prep.OUT_COLUMNS))

    def test_run_writes_no_data_on_error(self):
        self.pool["french"][0]["text"] = self.test_rows[0][1]
        code, _, outputs = self.run_cli()
        self.assertEqual(code, 1)
        self.assertFalse(outputs[0].exists())
        self.assertFalse(outputs[1].exists())
        self.assertIn("ÉCHEC", outputs[2].read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
