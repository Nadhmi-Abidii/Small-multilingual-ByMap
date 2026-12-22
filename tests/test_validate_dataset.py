import csv
import io
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from scripts import validate_dataset as validator
from scripts.validate_dataset import COLUMNS, LABELS, SCRIPTS, normalize, validate


class DatasetTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "sample.csv"
        self.rows = []
        for script in SCRIPTS:
            for label in LABELS:
                for _ in range(20):
                    uid = str(len(self.rows) + 1)
                    prefix = "نص" if script == "arabic" else "msg"
                    self.rows.append([uid, f"{prefix}{int(uid):03}", label, script])

    def run_check(self, header=COLUMNS):
        with self.path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(header)
            writer.writerows(self.rows)
        return validate(self.path)

    def assert_error(self, fragment):
        _, errors = self.run_check()
        self.assertTrue(any(fragment in e for e in errors), errors)

    def test_valid_multilingual_csv(self):
        self.rows[0][1] = 'Café, "merci" 😊'
        self.rows[80][1] = "صباح الخير"
        self.rows[160][1] = "3aslema"
        report, errors = self.run_check()
        self.assertEqual(errors, [])
        self.assertIn("| Total | 60 | 60 | 60 | 60 | 240 |", report)

    def test_header(self):
        _, errors = self.run_check(["id", "text", "script"])
        self.assertIn("Colonnes", errors[0])

    def test_shape_and_total(self):
        self.rows[0].pop()
        _, errors = self.run_check()
        self.assertIn("nombre de champs", errors[0])
        self.assertIn("Effectif incorrect", "\n".join(errors))

    def test_empty_and_reused_id(self):
        self.rows[0][:2] = ["2", "   "]
        self.assert_error("valeur manquante")
        self.assert_error("Identifiant répété")

    def test_invalid_values(self):
        self.rows[0][2:] = ["promo", "latin"]
        self.assert_error("label invalide")
        self.assert_error("script invalide")

    def test_balanced_margins_can_hide_bad_cells(self):
        self.rows[0][2], self.rows[100][2] = self.rows[100][2], self.rows[0][2]
        self.assert_error("french / acceptable : 19")
        self.assert_error("arabic / acceptable : 21")

    def test_exact(self):
        self.rows[0][1] = self.rows[1][1]
        self.assert_error("Doublon exact")

    def test_normalized(self):
        self.rows[0][1] = "CAFÉ,  ouvert !"
        self.rows[1][1] = "cafe\u0301 ouvert"
        self.assert_error("Doublon normalisé")
        self.assertNotEqual(normalize("3andi"), normalize("7andi"))

    def test_similarity_is_a_warning(self):
        self.rows[0][1] = "Cherche atelier de couture près du marché samedi"
        self.rows[1][1] = "Cherche atelier de couture près du marché lundi"
        report, errors = self.run_check()
        self.assertEqual(errors, [])
        self.assertIn("- ID 1 et 2", report)

    def test_invalid_utf8(self):
        self.path.write_bytes(b"id,text,label,script\n1,\xff,spam,french\n")
        _, errors = validate(self.path)
        self.assertIn("UTF-8 invalide", errors[0])

    def test_corrupted_text(self):
        self.rows[0][1] = "cafÃ©"
        self.assert_error("encodage suspect")

    def test_invisible_text(self):
        for index, value in enumerate(["\u200b", " \u200e\u2060 ", "\u0301", "\u2800", "\ufe0f"]):
            self.rows[index][1] = value
        _, errors = self.run_check()
        self.assertEqual(sum("texte invisible" in e for e in errors), 5)

    def test_punctuation_only_is_a_warning(self):
        self.rows[0][1] = "!!!"
        self.rows[80][1] = "؟ …\u200b"
        report, errors = self.run_check()
        self.assertEqual(errors, [])
        self.assertEqual(report.count("ponctuation seule"), 2)

    def test_script_mismatches_are_warnings(self):
        self.rows[0][1] = "مرحبا 123"
        self.rows[80][1] = "Bonjour ٣٢"
        self.rows[160][1] = "نحب نسأل"
        report, errors = self.run_check()
        self.assertEqual(errors, [])
        self.assertIn("ID 1 : lettres arabes uniquement pour french", report)
        self.assertIn("ID 81 : lettres latines uniquement pour arabic", report)
        self.assertIn("ID 161 : lettres arabes uniquement pour arabizi", report)

    def test_mixed_text_emoji_and_numbers(self):
        self.rows[0][1] = "Bonsoir يا جماعة"
        self.rows[80][1] = "👩‍💻"
        self.rows[160][1] = "123"
        report, errors = self.run_check()
        self.assertFalse(errors)
        self.assertIn("Avertissements sur les textes : 0", report)

    def test_read_permission_denied(self):
        with patch.object(Path, "open", side_effect=PermissionError("lecture")):
            report, errors = validate(self.path)
        self.assertIn("Lecture CSV refusée", errors[0])
        self.assertIn("Statistiques indisponibles", report)

    def test_read_oserror(self):
        with patch.object(Path, "open", side_effect=OSError("disque")):
            _, errors = validate(self.path)
        self.assertIn("Lecture CSV impossible", errors[0])

    def test_malformed_csv_does_not_report_partial_statistics(self):
        self.path.write_text('id,text,label,script\n1,ok,spam,french\n2,"oops', encoding="utf8")
        report, errors = validate(self.path)
        self.assertIn("Lecture CSV impossible", errors[0])
        self.assertNotIn("| Total |", report)

    def run_cli(self, report_path):
        out, err = io.StringIO(), io.StringIO()
        with patch.object(validator, "DATA", self.path), patch.object(validator, "REPORT", report_path):
            with redirect_stdout(out), redirect_stderr(err):
                code = validator.main()
        return code, out.getvalue(), err.getvalue()

    def test_write_permission_preserves_old_report(self):
        self.run_check()
        target = self.path.with_suffix(".md")
        target.write_text("ancien", encoding="utf8")
        with patch.object(Path, "replace", side_effect=PermissionError("ouvert")):
            code, out, err = self.run_cli(target)
        self.assertEqual(code, 1)
        self.assertIn("Écriture du rapport refusée", err)
        self.assertNotIn("Rapport : results/", out)
        self.assertEqual(target.read_text(encoding="utf8"), "ancien")
        self.assertFalse(list(target.parent.glob("*.tmp")))

    def test_write_oserror(self):
        self.run_check()
        with patch.object(Path, "mkdir", side_effect=OSError("disque")):
            code, _, err = self.run_cli(self.path.with_suffix(".md"))
        self.assertEqual(code, 1)
        self.assertIn("Écriture du rapport impossible", err)

    def test_cli_preserves_csv_and_reproduces_report(self):
        self.rows[0][1] = '  CAFÉ, "ouvert" ? 👋  '
        self.run_check()
        source = self.path.read_bytes()
        target = self.path.with_suffix(".md")
        self.assertEqual(self.run_cli(target)[0], 0)
        first = target.read_bytes()
        self.assertEqual(self.run_cli(target)[0], 0)
        self.assertEqual(target.read_bytes(), first)
        self.assertEqual(self.path.read_bytes(), source)

    def test_cli_invisible_text_fails(self):
        self.rows[0][1] = "\u200b"
        self.run_check()
        code, out, _ = self.run_cli(self.path.with_suffix(".md"))
        self.assertEqual(code, 1)
        self.assertIn("texte invisible", out)


if __name__ == "__main__":
    unittest.main()
