"""Drei Sprachen wie in Fotiqueta: gleiche Schlüssel und Platzhalter, jeder Text im Code vorhanden, Oberfläche baut sich in jeder Sprache."""
import ast
import glob
import os
import re
import sys
import tkinter as tk
import unittest

HIER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HIER)
import sprache                                       # noqa: E402


def flach(d, p=()):
    for k, v in d.items():
        if isinstance(v, dict) and not (set(v) == {"eins", "mehr"}):
            yield from flach(v, p + (k,))
        else:
            yield p + (k,), v


def platzhalter(v):
    return set(re.findall(r"\{(\w+)\}", " ".join(v.values()) if isinstance(v, dict) else str(v)))


class Sprachen(unittest.TestCase):
    def tearDown(self):
        sprache.setzen("de")

    def test_drei_sprachen(self):
        self.assertEqual(sprache.verfuegbar(), ["de", "en", "es"])
        self.assertEqual(dict(sprache.namen()), {"de": "Deutsch", "en": "English", "es": "Español"})

    def test_gleiche_schluessel_und_platzhalter(self):
        for bereich in sprache.bereiche("de"):
            de = dict(flach(sprache.laden("de", bereich)))
            for code in ("en", "es"):
                andere = dict(flach(sprache.laden(code, bereich) or {}))
                self.assertEqual(set(de), set(andere), f"{code}/{bereich}")
                for k, v in de.items():
                    if k[-1].startswith("_"):
                        continue
                    self.assertEqual(platzhalter(v), platzhalter(andere[k]), f"{code}/{bereich}: {k}")
                    self.assertEqual(isinstance(v, dict), isinstance(andere[k], dict), f"{code}/{bereich}: {k}")
        self.assertEqual(sprache.bereiche("de"), sprache.bereiche("en"), sprache.bereiche("es"))

    def test_jeder_text_im_code_vorhanden(self):
        """Alle Aufrufe T("…"), sprache.text("bereich", "…") und sprache.anzahl("wort", …) mit festen Schlüsseln"""
        fehlt, geprueft = [], []
        for d in glob.glob(os.path.join(HIER, "*.py")):
            with open(d, encoding="utf-8") as f:
                quelle = f.read()
            m = re.search(r'T = sprache\.bereich\("(\w+)"\)', quelle)
            for n in ast.walk(ast.parse(quelle)):
                if not isinstance(n, ast.Call):
                    continue
                fn = n.func
                name = fn.id if isinstance(fn, ast.Name) else f"{fn.value.id}.{fn.attr}" if isinstance(fn, ast.Attribute) and isinstance(
                    fn.value, ast.Name) else ""
                teile = []
                for a in n.args:
                    if isinstance(a, ast.Constant) and isinstance(a.value, str):
                        teile.append(a.value)
                    else:
                        break
                if name == "T" and m and teile:
                    pfad = (m[1], *teile)
                elif name == "sprache.text" and len(teile) >= 2:
                    pfad = tuple(teile)
                elif name in ("sprache.anzahl", "W") and teile:
                    pfad = ("allgemein", "woerter", teile[0])
                else:
                    continue
                geprueft.append(pfad)
                if len(teile) < len(n.args):     # nicht fester Teil (z. B. Variable): bis dahin muss es einen Bereich geben
                    if not isinstance(sprache.eintrag(*pfad), dict):
                        fehlt.append((os.path.basename(d), n.lineno, pfad))
                elif sprache.eintrag(*pfad) is None:
                    fehlt.append((os.path.basename(d), n.lineno, pfad))
        self.assertEqual(fehlt, [])
        self.assertGreater(len(geprueft), 300)              # die Suche findet die Aufrufe wirklich

    def test_zahlen_und_mehrzahl(self):
        sprache.setzen("en")
        self.assertEqual(sprache.anzahl("foto", 1234), "1,234 photos")
        self.assertEqual(sprache.anzahl("album", 1), "1 album")
        self.assertEqual(sprache.dezimal(1234.5), "1,234.5")
        sprache.setzen("es")
        self.assertEqual(sprache.anzahl("album", 2), "2 álbumes")
        self.assertEqual(sprache.dezimal(1234.5), "1.234,5")
        sprache.setzen("de")
        self.assertEqual(sprache.anzahl("foto", 1234), "1.234 Fotos")

    def test_rueckfall_und_kaputter_platzhalter(self):
        self.assertEqual(sprache.text("gibt_es_nicht", "x"), "x")
        self.assertEqual(sprache.fuellen("a {falsch}", richtig=1), "a {falsch}")

    def test_beim_start(self):
        self.assertEqual(sprache.beim_start("es"), "es")
        self.assertEqual(sprache.beim_start("xx"), sprache.fotiqueta_sprache() or sprache.windows_sprache())

    def test_oberflaeche_in_jeder_sprache(self):
        import Nextcloud_Alben as n
        import merker
        import tempfile
        alt = merker.DATEI
        self.addCleanup(setattr, merker, "DATEI", alt)
        for code in ("en", "es", "de"):
            merker.DATEI = os.path.join(tempfile.mkdtemp(), "e.json")
            sprache.setzen(code)
            root = tk.Tk()
            try:
                app = n.App(root, konten=[])
                for s in app.seiten:
                    app.zeige(s)
                    root.update()
                titel = app.menue.teile["sicherungen"][2].cget("text")
                self.assertEqual(titel, {"de": "Sicherungen", "en": "Backups", "es": "Copias de seguridad"}[code])
                self.assertIn({"de": "Bereit", "en": "Ready", "es": "Listo"}[code], app.seiten["hin"].fortschritt.cget("text"))
            finally:
                root.destroy()


if __name__ == "__main__":
    unittest.main()
