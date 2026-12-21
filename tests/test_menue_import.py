"""Nutzer 21.12.2026: Hinweis, wenn für einen Abgleich-Eintrag noch keine Verbindung eingerichtet ist, und Import-Einträge,
die man nie verwendet, in „Technik & System“ aus dem Menü ausblenden."""
import os
import shutil
import tempfile
import tkinter as tk
import unittest

import merker
import test_umbenennen as tu


class Menue(tu.MehrereVerbindungen):
    for _n in [n for n in dir(tu.MehrereVerbindungen) if n.startswith("test_")]:      # die geerbten laufen schon dort
        locals()[_n] = None

    def setUp(self):
        super().setUp()
        import Nextcloud_Alben as n
        self.n = n
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.a = os.path.join(self.tmp, "A")
        os.makedirs(self.a)
        self.gefragt, self.antwort = [], False
        alt_frage = n.S.rueckfrage
        self.addCleanup(setattr, n.S, "rueckfrage", alt_frage)
        n.S.rueckfrage = lambda *a, **k: self.gefragt.append((a[1], a[2], a[3])) or self.antwort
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

    def app_mit(self, nextcloud=True):
        from verbindungen import Verbindungen
        v = Verbindungen()
        if nextcloud:
            self.nc, _ = v.aufnehmen(None, "Zuhause", "https://cloud.example.org", "erika", "app-passwort-123", False)
            self.nc["ordner"] = self.a
            v.speichern()
        self.app = self.n.App(self.root, konten=[])
        for _ in range(5):
            self.root.update()
        return self.app

    def sichtbar(self, schl):
        z = self.app.menue.teile[schl][0]
        return bool(z.winfo_manager())

    def kopf_sichtbar(self, gruppe):
        return any(w.winfo_manager() for w, _a, s, g in self.app.menue._reihe if s is None and g == gruppe)

    # ---- Hinweis ohne Verbindung --------------------------------------------------------------------------------------
    def test_google_ohne_verbindung_fragt_erst(self):
        app = self.app_mit()
        app.menue_geklickt("hin")
        seite = app.seite
        app.menue_geklickt("google")
        self.assertEqual(len(self.gefragt), 1)
        kopf, abschnitte, ja = self.gefragt[0]
        self.assertIn("Google → Fotos", abschnitte[0][1])
        self.assertIn("takeout.google.com", abschnitte[1][1])
        self.assertEqual([a for a, _ in abschnitte], ["text", "klein"], "ein Satz, Nebensächliches klein")
        self.assertEqual(app.seite, seite, "Abbrechen: Seite bleibt")
        self.antwort = True
        app.menue_geklickt("google")
        self.assertEqual(app.seite, "verbindungen")
        self.assertEqual(app.seiten["verbindungen"].art.get(), "takeout")

    def test_nextcloud_ohne_verbindung_fragt_erst(self):
        app = self.app_mit(nextcloud=False)
        for schl in ("hin", "zurueck"):
            self.gefragt.clear()
            app.menue_geklickt(schl)
            self.assertEqual(len(self.gefragt), 1, schl)
            self.assertIn("App-Passwort", self.gefragt[0][1][1][1])

    def test_mit_verbindung_kein_hinweis(self):
        app = self.app_mit()
        app.menue_geklickt("zurueck")
        self.assertEqual((self.gefragt, app.seite), ([], "zurueck"))

    def test_andere_seiten_ohne_hinweis(self):
        app = self.app_mit(nextcloud=False)
        for schl in ("alben", "sicherungen", "verbindungen", "system"):
            app.menue_geklickt(schl)
            self.assertEqual(app.seite, schl)
        self.assertEqual(self.gefragt, [])

    # ---- Import-Einträge ausblenden -----------------------------------------------------------------------------------
    def test_ausblenden_und_merken(self):
        app = self.app_mit()
        self.assertTrue(all(self.sichtbar(s) for s in ("hin", "zurueck", "google")))
        sys_seite = app.seiten["system"]
        sys_seite.menue_an["google"].set(False)
        sys_seite.menue_gewaehlt()
        self.assertFalse(self.sichtbar("google"))
        self.assertTrue(self.sichtbar("zurueck") and self.kopf_sichtbar("import"))
        self.assertEqual(merker.lesen().get("menue_aus"), ["google"])
        sys_seite.menue_an["zurueck"].set(False)
        sys_seite.menue_gewaehlt()
        self.assertFalse(self.sichtbar("zurueck") or self.kopf_sichtbar("import"), "keine Import-Einträge: keine Überschrift")
        self.assertTrue(self.sichtbar("hin") and self.kopf_sichtbar("export") and self.sichtbar("alben"))
        reihe = [s or g for w, _a, s, g in app.menue._reihe if w.winfo_manager()]
        self.assertEqual(reihe, ["export", "hin", "werkzeuge", "alben", "sicherungen"])
        sys_seite.menue_an["google"].set(True)
        sys_seite.menue_gewaehlt()
        reihe = [s or g for w, _a, s, g in app.menue._reihe if w.winfo_manager()]
        self.assertEqual(reihe, ["export", "hin", "import", "google", "werkzeuge", "alben", "sicherungen"],
                         "Reihenfolge bleibt beim Wiedereinblenden")

    def test_beim_start_ausgeblendet(self):
        merker.merken("menue_aus", ["zurueck", "google", "unbekannt"])
        app = self.app_mit()
        self.assertFalse(self.sichtbar("zurueck") or self.sichtbar("google"))
        self.assertEqual(app.menue_aus(), {"zurueck", "google"}, "nur Import-Einträge lassen sich ausblenden")
        self.assertFalse(app.seiten["system"].menue_an["google"].get())

    def test_ausgeblendete_seite_verlassen(self):
        app = self.app_mit()
        app.menue_geklickt("zurueck")
        sys_seite = app.seiten["system"]
        sys_seite.menue_an["zurueck"].set(False)
        app.menue_geklickt("zurueck")
        sys_seite.menue_gewaehlt()
        self.assertEqual(app.seite, "hin")


if __name__ == "__main__":
    unittest.main()
