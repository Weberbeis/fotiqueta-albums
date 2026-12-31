"""Tests zu den kleinen Punkten 8 bis 16 aus der Durchsicht des ganzen Programms (umgesetzt 27.12.2026)."""
import ctypes
import os
import threading
import time
import unittest
from types import SimpleNamespace
from unittest import mock

from basis import HIER  # noqa: F401  (legt die Suchpfade fest)
import album_tags as at
import dienst_basis as db
import sicherung as si
import test_takeout as tt
import test_uebergabe as tue
import test_umbenennen as tum
import test_zipalben as tza
import test_zurueck as tz
import uebergabe as ug
import uebertragung as ue
import zipalben as za

PROJEKT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def sperre_mit(warteschritte):
    """Schreibsperre, die wartet wie unter Windows: warten(), dann warteschritte-mal stopp() fragen"""
    def rein(sperre):
        sperre.warten()
        for _ in range(warteschritte):
            if sperre.stopp():
                raise sperre.abbruch()
        return sperre
    return mock.patch.object(ue.Schreibsperre, "__enter__", rein)


class Auspacken(tza.Grundlage):
    """Punkte 8, 10, 11 und 13"""

    def plan(self, **mehr):
        s = ue.pruefen_zurueck(self.quelle, "", "", self.pc, [], art="zipalben", **mehr)
        for a in s["alben"]:
            a["gewaehlt"] = True
        return s

    def test_stopp_beim_auspacken_und_weitermachen(self):
        self.zip("Wien 2019.zip", {f"IMG_{i}.png": tza.png(i) for i in range(4)})
        ziel, sich = os.path.join(self.tmp, "Ausgepackt"), os.path.join(self.tmp, "Sicherung")
        s, rufe = self.plan(auspacken=ziel), []

        def stopp():
            rufe.append(1)
            return len(rufe) > 2
        with self.assertRaises(at.Gestoppt):
            ue.schreiben_zurueck(s, sich, stopp=stopp)
        self.assertEqual((s["ausgepackt_jetzt"], s["sicherung"], len(s["alben"][0]["neu"])), (2, None, 4))
        ue.schreiben_zurueck(s, sich)                            # derselbe Plan: der Rest, nichts doppelt
        self.assertEqual((s["ausgepackt_jetzt"], s["alben"][0]["dazu"], s["alben"][0]["fertig"]), (2, 4, True))
        fotos = sorted(os.listdir(os.path.join(ziel, "Wien 2019")))
        self.assertEqual(fotos, [f"IMG_{i}.png" for i in range(4)])
        pfade = [os.path.join(ziel, "Wien 2019", f) for f in fotos]
        self.assertEqual(at.alben_lesen(pfade)[0], {p: ["Wien 2019"] for p in pfade})

    def test_stopp_beim_warten_nach_dem_auspacken(self):
        self.zip("Wien 2019.zip", {"IMG_1.png": tza.png(1)})
        s, halt = self.plan(auspacken=os.path.join(self.tmp, "Ausgepackt")), []

        def melden(text, i=0, n=0):
            if text == ue.T("melden", "warten_fotiqueta"):
                halt.append(1)
        with sperre_mit(1), self.assertRaises(at.Gestoppt):
            ue.schreiben_zurueck(s, os.path.join(self.tmp, "Sicherung"), melden, lambda: bool(halt))
        self.assertEqual((s["ausgepackt_jetzt"], s["sicherung"]), (1, None))

    def test_lange_pfade(self):
        """Über 260 Zeichen: auspacken, taggen, wiederfinden, zurücknehmen (die Grenze gibt es nur unter Windows)."""
        self.zip("Wien 2019.zip", {"IMG_1.png": tza.png(1)})
        ziel = os.path.join(self.pc, *["Ein ziemlich langer Ordnername " + str(i) * 20 for i in range(1, 6)])
        self.assertGreater(len(ziel), 260)
        s, sich = self.plan(auspacken=ziel), os.path.join(self.tmp, "Sicherung")
        ue.schreiben_zurueck(s, sich)
        foto = os.path.join(ziel, "Wien 2019", "IMG_1.png")
        self.assertEqual((s["alben"][0]["fehler"], s["alben"][0]["fertig"]), ([], True))
        self.assertEqual(at.fotos_suchen(self.pc)[0], [foto])
        self.assertEqual(at.alben_lesen([foto]), ({foto: ["Wien 2019"]}, []))
        self.assertEqual(si.zuruecknehmen(sich, si.laeufe(sich)[0]["id"]), (1, []))
        self.assertEqual(at.alben_lesen([foto]), ({foto: []}, []))

    def test_ausgepackter_export_im_bilderordner(self):
        e = tt.Export(self.pc)
        e.album("Wien", "Wien")
        e.foto("Wien", "a.png", tza.png(1))
        for quelle in (self.pc, os.path.join(self.pc, "Takeout")):
            with self.assertRaises(at.TagFehler) as f:
                ue.pruefen_zurueck(quelle, "", "", self.pc, [], art="takeout")
            self.assertEqual(str(f.exception), ue.T("export_im_bilderordner"))
        eigene = os.path.join(self.tmp, "Eigene")
        os.makedirs(eigene)
        self.assertEqual([a["name"] for a in ue.pruefen_zurueck(self.pc, "", "", eigene, [], art="takeout")["alben"]], ["Wien"])

    def test_temp_voll(self):
        self.am_pc("anders.png", tza.png(9))
        p = self.zip("Wien.zip", {"IMG_1.png": tza.png(1)})
        leser = self.leser()
        leser.anmelden()
        d = leser._dateien[0]
        with self.assertRaises(db.DienstFehler) as e:            # Ziel nicht beschreibbar
            za.ZipAlben._kopie(d, os.path.join(self.tmp, "fehlt", "1.png"))
        self.assertEqual(str(e.exception), za.T("zipalben", "temp_voll"))
        with mock.patch.object(za.tempfile, "mkdtemp", side_effect=OSError(28, "voll")), self.assertRaises(db.DienstFehler):
            list(leser._in_paketen({"x": d}, True))
        gut = os.path.join(self.tmp, "1.png")
        self.assertTrue(za.ZipAlben._kopie(d, gut))
        with open(gut, "rb") as f:
            self.assertEqual(f.read(), tza.png(1))
        self.assertTrue(za.ZipAlben._kopie(d, gut, 10))          # nur der Anfang
        self.assertEqual(os.path.getsize(gut), 10)
        leser.schliessen()
        os.remove(p)                                             # Quelle nicht lesbar: übergehen wie bisher
        self.assertFalse(za.ZipAlben._kopie(d, gut))


class Zuruecknehmen(tum.Umbenennen):
    """Punkte 9 und 14"""
    for _n in [n for n in dir(tum.Umbenennen) if n.startswith("test_")]:
        locals()[_n] = None

    def test_stopp_beim_warten(self):
        self.um(self.stand(), "Reise 2019", "2020")
        alben, tags, ids = sorted(self.w.alben), self.tags_von(0), {si.laeufe(self.sich)[0]["id"]}
        zugang = (self.w.adresse, self.w.login, tum.PASSWORT)
        with sperre_mit(1), self.assertRaises(at.Gestoppt):
            ue.zuruecknehmen(self.sich, ids, zugang, stopp=lambda: True)
        self.assertEqual((sorted(self.w.alben), self.tags_von(0)), (alben, tags))
        self.assertFalse(si.laeufe(self.sich)[0]["zurueckgenommen"])
        ue.zuruecknehmen(self.sich, ids, zugang, stopp=lambda: True)      # ohne Warten läuft es ganz durch
        self.assertIn("Reise 2019", self.w.alben)

    def test_fehler_von_windows_beim_warten(self):
        s = self.stand()
        vorher = [tz.md5(self.v(i)) for i in range(3)]
        for griff, antwort in ((77, -1), (77, 0xFFFFFFFF), (None, 0), (0, 0)):      # Warten geht nicht / Sperre nicht zu bekommen
            with self.subTest(griff=griff, antwort=antwort):
                kern = SimpleNamespace(CreateMutexW=lambda *a, g=griff: g, WaitForSingleObject=lambda *a, x=antwort: x,
                                       CloseHandle=lambda g: 1, ReleaseMutex=lambda g: 1)
                with mock.patch.object(ctypes, "windll", SimpleNamespace(kernel32=kern), create=True), \
                        mock.patch.object(ug, "os", SimpleNamespace(name="nt")), self.assertRaises(at.TagFehler) as e:
                    self.um(s, "Reise 2019", "2020")
                self.assertEqual(str(e.exception), ue.T("sperre_fehler"))
                self.assertIn("Reise 2019", self.w.alben)
                self.assertEqual([tz.md5(self.v(i)) for i in range(3)], vorher)
                self.assertEqual(si.laeufe(self.sich), [])
        self.assertTrue(self.um(s, "Reise 2019", "2020")[3]["nextcloud"])           # danach geht es wieder


class Fenster(tue.Fenster):
    """Punkte 8, 9 und 12 im Fenster"""
    for _n in [n for n in dir(tue.Fenster) if n.startswith("test_")]:
        locals()[_n] = None

    def _bis(self, fertig, sekunden=8):
        ende = time.time() + sekunden
        while time.time() < ende and not fertig():
            self.root.update()
            time.sleep(0.02)
        self.assertTrue(fertig())

    def test_weitermachen(self):
        app = self.app_mit()
        app.zeige("zurueck")
        imp, foto = app.seiten["zurueck"], os.path.join(self.a, "x.jpg")
        album = {"name": "Alb", "schluessel": "Alb", "lang": False, "unklar": False, "gibt_es": True, "gesamt": 1, "da": 0,
                 "neu": [(foto, None, 1)], "fehlt": [], "fehler": [], "dazu": 0, "fertig": False, "gewaehlt": True, "fotos": [1]}
        stand = imp.stand = {"zurueck": True, "wolke": object(), "version": "x", "ordner": self.a, "fotos": 1, "online": [],
                             "unlesbar": [], "ohne": 0, "mit": 1, "auspacken": {}, "ziel": "Z", "ausgepackt": {}, "groessen": {},
                             "hinweise": [], "ausgepackt_jetzt": 2, "sicherung": None, "alben": [album]}
        imp.gehe("schreiben")
        imp._geschrieben(None, "gestoppt")
        self.assertEqual((imp.schritt, bool(imp.k_weitermachen.winfo_manager())), ("fertig", True))
        self.assertIn(imp.k_weitermachen.cget("text"), imp.meldung_text)
        self.assertIn("2", imp.meldung_text)                     # die schon ausgepackten Fotos
        gestartet = []
        imp.starten = lambda: gestartet.append(imp.stand)
        imp.k_weitermachen.invoke()
        self.assertEqual((gestartet, imp.schritt, imp.ergebnis), ([stand], "schreiben", None))
        imp._geschrieben(None, "gestoppt")
        imp.veraltet()                                           # Ordner oder Fotos geändert: kein Weitermachen mehr
        self.assertFalse(imp.k_weitermachen.winfo_manager())
        imp.neu_beginnen()
        imp.stand = stand
        album["neu"] = []
        imp._geschrieben(None, "gestoppt")                       # gestoppt, aber nichts mehr übrig
        self.assertFalse(imp.k_weitermachen.winfo_manager())
        self.assertNotIn(imp.k_weitermachen.cget("text"), imp.meldung_text)

    def test_stoppen_beim_zuruecknehmen(self):
        app = self.app_mit()
        app.zeige("sicherungen")
        s = app.seiten["sicherungen"]
        self.assertFalse(s.k_stopp.winfo_manager())

        def aufgabe(melden, stopp):
            melden(ue.T("melden", "warten_fotiqueta"))
            while not stopp():
                time.sleep(0.02)
            raise at.Gestoppt
        app.arbeiten(s, aufgabe, s._zurueckgenommen, schreibt=True)
        self._bis(s.k_stopp.winfo_manager)
        s.k_stopp.invoke()
        self._bis(lambda: not app.laeuft)
        self.root.update()
        self.assertFalse(s.k_stopp.winfo_manager())
        import seite_sicherungen as ss
        self.assertEqual(s.meldung.text.cget("text"), ss.T("gestoppt_vorher"))

    def test_zugang_nextcloud_bei_anderer_verbindung(self):
        app = self.app_mit()
        v = app.verbindungen
        v._sitzung[self.nc["id"]] = "app-passwort-123"
        t, _ = v.aufnehmen(None, "Google", os.path.join(self.tmp, "takeout.zip"), "", "", False, art="takeout")
        v.aktiv_id = t["id"]
        self.assertEqual(app.art(), "takeout")
        self.assertEqual(app.zugang_nextcloud(), ("https://cloud.example.org", "erika", "app-passwort-123"))
        v.liste[:] = [x for x in v.liste if x["art"] != "nextcloud"]
        self.assertIsNone(app.zugang_nextcloud())


class Symbole(tue.Fenster):
    """Nutzer 27.12.2026: Import = Haus, Export = Wolke, Verbindungen = Stecker, selbst gezeichnet"""
    for _n in [n for n in dir(tue.Fenster) if n.startswith("test_")]:
        locals()[_n] = None

    def test_menue(self):
        import stil as S
        for name in ("haus", "wolke", "stecker"):
            for fassung in ("", "_weiss", "_gross"):
                for stufe in S.GROESSEN:
                    self.assertTrue(os.path.isfile(os.path.join(PROJEKT, "bilder", f"sym_{name}{fassung}_{stufe}.png")))
        app = self.app_mit()
        for seite, name in (("zurueck", "haus"), ("hin", "wolke"), ("verbindungen", "stecker")):
            app.zeige(seite)
            for s, n in (("zurueck", "haus"), ("hin", "wolke"), ("verbindungen", "stecker")):
                self.assertEqual(str(app.menue.teile[s][1].cget("image")), str(S.symbol_bild(n, "_weiss" if s == seite else "")))
        self.root.update()
        hoehen = {s: app.menue.teile[s][0].winfo_height() for s in ("hin", "alben", "verbindungen")}
        self.assertLessEqual(max(hoehen.values()) - min(hoehen.values()), 3, hoehen)


class Kleines(tza.Grundlage):
    def test_einstellungen_aus_mehreren_threads(self):
        import merker
        ts = [threading.Thread(target=merker.merken, args=(f"k{i}", i)) for i in range(20)]
        for t in ts:
            t.start()
        for t in ts:
            t.join()
        self.assertEqual(merker.lesen(), {f"k{i}": i for i in range(20)})

    def test_bau_prueft_alle_module(self):
        with open(os.path.join(PROJEKT, "EXE_erstellen.bat"), encoding="utf-8", errors="replace") as f:
            zeile = next(z for z in f if z.startswith("for %%m in ("))
        genannt = set(zeile.split("(", 1)[1].split(")", 1)[0].split())
        self.assertEqual({n[:-3] for n in os.listdir(PROJEKT) if n.endswith(".py")} - genannt, set())


if __name__ == "__main__":
    unittest.main()
