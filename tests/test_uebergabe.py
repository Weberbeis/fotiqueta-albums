"""Übergabe zwischen Fotiqueta und Fotiqueta Albums (uebergabe.py): nur Bilderordner, Ziel und Albumname, nur lokal.
GRENZE (Nutzer 19.12.2026): Fotiqueta erhält nie Zugangsdaten - jede Übergabe wird darauf geprüft."""
import ctypes
import json
import os
import shutil
import tempfile
import threading
import time
import tkinter as tk
import unittest
from types import SimpleNamespace
from unittest import mock

from basis import HIER  # noqa: F401  (legt die Suchpfade fest)
import test_umbenennen as tu
import uebergabe as ug

VERBOTEN = ("server", "benutzer", "passwort", "token", "export", "verbindung", "art", "konto")


class Grundlagen(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        alt = os.environ.get("APPDATA")
        self.addCleanup(lambda: os.environ.__setitem__("APPDATA", alt) if alt is not None else os.environ.pop("APPDATA", None))
        os.environ["APPDATA"] = os.path.join(self.tmp, "AppData")
        self.ordner = os.path.join(self.tmp, "Bilder")
        os.makedirs(self.ordner)

    def test_bauen_und_pruefen(self):
        d = ug.bauen("fotiqueta", "albums", self.ordner, "google", "Urlaub 2019")
        self.assertEqual(set(d), {"version", "von", "ordner", "zeit", "ziel", "album"})
        self.assertEqual((d["ordner"], d["ziel"], d["album"]), (self.ordner, "google", "Urlaub 2019"))

    def test_nur_erlaubte_felder(self):
        """Zugangsdaten oder sonstige Felder: abgelehnt beim Ablegen und beim Empfang"""
        gut = ug.bauen("albums", "fotiqueta", self.ordner, "editor")
        for feld in VERBOTEN:
            with self.assertRaises(ug.UebergabeFehler, msg=feld):
                ug.pruefen(gut | {feld: "x"}, "fotiqueta")
            with self.assertRaises(ug.UebergabeFehler, msg=feld):
                ug.ablegen(gut | {feld: "x"}, "fotiqueta")
            self.assertFalse(os.path.exists(ug.eingang("fotiqueta")), feld)
        # auch eine Datei, die jemand mit mehr Feldern hingelegt hat, wird verworfen
        os.makedirs(os.path.dirname(ug.eingang("fotiqueta")), exist_ok=True)
        with open(ug.eingang("fotiqueta"), "w", encoding="utf-8") as f:
            json.dump(gut | {"passwort": "geheim"}, f)
        self.assertIsNone(ug.abholen("fotiqueta"))
        self.assertFalse(os.path.exists(ug.eingang("fotiqueta")))

    def test_ungueltiges_wird_abgelehnt(self):
        gut = ug.bauen("fotiqueta", "albums", self.ordner, "zurueck")
        jetzt = time.time()
        for falsch in ({"ordner": "relativ/pfad"}, {"ordner": os.path.join(self.tmp, "fehlt")}, {"ordner": ""},
                       {"ziel": "editor"}, {"von": "albums"}, {"von": "fremd"}, {"version": 2},
                       {"zeit": jetzt - ug.GUELTIG - 1}, {"zeit": jetzt + 3600}, {"zeit": "gestern"},
                       {"album": "x" * (ug.ALBUM_HOECHSTENS + 1)}, {"album": "a\nb"}, {"album": "  "}):
            with self.assertRaises(ug.UebergabeFehler, msg=falsch):
                ug.pruefen(gut | falsch, "albums")
        with self.assertRaises(ug.UebergabeFehler):
            ug.pruefen(["kein", "dict"], "albums")

    def test_ablegen_und_abholen(self):
        d = ug.bauen("fotiqueta", "albums", self.ordner, "hin")
        p = ug.ablegen(d, "albums")
        self.assertTrue(p.endswith(os.path.join("Nextcloud-Alben", "uebergabe.json")))
        self.assertEqual(ug.abholen("albums"), d)
        self.assertIsNone(ug.abholen("albums"))                                # abgeholt = weg
        ug.ablegen(d, "albums")
        self.assertIsNone(ug.abholen("albums", jetzt=time.time() + ug.GUELTIG + 5))   # zu alt
        with open(ug.eingang("albums") + "x", "w") as f:
            f.write("kaputt")
        os.replace(ug.eingang("albums") + "x", ug.eingang("albums"))
        self.assertIsNone(ug.abholen("albums"))

    def test_befehlszeile(self):
        d = ug.argumente(["--ordner", self.ordner, "--ziel", "google"], "albums", "fotiqueta")
        self.assertEqual((d["ordner"], d["ziel"], d["von"]), (self.ordner, "google", "fotiqueta"))
        self.assertEqual(ug.argumente(ug.als_argumente(d), "albums", "fotiqueta")["ordner"], self.ordner)
        for falsch in ([], ["--ziel", "hin"], ["--ordner"], ["--ordner", self.ordner, "--server", "x"],
                       ["--ordner", self.ordner, "--ziel", "unbekannt"], ["--verknuepfungen"]):
            self.assertIsNone(ug.argumente(falsch, "albums", "fotiqueta"), falsch)

    def test_programm_finden(self):
        exe = os.path.join(self.tmp, "Fotiqueta.exe")
        open(exe, "w").close()

        class V:
            @staticmethod
            def ordner(ort):
                return os.path.join(self.tmp, ort)

            @staticmethod
            def ziel_von(lnk):
                return exe if lnk == os.path.join(self.tmp, "Desktop", "Fotiqueta.lnk") else None
        self.assertEqual(ug.programm_finden("fotiqueta", V), exe)                # nicht im Startmenü, aber am Desktop
        self.assertIsNone(ug.programm_finden("albums", V))

    def test_senden(self):
        gestartet = []
        self.assertTrue(ug.senden("albums", "fotiqueta", self.ordner, "editor", exe="C:\\F\\Fotiqueta.exe",
                                  starten=gestartet.append))
        self.assertEqual(gestartet, [["C:\\F\\Fotiqueta.exe", "--ordner", self.ordner, "--ziel", "editor"]])
        with open(ug.eingang("fotiqueta"), encoding="utf-8") as f:
            self.assertEqual(set(json.load(f)), {"version", "von", "ordner", "zeit", "ziel"})
        os.remove(ug.eingang("fotiqueta"))
        with self.assertRaises(OSError):                                         # nicht gefunden: nichts abgelegt
            ug.senden("albums", "fotiqueta", self.ordner, exe=None, starten=gestartet.append)
        self.assertFalse(os.path.exists(ug.eingang("fotiqueta")))

    @unittest.skipUnless(os.name == "nt", "benanntes Mutex nur unter Windows")
    def test_schreibsperre_zwischen_zwei_schreibern(self):
        ablauf, gewartet = [], threading.Event()
        name = f"Local\\Fotiqueta-Test-{os.getpid()}"
        frei = threading.Event()

        def anderes_programm():
            with ug.Schreibsperre(name=name):
                ablauf.append("andere schreibt")
                frei.wait(5)
                ablauf.append("andere gibt frei")                                  # noch in der Sperre
        t = threading.Thread(target=anderes_programm)
        t.start()
        time.sleep(0.2)
        threading.Timer(0.8, frei.set).start()
        with ug.Schreibsperre(warten=gewartet.set, name=name):
            ablauf.append("wir schreiben")
        t.join(5)
        self.assertTrue(gewartet.is_set())
        self.assertEqual(ablauf, ["andere schreibt", "andere gibt frei", "wir schreiben"])

    @unittest.skipUnless(os.name == "nt", "benanntes Mutex nur unter Windows")
    def test_schreibsperre_stoppen(self):
        name = f"Local\\Fotiqueta-Test-Stopp-{os.getpid()}"
        frei, gehalten = threading.Event(), threading.Event()

        def anderes_programm():
            with ug.Schreibsperre(name=name):
                gehalten.set()
                frei.wait(5)
        t = threading.Thread(target=anderes_programm)
        t.start()
        gehalten.wait(5)
        with self.assertRaises(KeyboardInterrupt):
            with ug.Schreibsperre(stopp=lambda: True, abbruch=KeyboardInterrupt, name=name):
                pass
        frei.set()
        t.join(5)

    def _nachgestellt(self, *antworten):
        """Schreibsperre mit nachgestelltem Windows auf jedem System. -> (Sperre, Aufrufe). Fragt sie öfter als erwartet,
        schlägt der Test fehl, statt endlos zu laufen."""
        rufe, rest = [], list(antworten)

        def warten(_griff, _ms):
            rufe.append("warten")
            if not rest:
                raise AssertionError("Die Sperre fragt immer weiter")
            return rest.pop(0)
        kern = SimpleNamespace(CreateMutexW=lambda *a: 77, WaitForSingleObject=warten,
                               CloseHandle=lambda g: rufe.append(f"schliessen {g.value}"),
                               ReleaseMutex=lambda g: rufe.append(f"freigeben {g.value}"))
        for p in (mock.patch.object(ctypes, "windll", SimpleNamespace(kernel32=kern), create=True),
                  mock.patch.object(ug, "os", SimpleNamespace(name="nt"))):
            p.start()
            self.addCleanup(p.stop)
        return ug.Schreibsperre(warten=lambda: rufe.append("melden")), rufe

    def test_schreibsperre_windows_fehler_beim_warten(self):
        """WAIT_FAILED kommt sofort zurück: ohne Sperre weiter wie bei CreateMutexW, nicht endlos fragen (Prüfung 31.12.2026)"""
        for fehler in (-1, 0xFFFFFFFF):              # ctypes liefert ohne restype die Zahl mit Vorzeichen
            for vorher in ((), (0x102,)):            # sofort oder erst, nachdem schon gewartet wurde
                with self.subTest(fehler=fehler, vorher=vorher):
                    sperre, rufe = self._nachgestellt(*vorher, fehler)
                    with sperre:
                        rufe.append("schreiben")
                    self.assertEqual(rufe, [*(["warten", "melden"] if vorher else []), "warten", "schliessen 77", "schreiben"])
                    self.assertIsNone(sperre.griff)  # geschlossen wird genau einmal, freigegeben nichts
                    self.doCleanups()
                    self.setUp()

    def test_schreibsperre_wartet_weiter_bei_zeitablauf(self):
        for frei in (0, 0x80):                       # frei geworden oder anderes Programm abgestürzt
            with self.subTest(frei=frei):
                sperre, rufe = self._nachgestellt(0x102, 0x102, frei)
                with sperre:
                    rufe.append("schreiben")
                self.assertEqual(rufe, ["warten", "melden", "warten", "warten", "schreiben", "freigeben 77", "schliessen 77"])
                self.doCleanups()
                self.setUp()

    @unittest.skipUnless(os.name == "nt", "echter Fehler von WaitForSingleObject nur unter Windows")
    def test_schreibsperre_echter_windows_fehler(self):
        """Ungültiger Griff: Windows selbst meldet WAIT_FAILED"""
        gefragt = []

        def stopp():                                 # am alten Stand endete die Schleife sonst nie
            gefragt.append(1)
            return len(gefragt) > 3
        with mock.patch.object(ctypes.windll.kernel32, "CreateMutexW", lambda *a: 0x7FFFFFF0):
            with ug.Schreibsperre(stopp=stopp, abbruch=AssertionError, name="Local\\Fotiqueta-Test-Fehler"):
                pass
        self.assertEqual(gefragt, [])

    def test_schreibsperre_ausserhalb_windows(self):
        with ug.Schreibsperre(name=f"Local\\Fotiqueta-Test-Leer-{os.getpid()}"):
            pass


class Fenster(tu.MehrereVerbindungen):
    for _n in [n for n in dir(tu.MehrereVerbindungen) if n.startswith("test_")]:      # die geerbten laufen schon dort
        locals()[_n] = None

    def setUp(self):
        super().setUp()
        import Nextcloud_Alben as n
        self.n = n
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        alt = os.environ.get("APPDATA")
        self.addCleanup(lambda: os.environ.__setitem__("APPDATA", alt) if alt is not None else os.environ.pop("APPDATA", None))
        os.environ["APPDATA"] = os.path.join(self.tmp, "AppData")
        self.a = os.path.join(self.tmp, "A")
        self.b = os.path.join(self.tmp, "B")
        for o in (self.a, self.b, os.path.join(self.a, "2019")):
            os.makedirs(o, exist_ok=True)
        self.gefragt = []
        self.antwort = True
        alt_frage = n.S.rueckfrage
        self.addCleanup(setattr, n.S, "rueckfrage", alt_frage)
        n.S.rueckfrage = lambda *a, **k: self.gefragt.append(a[2]) or self.antwort
        try:
            self.root = tk.Tk()
        except tk.TclError:
            self.skipTest("kein Bildschirm")
        self.addCleanup(self._zu)

    def _zu(self):
        try:
            self.app._zerstoeren()
        except (tk.TclError, AttributeError):
            try:
                self.root.destroy()
            except tk.TclError:
                pass

    def app_mit(self, start=None):
        from verbindungen import Verbindungen
        v = Verbindungen()
        self.nc, _ = v.aufnehmen(None, "Zuhause", "https://cloud.example.org", "erika", "app-passwort-123", False)
        self.nc["ordner"] = self.a
        v.speichern()
        self.app = self.n.App(self.root, konten=[], uebergabe_start=start)
        for _ in range(5):
            self.root.update()
        return self.app

    def test_ordner_einer_verbindung(self):
        app = self.app_mit(ug.bauen("fotiqueta", "albums", self.a, "zurueck"))
        self.root.after(400, lambda: None)
        t = time.time()
        while time.time() - t < 1:
            self.root.update()
        self.assertEqual((app.verbindungen.aktiv_id, app.seite), (self.nc["id"], "zurueck"))
        self.assertEqual(self.gefragt, [])

    def test_freier_ordner_mit_rueckfrage(self):
        app = self.app_mit()
        app.uebergabe_anwenden(ug.bauen("fotiqueta", "albums", self.b, "hin"))
        self.assertEqual(len(self.gefragt), 1)
        self.assertEqual((app.verbindungen.aktiv["ordner"], app.ordner.get(), app.seite), (self.b, self.b, "hin"))
        self.antwort = False                                                       # abgelehnt: nichts ändern
        c = os.path.join(self.tmp, "C")
        os.makedirs(c)
        app.uebergabe_anwenden(ug.bauen("fotiqueta", "albums", c, "hin"))
        self.assertEqual(app.verbindungen.aktiv["ordner"], self.b)

    def test_ordner_im_bereich_einer_anderen_verbindung(self):
        app = self.app_mit()
        g, _ = app.verbindungen.aufnehmen(None, "Google", os.path.join(self.tmp, "x.zip"), "", "", False, art="takeout")
        app.uebergabe_anwenden(ug.bauen("fotiqueta", "albums", os.path.join(self.a, "2019"), "google"))
        self.assertIn("„Zuhause“", self.gefragt[0][0][1])
        self.assertEqual((g["ordner"], self.nc["ordner"]), ("", self.a))

    def test_eingang_bei_offenem_fenster(self):
        app = self.app_mit()
        app.zeige("hin")
        ug.ablegen(ug.bauen("fotiqueta", "albums", self.a, "zurueck"), "albums")
        t = time.time()
        while time.time() - t < 3 and app.seite != "zurueck":
            self.root.update()
            time.sleep(0.02)
        self.assertEqual(app.seite, "zurueck")
        self.assertFalse(os.path.exists(ug.eingang("albums")))

    def test_in_fotiqueta_oeffnen_ohne_zugangsdaten(self):
        """GRENZE: Was an Fotiqueta geht, enthält nichts von der Verbindung - kein Server, Benutzer, Passwort, Name."""
        app = self.app_mit()
        exe, gestartet = os.path.join(self.tmp, "Fotiqueta.exe"), []
        alt_finden, alt_starten = ug.programm_finden, ug._starten
        self.addCleanup(setattr, ug, "programm_finden", alt_finden)
        self.addCleanup(setattr, ug, "_starten", alt_starten)
        ug.programm_finden = lambda an, v: exe
        ug._starten = gestartet.append
        app.in_fotiqueta_oeffnen()
        self.assertEqual(gestartet, [[exe, "--ordner", self.a, "--ziel", "editor"]])
        with open(ug.eingang("fotiqueta"), encoding="utf-8") as f:
            roh = f.read()
        self.assertEqual(set(json.loads(roh)), {"version", "von", "ordner", "zeit", "ziel"})
        for geheim in ("cloud.example.org", "erika", "app-passwort-123", "Zuhause", "nextcloud"):
            self.assertNotIn(geheim, roh)
            self.assertNotIn(geheim, " ".join(gestartet[0]))
        ug.programm_finden = lambda an, v: None                                      # Fotiqueta fehlt: Hinweis
        os.remove(ug.eingang("fotiqueta"))
        app.in_fotiqueta_oeffnen()
        self.assertIn("nicht gefunden", self.gefragt[-1][0][1])
        self.assertFalse(os.path.exists(ug.eingang("fotiqueta")))


if __name__ == "__main__":
    unittest.main()
