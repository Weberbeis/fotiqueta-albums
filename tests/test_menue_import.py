"""Menü mit Import- und Export-Assistent (Nutzer 22.12.2026, Import oben); Einträge, die man nie verwendet, in
„Technik & System“ ausblenden (Nutzer 21.12.2026)."""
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

    # ---- Ohne Verbindung: kein Hinweisfenster mehr, Schritt 1 des Assistenten sagt es (Nutzer 22.12.2026) -------------
    def test_ohne_verbindung_kein_fenster(self):
        app = self.app_mit(nextcloud=False)
        for schl in ("zurueck", "hin"):
            app.menue_geklickt(schl)
            self.assertEqual(app.seite, schl)
            s = app.seiten[schl]
            self.assertEqual(s.schritt, s.schritte[0])
            self.assertEqual(str(s.k_weiter_quelle.cget("state")), "disabled")
        self.assertEqual(self.gefragt, [])
        app.seiten["hin"]._einrichten("nextcloud")
        self.assertEqual((app.seite, app.seiten["verbindungen"].art.get()), ("verbindungen", "nextcloud"))

    def test_mit_verbindung_bereit(self):
        app = self.app_mit()
        app.menue_geklickt("zurueck")
        s = app.seiten["zurueck"]
        s.quelle_var.set("nextcloud")
        s._quelle_gewaehlt()
        app.auffrischen()
        self.assertEqual((self.gefragt, app.seite), ([], "zurueck"))
        self.assertEqual(str(s.k_weiter_quelle.cget("state")), "normal")

    def test_andere_seiten_ohne_hinweis(self):
        app = self.app_mit(nextcloud=False)
        for schl in ("alben", "sicherungen", "verbindungen", "system"):
            app.menue_geklickt(schl)
            self.assertEqual(app.seite, schl)
        self.assertEqual(self.gefragt, [])

    # ---- Einträge ausblenden ------------------------------------------------------------------------------------------
    def test_reihenfolge_import_oben(self):
        app = self.app_mit()
        reihe = [s or g for w, _a, s, g in app.menue._reihe if w.winfo_manager()]
        self.assertEqual(reihe[:4], ["import", "zurueck", "export", "hin"], "Nutzer 22.12.2026: Import zuerst")
        self.assertEqual(app.seite, "zurueck", "Start im Import-Assistenten")

    def test_ausblenden_und_merken(self):
        app = self.app_mit()
        sys_seite = app.seiten["system"]
        sys_seite.menue_an["hin"].set(False)
        sys_seite.menue_gewaehlt()
        self.assertFalse(self.sichtbar("hin") or self.kopf_sichtbar("export"))
        self.assertEqual(merker.lesen().get("menue_aus"), ["hin"])
        sys_seite.menue_an["zurueck"].set(False)
        sys_seite.menue_gewaehlt("zurueck")
        self.assertTrue(sys_seite.menue_an["zurueck"].get(), "der letzte Eintrag lässt sich nicht ausblenden")
        sys_seite.menue_an["hin"].set(True)
        sys_seite.menue_gewaehlt()
        reihe = [s or g for w, _a, s, g in app.menue._reihe if w.winfo_manager()]
        self.assertEqual(reihe, ["import", "zurueck", "export", "hin", "werkzeuge", "alben", "sicherungen"])

    def test_beim_start_ausgeblendet(self):
        merker.merken("menue_aus", ["zurueck", "unbekannt"])
        app = self.app_mit()
        self.assertFalse(self.sichtbar("zurueck"))
        self.assertEqual(app.menue_aus(), {"zurueck"}, "Unbekanntes wird übergangen")
        self.assertEqual(app.seite, "hin")

    def test_ausgeblendete_seite_verlassen(self):
        app = self.app_mit()
        app.menue_geklickt("hin")
        sys_seite = app.seiten["system"]
        sys_seite.menue_an["hin"].set(False)
        sys_seite.menue_gewaehlt()
        self.assertEqual(app.seite, "zurueck")


if __name__ == "__main__":
    unittest.main()
