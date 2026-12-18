"""Tests für Album-Tags und Übertragung, mit echtem ExifTool und nachgestelltem Server.
Anderes ExifTool: Umgebungsvariable EXIFTOOL_TEST (Befehl, mit Leerzeichen getrennt)."""
import base64
import os
import subprocess
import tempfile
import threading
import time
import unittest

from basis import Basis                              # legt auch die Suchpfade fest
from nachgestellter_server import PASSWORT
import album_tags as at
import merker
import nc_schnittstelle as nc
import uebertragung as ue

if os.environ.get("EXIFTOOL_TEST"):
    at.EXIFTOOL = os.environ["EXIFTOOL_TEST"].split()
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")


def schluessel(*tags, hier=()):
    return at.alben_von({"TagsList": list(tags), "HierarchicalSubject": list(hier)})


class Tags(unittest.TestCase):
    def test_erkennen(self):
        self.assertEqual(schluessel("Album/Venezuela 2020", "Orte/Wien", hier=["Album|Venezuela 2020", "Album|Karin"]),
                         ["Venezuela 2020", "Karin"])
        self.assertEqual(schluessel("Álbum/Año", "ÁLBUM/B", "album/c"), ["Año", "B", "c"])
        self.assertEqual(schluessel("Album", "Album/", "Album//x", "Album/1/2/3/4", "Mein Album/x"), [])
        self.assertEqual(at.alben_von({"TagsList": "Album/Nur eins"}), ["Nur eins"])
        self.assertEqual(at.alben_von({"Subject": ["Venezuela 2020"]}), [])

    def test_namen(self):
        a = at.nach_alben({"1": ["Venezuela/Venezuela 2019", "Karin/Urlaub"], "2": ["venezuela/venezuela 2019", "Paula/Urlaub"],
                           "3": ["Venezuela/Venezuela 2019"]})
        self.assertEqual([(x["name"], len(x["fotos"]), x["lang"], x["unklar"]) for x in a],
                         [("Karin - Urlaub", 1, True, False), ("Paula - Urlaub", 1, True, False), ("Venezuela 2019", 3, False, False)])
        a = at.nach_alben({"1": ["A/B"], "2": ["C/B"], "3": ["A - B"], "4": [".."]})
        self.assertEqual({x["name"]: x["unklar"] for x in a}, {"A - B": True, "C - B": False, "..": True})


class Merker(unittest.TestCase):
    def test_merken(self):
        with tempfile.TemporaryDirectory() as t:
            self.addCleanup(setattr, merker, "DATEI", merker.DATEI)
            merker.DATEI = os.path.join(t, "neu", "einstellungen.json")
            self.assertEqual(merker.lesen(), {})
            merker.merken("a", "ü+")
            merker.merken("b", [1])
            self.assertEqual(merker.lesen(), {"a": "ü+", "b": [1]})
            with open(merker.DATEI, "w") as f:
                f.write("kaputt")
            self.assertEqual(merker.lesen(), {})


class Ablauf(Basis):
    def setUp(self):
        super().setUp()
        for p in self.fotos:
            os.remove(p)
        self.fotos, self.nr = [], 1000
        self.w.dateien.clear()

    def bild(self, rel, *tags, in_wolke=True, besitzer=None):
        p = os.path.join(self.wurzel, "Fotos+Videos", *rel.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(PNG)
        if tags:
            with open(os.path.join(self.tmp, "a.args"), "w", encoding="utf-8") as f:
                f.write("\n".join(["-overwrite_original"] + [f"-XMP-digiKam:TagsList={t}" for t in tags] + [p]))
            subprocess.run([*(at.EXIFTOOL or [at.exiftool_finden()]), "-charset", "filename=utf8", "-@",
                            os.path.join(self.tmp, "a.args")], check=True, capture_output=True)
        self.nr += 1
        if in_wolke:
            self.w.dateien[("Fotos+Videos", *rel.split("/"))] = (self.nr, os.path.getsize(p), besitzer or self.w.uid)
        return self.nr

    def p(self, **k):
        return ue.pruefen(self.w.adresse, self.w.login, PASSWORT, os.path.join(self.wurzel, "Fotos+Videos"), [], **k)

    def je(self, s):
        return {a["name"]: (len(a["fotos"]), a["da"], len(a["neu"]), len(a["fehlt"])) for a in s["alben"]}

    def test_alles(self):
        a = self.bild("Año & 1/ä+b #1.png", "Album/Venezuela/Venezuela 2019", "Album/Karin", "Orte/Wien")
        b = self.bild("Año & 1/b.PNG", "Album/Karin")
        c = self.bild("Süd/Tief/c.png", "Álbum/Karin")
        self.bild("Süd/neu.png", "Album/Karin", in_wolke=False)
        self.bild("nur PC/x.png", "Album/Karin", in_wolke=False)
        self.bild("Süd/fremd.png", "Album/Karin", besitzer="paula")
        self.bild("ohne.png")
        with open(os.path.join(self.wurzel, "Fotos+Videos", "kaputt.jpg"), "wb") as f:
            f.write(b"kein Bild")
        open(os.path.join(self.wurzel, "Fotos+Videos", "fern.jpg.nextcloud"), "w").close()
        self.w.alben["karin"] = {b: "b.PNG", 77: "nur dort.jpg"}                     # andere Schreibweise am Server
        fortschritt = []
        s = self.p(melden=lambda *x: fortschritt.append(x))
        self.assertEqual({p[0] for p in self.w.protokoll}, {"GET", "PROPFIND"})
        self.assertEqual(self.je(s), {"karin": (6, 1, 2, 3), "Venezuela 2019": (1, 0, 1, 0)})
        self.assertEqual((len(s["online"]), len(s["unlesbar"]), s["ohne"], s["fotos"]), (1, 1, 1, 8))
        self.assertEqual(len(ue.auffaellig(s)), 5)
        self.assertEqual((ue.summen(s), s["mit"]), ({"gesamt": 7, "da": 1, "neu": 3, "aus": 3}, 6))
        ue.uebertragen(s)
        self.assertEqual({k: set(v) for k, v in self.w.alben.items()}, {"karin": {a, b, c, 77}, "Venezuela 2019": {a}})
        self.assertEqual(self.je(s), {"karin": (6, 3, 0, 3), "Venezuela 2019": (1, 1, 0, 0)})
        self.assertEqual(next(x["gesamt"] for x in s["alben"] if x["name"] == "karin"), 4)
        self.assertEqual(self.je(self.p()), self.je(s))                             # zweites Prüfen: nichts mehr neu
        self.assertLessEqual({p[0] for p in self.w.protokoll}, {"GET", "PROPFIND", "MKCOL", "COPY"})
        for geheim in (PASSWORT, self.w.login, self.w.uid, "127.0.0.1"):
            self.assertNotIn(geheim, ue.bericht(s, "ok"))

    def test_abgewaehlt_und_leer(self):
        self.bild("a.png", "Album/A")
        self.bild("b.png", "Album/B")
        self.bild("c.png", "Album/C", in_wolke=False)
        s = self.p()
        s["alben"][0]["gewaehlt"] = False
        ue.uebertragen(s)
        self.assertEqual(set(self.w.alben), {"B"})                                  # A abgewählt, C wäre leer

    def test_stoppen_und_weiter(self):
        for i in range(6):
            self.bild(f"{i}.png", "Album/A")
        s, halt = self.p(), threading.Event()
        with self.assertRaises(at.Gestoppt):
            ue.uebertragen(s, lambda t, i=0, n=0: halt.set() if i == 2 else None, halt.is_set)
        self.assertEqual((len(self.w.alben["A"]), s["alben"][0]["da"], len(s["alben"][0]["neu"])), (2, 2, 4))
        ue.uebertragen(s)
        self.assertEqual(len(self.w.alben["A"]), 6)
        self.assertEqual(sum(p[0] == "COPY" for p in self.w.protokoll), 6)
        with self.assertRaises(at.Gestoppt):
            self.p(stopp=lambda: True)

    def test_kurze_stoerung(self):
        for i in range(3):
            self.bild(f"{i}.png", "Album/A")
        s, alt = self.p(), ue.WARTEN
        self.addCleanup(setattr, ue, "WARTEN", alt)
        ue.WARTEN = (0.5, 0.5)
        self.w.stoerung = {"COPY": 503}
        threading.Timer(0.3, self.w.stoerung.clear).start()
        ue.uebertragen(s)
        self.assertEqual(len(self.w.alben["A"]), 3)
        self.w.alben.clear()
        s = self.p()
        self.w.stoerung = {"COPY": 503}
        with self.assertRaises(nc.NcFehler):
            ue.uebertragen(s)
        self.w.stoerung = {"COPY": 401}
        vorher = len(self.w.protokoll)
        with self.assertRaises(nc.NcFehler):
            ue.uebertragen(self.p())
        self.assertEqual(sum(p[0] == "COPY" for p in self.w.protokoll[vorher:]), 1)  # kein Hämmern bei abgelehnter Anmeldung

    def test_album_verschwindet(self):
        self.bild("1.png", "Album/A")
        self.w.alben["A"] = {}
        s = self.p()
        del self.w.alben["A"]
        ue.uebertragen(s)
        self.assertEqual(len(s["alben"][0]["fehler"]), 1)
        ue.uebertragen(s)                                                            # danach wird es neu angelegt
        self.assertEqual(len(self.w.alben["A"]), 1)

    def test_verbinden(self):
        self.w.alben["A"] = {}
        self.assertEqual(ue.verbinden(self.w.adresse, self.w.login, PASSWORT)[1:], ("34.0.7", ["A"]))
        self.assertEqual({p[0] for p in self.w.protokoll}, {"GET", "PROPFIND"})
        with self.assertRaisesRegex(nc.NcFehler, "Anmeldung abgelehnt"):
            ue.verbinden(self.w.adresse, self.w.login, "falsch")

    def test_foto_seit_dem_pruefen_weg(self):
        self.bild("1.png", "Album/A")
        self.bild("2.png", "Album/A")
        s = self.p()
        del self.w.dateien[("Fotos+Videos", "1.png")]
        ue.uebertragen(s)
        self.assertEqual(len(self.w.alben["A"]), 1)
        self.assertIn("seit dem Prüfen", s["alben"][0]["fehler"][0][1])

    def test_falscher_ordner(self):
        with self.assertRaisesRegex(at.TagFehler, "liegt nicht im Nextcloud-Ordner"):
            ue.pruefen(self.w.adresse, self.w.login, PASSWORT, self.tmp, [])
        self.assertEqual(self.w.protokoll, [])

    def test_fotos_bleiben_unveraendert(self):
        self.bild("1.png", "Album/A")
        p = os.path.join(self.wurzel, "Fotos+Videos", "1.png")

        def stand():
            with open(p, "rb") as f:
                return f.read(), os.stat(p).st_mtime_ns
        vorher = stand()
        time.sleep(0.02)
        ue.uebertragen(self.p())
        self.assertEqual(stand(), vorher)
        self.assertEqual(os.listdir(os.path.join(self.wurzel, "Fotos+Videos")).count("1.png_original"), 0)


if __name__ == "__main__":
    unittest.main()
