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


def anleitung(code):
    """Alle Teile der Anleitung einer Sprache hintereinander (00_Uebersicht.md, 01_….md …)"""
    return "\n".join(lesen("Anleitung", code, n) for n in teil_namen(code))


def teil_namen(code):
    return sorted(n for n in os.listdir(os.path.join(PROJEKT, "Anleitung", code)) if re.fullmatch(r"\d\d_[\w-]+\.md", n))


def bilder(code):
    """Bilder der Anleitung ohne Sprachendung: seite_alben_en.png -> seite_alben"""
    namen = re.findall(r"!\[[^\]]*\]\(\.\./\.\./docs/bilder/([^)]+)\.png\)", anleitung(code))
    return [n[:-3] if code != "de" and n.endswith("_" + code) else n for n in namen]


class Anleitung(unittest.TestCase):
    def test_bilder_vorhanden(self):
        for code in SPRACHEN:
            for name in re.findall(r"\(\.\./\.\./docs/bilder/([^)]+)\)", anleitung(code)):
                self.assertTrue(os.path.isfile(os.path.join(PROJEKT, "docs", "bilder", name)), f"{code}: {name} fehlt")

    def test_gleiche_bilder_je_sprache(self):
        self.assertTrue(bilder("de"))
        for code in ("en", "es"):
            self.assertEqual(bilder(code), bilder("de"), code)
            for name in re.findall(r"docs/bilder/([^)]+)\.png", anleitung(code)):
                self.assertTrue(name.endswith("_" + code), f"{code}: {name} ist nicht das Bild dieser Sprache")

    def test_gleiche_abschnitte_je_sprache(self):
        anzahl = {c: len(re.findall(r"^## ", anleitung(c), re.M)) for c in SPRACHEN}
        self.assertEqual(len(set(anzahl.values())), 1, anzahl)

    def test_teile_und_verweise(self):
        """Nutzer 23.12.2026: Doku in Teilen wie bei Fotiqueta - dieselben Teile je Sprache, jeder Verweis führt zu einem
        vorhandenen Teil, die Übersicht nennt alle, und das Programm kennt nur vorhandene Teile"""
        self.assertEqual(teil_namen("de")[0], "00_Uebersicht.md")
        for code in SPRACHEN:
            self.assertEqual(teil_namen(code), teil_namen("de"), code)
            for name in teil_namen(code):
                text = lesen("Anleitung", code, name)
                for ziel in re.findall(r"\]\(((?:\.\./\w+/)?[\w-]+\.md)\)", text):
                    self.assertTrue(os.path.isfile(os.path.join(PROJEKT, "Anleitung", code, ziel)), f"{code}/{name}: {ziel}")
                if name != "00_Uebersicht.md":
                    self.assertIn("(00_Uebersicht.md)", text, f"{code}/{name}: kein Weg zurück zur Übersicht")
                    self.assertIn(f"({name})", lesen("Anleitung", code, "00_Uebersicht.md"), f"{code}: {name} fehlt in der Übersicht")
        for teil in [None, *aktualisierung.TEILE]:
            self.assertIn(aktualisierung.anleitung(teil)[:-4] + ".md", teil_namen("de"), teil)

    def test_keine_version_in_der_anleitung(self):
        for code in SPRACHEN:
            self.assertNotIn(aktualisierung.VERSION, anleitung(code), code)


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
