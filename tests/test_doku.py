"""Doku vor der Freigabe (Regel 15 aus Fotiqueta): Anleitung in de/en/es mit denselben Bildern, jedes Bild vorhanden,
Release-Notes mit der Programmversion oben, die .txt-Fassung passend zur .md (UTF-8 mit BOM, Windows-Zeilenenden)."""
import os
import re
import unittest

import aktualisierung

PROJEKT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPRACHEN = ("de", "en", "es")


def lesen(*teile):
    with open(os.path.join(PROJEKT, *teile), encoding="utf-8-sig") as f:
        return f.read()


def bilder(code):
    """Bilder der Anleitung ohne Sprachendung: seite_alben_en.png -> seite_alben"""
    namen = re.findall(r"!\[[^\]]*\]\(\.\./\.\./docs/bilder/([^)]+)\.png\)", lesen("Anleitung", code, "Anleitung.md"))
    return [n[:-3] if code != "de" and n.endswith("_" + code) else n for n in namen]


class Anleitung(unittest.TestCase):
    def test_bilder_vorhanden(self):
        for code in SPRACHEN:
            for name in re.findall(r"\(\.\./\.\./docs/bilder/([^)]+)\)", lesen("Anleitung", code, "Anleitung.md")):
                self.assertTrue(os.path.isfile(os.path.join(PROJEKT, "docs", "bilder", name)), f"{code}: {name} fehlt")

    def test_gleiche_bilder_je_sprache(self):
        self.assertTrue(bilder("de"))
        for code in ("en", "es"):
            self.assertEqual(bilder(code), bilder("de"), code)
            for name in re.findall(r"docs/bilder/([^)]+)\.png", lesen("Anleitung", code, "Anleitung.md")):
                self.assertTrue(name.endswith("_" + code), f"{code}: {name} ist nicht das Bild dieser Sprache")

    def test_gleiche_abschnitte_je_sprache(self):
        anzahl = {c: len(re.findall(r"^## ", lesen("Anleitung", c, "Anleitung.md"), re.M)) for c in SPRACHEN}
        self.assertEqual(len(set(anzahl.values())), 1, anzahl)

    def test_keine_version_in_der_anleitung(self):
        for code in SPRACHEN:
            self.assertNotIn(aktualisierung.VERSION, lesen("Anleitung", code, "Anleitung.md"), code)


class ReleaseNotes(unittest.TestCase):
    def test_neueste_version_oben(self):
        for code in SPRACHEN:
            erste = re.search(r"^## \S+ (\d\d\.\d\d\.\d\d)", lesen("Anleitung", code, "Release_Notes.md"), re.M)
            self.assertEqual(erste.group(1), aktualisierung.VERSION, code)

    def test_txt_passt_zur_md(self):
        for code in SPRACHEN:
            with open(os.path.join(PROJEKT, "Anleitung", code, "Release_Notes.txt"), "rb") as f:
                roh = f.read()
            self.assertTrue(roh.startswith(b"\xef\xbb\xbf"), f"{code}: ohne BOM")
            self.assertNotIn(b"\n", roh.replace(b"\r\n", b""), f"{code}: nicht überall Windows-Zeilenenden")
            txt = roh.decode("utf-8-sig")
            for ueberschrift in re.findall(r"^#{2,3} (.+)$", lesen("Anleitung", code, "Release_Notes.md"), re.M):
                self.assertIn(ueberschrift.replace("**", ""), txt, code)


if __name__ == "__main__":
    unittest.main()
