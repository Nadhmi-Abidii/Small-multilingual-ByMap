import unittest

from app.preprocessing import normalize_text as norm


class PreprocessingTests(unittest.TestCase):
    def test_arabizi_digits_are_kept(self):
        # 5 = kh, 3 = ain, 7 = ha, 9 = qaf : les supprimer détruirait les mots.
        self.assertEqual(norm("5alles 3la 7ajtek 9bal"), "5alles 3la 7ajtek 9bal")

    def test_prices_years_and_short_numbers_are_kept(self):
        self.assertEqual(norm("1000 DT en 2026"), "1000 dt en 2026")
        self.assertEqual(norm("120 dt, 3 000 dt, 100d, D17"), "120 dt, 3 000 dt, 100d, d17")
        self.assertEqual(norm("15 000 000 dt"), "15 000 000 dt")
        self.assertEqual(norm("السوم 12 345 678 دينار"), "السوم 12 345 678 دينار")

    def test_tunisian_phone_formats(self):
        numbers = [
            "98 123 456", "98123456", "98.123.456", "٩٨١٢٣٤٥٦",  # format 2-3-3
            "98 12 34 56", "98-12-34-56",                        # format 2-2-2-2
            "+216 98 123 456", "00216-98-123-456",               # indicatif + ou 00
            "216 98 123 456", "+216 98 12 34 56",                # indicatif sans +
        ]
        for number in numbers:
            with self.subTest(number=number):
                self.assertEqual(norm(f"appelle {number} vite"), "appelle <phone> vite")

    def test_numbers_that_are_not_phones(self):
        # Montants suivis d'une devise, dates, notes, scores : rien n'est masqué.
        for text in ("12 34 56 78 dt", "السوم 12 34 56 78 دينار", "le 22.12.2026",
                     "note 3.5/5", "score 2-1", "loyer 1.500/mois"):
            with self.subTest(text=text):
                self.assertNotIn("<phone>", norm(text))

    def test_urls_and_emails(self):
        self.assertEqual(norm("Va sur https://exemple.tn/x?a=1 ou bit.ly/abc"),
                         "va sur <url> ou <url>")
        self.assertEqual(norm("www.promo.tn"), "<url>")
        self.assertEqual(norm("Paie ici colis-tn.example/payer"), "paie ici <url>")
        self.assertEqual(norm("contact@shop.tn"), "<email>")

    def test_unknown_domain_with_path_is_a_url(self):
        self.assertEqual(norm("clique goo.gl/xyz ou bymap.app/offre"),
                         "clique <url> ou <url>")

    def test_words_joined_by_a_dot_are_not_urls(self):
        # Une espace oubliée après un point ne doit pas créer un faux lien.
        self.assertEqual(norm("fin.Merci et/ou km/h"), "fin.merci et/ou km/h")

    def test_arabic_normalization(self):
        self.assertEqual(norm("أنا إلى آخر"), "انا الي اخر")
        self.assertEqual(norm("مَدْرَسَةٌ"), "مدرسه")
        self.assertEqual(norm("جمـــيل"), "جميل")
        self.assertEqual(norm("ٱلدار"), "الدار")
        self.assertEqual(norm("ﻻ"), "لا")  # forme de présentation → lettres de base

    def test_french_accents_and_case(self):
        self.assertEqual(norm("Reçu ÉTÉ Ça"), "recu ete ca")

    def test_elongation(self):
        self.assertEqual(norm("barchaaaaa !!!!! 🔥🔥🔥🔥 hhhhhh"), "barchaa !! 🔥🔥 hh")
        self.assertEqual(norm("بزااااف"), "بزااف")

    def test_invisible_characters_and_spaces(self):
        self.assertEqual(norm("a\u200bb  \n c\ufeff"), "ab c")
        self.assertEqual(norm(""), "")
        self.assertEqual(norm("   "), "")

    def test_emojis_are_kept(self):
        self.assertEqual(norm("Cadeau 🎁 secret 🤫"), "cadeau 🎁 secret 🤫")

    def test_idempotent(self):
        samples = ["Appelle +216 98 123 456 sur www.x.tn !!!!", "مَبْرُوك 🎉🎉🎉",
                   "Ya jme3aaaa, 3 000 DT", "ÉTÉ\u200b ٩٨١٢٣٤٥٦"]
        for text in samples:
            with self.subTest(text=text):
                self.assertEqual(norm(norm(text)), norm(text))


if __name__ == "__main__":
    unittest.main()
