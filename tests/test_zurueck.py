"""Tests für „Nextcloud → Fotos“: Album-Tags schreiben, mit Sicherung. Echtes ExifTool, nachgestellter Server."""
import hashlib
import json
import ntpath
import os
import threading
import unittest

import test_alben
from nachgestellter_server import PASSWORT
import album_schreiben as asch
import album_tags as at
import sicherung as si
import uebertragung as ue


def md5(p):
    with open(p, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()


class Plan(unittest.TestCase):
    LEER = {s: [] for s in asch.SCHLUESSEL}

    def test_plan(self):
        p = asch.plan(dict(self.LEER, Subject=["24.10"]), ["V/V 2019"], "a.jpg")
        self.assertEqual(p, {"XMP:Subject": ["24.10", "V", "V 2019"], "IPTC:Keywords": ["24.10", "V", "V 2019"],
                             "XMP:TagsList": ["24.10", "Album/V/V 2019"], "XMP-lr:HierarchicalSubject": ["24.10", "Album|V|V 2019"]})
        self.assertNotIn("IPTC:Keywords", asch.plan(self.LEER, ["A"], "a.webp"))
        self.assertEqual(asch.plan(dict(self.LEER, TagsList=["album/a"]), ["A"], "a.jpg"), {})
        p = asch.plan(dict(self.LEER, TagsList=["Álbum/B"]), ["A"], "a.jpg")
        self.assertEqual(p["XMP:TagsList"], ["Álbum/B", "Álbum/A"])                  # vorhandener Zweig bleibt
        p = asch.plan(dict(self.LEER, Keywords=["nur IPTC"]), ["A"], "a.jpg")
        self.assertEqual(p["IPTC:Keywords"], ["nur IPTC", "A"])                      # nichts geht verloren

    def test_namen(self):
        self.assertTrue(asch.passt("Karin/Urlaub", "urlaub") and asch.passt("Karin/Urlaub", "Karin - Urlaub"))
        self.assertFalse(asch.passt("Karin/Urlaub", "Karin"))
        self.assertEqual(asch.name_sauber("A/B|C  › D"), "A-B-C - D")

    def test_platz_der_sicherung(self):
        self.assertEqual(si.ziel("D:\\F+V\\a.jpg", "C:\\S\\Laeufe\\x", ntpath), "C:\\S\\Laeufe\\x\\D\\F+V\\a.jpg")
        self.assertEqual(si.ziel("\\\\NAS\\F\\a.jpg", "C:\\S", ntpath), "C:\\S\\UNC\\NAS\\F\\a.jpg")


class Zurueck(test_alben.Ablauf):
    # nur die Hilfen von Ablauf, nicht dessen Tests noch einmal
    for _n in [n for n in dir(test_alben.Ablauf) if n.startswith("test_")]:
        locals()[_n] = None

    def setUp(self):
        super().setUp()
        self.sich = os.path.join(self.tmp, "Sich")
        self.bilder = os.path.join(self.wurzel, "Fotos+Videos")
        self.ids = [self.bild(f"G/ü {i}.png", "Orte/Wien") for i in range(4)]
        self.w.alben["Handy"] = {i: f"ü {k}.png" for k, i in enumerate(self.ids)}

    def pz(self):
        return ue.pruefen_zurueck(self.w.adresse, self.w.login, PASSWORT, self.wurzel, [])

    def waehle(self, s):
        for a in s["alben"]:
            a["gewaehlt"] = bool(a["neu"])
        return s

    def pfad(self, i):
        return os.path.join(self.bilder, "G", f"ü {i}.png")

    def test_schreiben_und_sicherung(self):
        fremd = self.bild("Woanders/ü 1.png")                                       # gleicher Name, nicht im Album
        self.assertNotIn(fremd, self.w.alben["Handy"])
        vorher = {i: (md5(self.pfad(i)), os.stat(self.pfad(i)).st_mtime_ns) for i in range(4)}
        f = os.path.join(self.bilder, "Woanders", "ü 1.png")
        fremd_vorher = md5(f)
        s = self.pz()
        self.assertFalse(any(a["gewaehlt"] for a in s["alben"]))                     # nichts vorausgewählt
        lauf = ue.schreiben_zurueck(self.waehle(s), self.sich)
        self.assertEqual((s["alben"][0]["dazu"], s["alben"][0]["fehler"], s["alben"][0]["fertig"]), (4, [], True))
        self.assertEqual(md5(f), fremd_vorher)
        for i in range(4):
            meta = asch.lesen([self.pfad(i)])[self.pfad(i)]
            self.assertEqual(meta["TagsList"], ["Orte/Wien", "Album/Handy"])
            self.assertEqual(md5(si.ziel(self.pfad(i), lauf)), vorher[i][0])         # Sicherung = Stand vorher
            self.assertEqual(int(os.stat(self.pfad(i)).st_mtime), vorher[i][1] // 10 ** 9)   # Dateidatum bleibt
        with open(os.path.join(lauf, "lauf.jsonl"), encoding="utf-8") as d:
            zeilen = [json.loads(z) for z in d if z.strip()]
        self.assertTrue(len(zeilen) == 4 and all(z["ohne_protokoll"] and z["protokoll"] is None for z in zeilen))
        self.assertEqual({p[0] for p in self.w.protokoll}, {"GET", "PROPFIND"})      # am Server nur gelesen
        self.assertEqual(sum(len(a["neu"]) for a in self.pz()["alben"]), 0)

    def test_gruende(self):
        vorher = self.pz()["alben"][0]["gesamt"]
        self.w.alben["Handy"].update({900: "film.mp4", 902: "Clip.MOV", 901: "anderswo.jpg"})
        a = self.pz()["alben"][0]
        g = {os.path.basename(f): x for f, x in a["fehlt"]}
        self.assertIn("nicht im gewählten Ordner", g["anderswo.jpg"])
        # Videos werden ignoriert (Nutzer 19.12.2026): nicht gemeldet, nicht gezählt
        self.assertNotIn("film.mp4", g)
        self.assertNotIn("Clip.MOV", g)
        self.assertEqual(a["gesamt"], vorher + 1)
        self.assertNotIn(900, a["fotos"])

    def test_ohne_sicherung_kein_schreiben(self):
        with open(self.sich, "w") as f:
            f.write("Datei statt Ordner")
        vorher = [md5(self.pfad(i)) for i in range(4)]
        s = self.waehle(self.pz())
        ue.schreiben_zurueck(s, self.sich)
        self.assertEqual(len(s["alben"][0]["fehler"]), 4)
        self.assertEqual([md5(self.pfad(i)) for i in range(4)], vorher)

    def test_platz_fehlt(self):
        self.addCleanup(setattr, si, "PLATZ_RESERVE", si.PLATZ_RESERVE)
        si.PLATZ_RESERVE = 1 << 60
        vorher = [md5(self.pfad(i)) for i in range(4)]
        with self.assertRaises(si.PlatzFehlt):
            ue.schreiben_zurueck(self.waehle(self.pz()), self.sich)
        self.assertEqual([md5(self.pfad(i)) for i in range(4)], vorher)

    def test_stoppen_und_weiter(self):
        s, halt = self.waehle(self.pz()), threading.Event()
        with self.assertRaises(at.Gestoppt):
            ue.schreiben_zurueck(s, self.sich, lambda t, i=0, n=0: halt.set() if i == 2 else None, halt.is_set)
        a = s["alben"][0]
        self.assertEqual((a["da"], len(a["neu"]), a["dazu"]), (2, 2, 2))
        ue.schreiben_zurueck(s, self.sich)
        self.assertEqual((a["da"], len(a["neu"]), a["dazu"]), (4, 0, 2))

    def test_kaputtes_und_verschwundenes_foto(self):
        s = self.waehle(self.pz())
        os.remove(self.pfad(0))
        with open(self.pfad(1), "r+b") as f:
            f.truncate(20)
        kaputt = md5(self.pfad(1))
        ue.schreiben_zurueck(s, self.sich)
        a = s["alben"][0]
        self.assertEqual((a["dazu"], len(a["fehler"])), (2, 2))
        self.assertIn("seit dem Prüfen", dict(a["fehler"])[self.pfad(0)])
        self.assertEqual(md5(self.pfad(1)), kaputt)


if __name__ == "__main__":
    unittest.main()
