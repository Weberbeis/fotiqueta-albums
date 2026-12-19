"""Google Fotos (Takeout) in den gespeicherten Verbindungen und in der Oberfläche: Dienst wählen, Export angeben, „Google Fotos →
Fotos“ prüfen; „Fotos → Google Fotos“ und Umbenennen gehen nicht; nur ein Dienst je Bilderordner."""
import os
import shutil
import tempfile
import tkinter as tk

from test_takeout import Export
import test_umbenennen as tu
import merker
import verbindungen as vb


class Gespeichert(tu.MehrereVerbindungen):
    for _n in [n for n in dir(tu.MehrereVerbindungen) if n.startswith("test_")]:      # die geerbten laufen schon dort
        locals()[_n] = None

    def test_art_wird_gemerkt(self):
        v = vb.Verbindungen()
        n, _ = v.aufnehmen(None, "Zuhause", "https://a.example", "erika", "geheim", True)
        t, ok = v.aufnehmen(None, "Google", r"C:\Downloads\takeout.zip", "", "soll-nicht", True, art="takeout")
        self.assertTrue(ok)
        self.assertEqual((n["art"], t["art"], t["merken"]), ("nextcloud", "takeout", False))
        self.assertNotIn(f"{vb.tresor.ZIEL}/{t['id']}", self.schrank)                # Takeout: nichts im Tresor
        self.assertEqual(v.passwort(t["id"]), "")
        self.assertTrue(v.bereit(t["id"]) and v.bereit(n["id"]))
        neu = vb.Verbindungen()
        self.assertEqual([x["art"] for x in neu.liste], ["nextcloud", "takeout"])

    def test_alte_verbindungen_sind_nextcloud(self):
        merker.merken("verbindungen", [{"id": "abc", "name": "Alt", "server": "https://a.example", "benutzer": "e", "ordner": "",
                                        "merken": False}])
        self.assertEqual(vb.Verbindungen().liste[0]["art"], "nextcloud")

    def test_doppelt_nur_bei_gleicher_art(self):
        v = vb.Verbindungen()
        v.aufnehmen(None, "Export", os.path.join("x", "Takeout"), "", "", False, art="takeout")
        self.assertIsNotNone(v.doppelt(os.path.join("x", ".", "Takeout"), "", art="takeout"))
        self.assertIsNone(v.doppelt(os.path.join("x", "Takeout"), ""))                  # Nextcloud mit dieser „Adresse“

    def test_ein_dienst_je_ordner(self):
        v = vb.Verbindungen()
        a, _ = v.aufnehmen(None, "Nextcloud", "https://a.example", "e", "p", False)
        b, _ = v.aufnehmen(None, "Google", "/t", "", "", False, art="takeout")
        a["ordner"] = os.path.join(os.sep, "Bilder", "Familie")
        self.assertEqual(v.ordner_belegt(os.path.join(os.sep, "Bilder", "Familie"), b["id"]), a)
        self.assertEqual(v.ordner_belegt(os.path.join(os.sep, "Bilder", "Familie", "2019"), b["id"]), a)      # darin
        self.assertEqual(v.ordner_belegt(os.path.join(os.sep, "Bilder"), b["id"]), a)                        # darüber
        self.assertIsNone(v.ordner_belegt(os.path.join(os.sep, "Bilder", "Familie 2"), b["id"]))             # nur ähnlich
        self.assertIsNone(v.ordner_belegt(os.path.join(os.sep, "Bilder", "Familie"), a["id"]))               # die eigene


class Fenster(tu.MehrereVerbindungen):
    for _n in [n for n in dir(tu.MehrereVerbindungen) if n.startswith("test_")]:
        locals()[_n] = None

    def setUp(self):
        super().setUp()
        import Nextcloud_Alben as n
        try:
            self.root = tk.Tk()
        except tk.TclError:
            self.skipTest("kein Bildschirm")
        self.addCleanup(self._zu)
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        merker.merken("sicherungsordner", os.path.join(self.tmp, "Sicherung"))
        self.export = os.path.join(self.tmp, "Export")
        e = Export(self.export)
        from test_alben import PNG
        e.foto("Fotos von 2019", "IMG_1.png", PNG)
        e.foto("Wien", "IMG_1.png", PNG)
        e.album("Wien", "Wien", datei="Metadaten.json")
        self.bilder = os.path.join(self.tmp, "Bilder")
        os.makedirs(self.bilder)
        with open(os.path.join(self.bilder, "IMG_1.png"), "wb") as f:
            f.write(PNG)
        self.n, self.app = n, n.App(self.root, konten=[])

    def _zu(self):
        try:
            self.app._zerstoeren()                                                  # meldet die Abfrage ab, dann zu
        except (tk.TclError, AttributeError):
            try:
                self.root.destroy()
            except tk.TclError:
                pass

    def warte(self, bis, sekunden=10):
        import time
        ende = time.time() + sekunden
        while time.time() < ende and not bis():
            self.root.update()
            time.sleep(0.01)
        return bis()

    def takeout_anlegen(self):
        s = self.app.seiten["verbindungen"]
        self.app.zeige("verbindungen")
        s.neu()
        s.k_art.current(1)
        s.k_art.event_generate("<<ComboboxSelected>>")
        self.root.update()
        self.assertEqual(s.art.get(), "takeout")
        self.assertFalse(s.felder[2].winfo_ismapped() or s.felder[3].winfo_ismapped())   # kein Benutzer, kein Passwort
        self.assertTrue(s.export_knoepfe.winfo_ismapped())
        s.name.set("Google")
        s.server.set(self.export)
        self.assertEqual(str(s.k_speichern.cget("state")), "normal")
        s.speichern()
        self.assertTrue(self.warte(lambda: not self.app.laeuft))
        self.assertIn("Im Export: 1 Album", s.meldung.text.cget("text"))
        return self.app.verbindungen.liste[-1]

    def test_takeout_anlegen_und_pruefen(self):
        v = self.takeout_anlegen()
        self.assertEqual((v["art"], v["server"]), ("takeout", self.export))
        self.app.verbindung_waehlen(v["id"])
        self.app.verbindungen.aktiv["ordner"] = self.bilder
        self.app.verbindung_geaendert()
        self.root.update()
        # Google hat einen festen Eintrag; die beiden anderen bleiben bei Nextcloud
        self.assertEqual(self.app.menue.teile["google"][2].cget("text"), "Google → Fotos")
        self.assertEqual(self.app.menue.teile["zurueck"][2].cget("text"), "Nextcloud → Fotos")
        self.assertEqual(self.app.menue.teile["hin"][2].cget("text"), "Fotos → Nextcloud")
        self.assertTrue(self.warte(lambda: "Takeout" in self.app.nc_schild.cget("text")))

        hin = self.app.seiten["hin"]
        self.assertEqual(str(hin.k_pruefen.cget("state")), "disabled")
        self.assertIn("nur", hin.meldung_text)
        self.assertEqual(hin.kopf.titel.cget("text"), "Fotos → Google Fotos")

        um = self.app.seiten["alben"]
        um.veraltet("Verbindung gewechselt.")                                         # darf den Hinweis nicht überschreiben
        self.assertEqual(str(um.k_lesen.cget("state")), "disabled")
        self.assertIn("nur gelesen", um.meldung.text.cget("text"))
        self.assertEqual(um.karte.titel.cget("text"), "Alben in Fotos und Google Fotos")

        z = self.app.seiten["zurueck"]
        self.assertEqual(z.kopf.titel.cget("text"), "Google Fotos → Fotos")
        z.pruefen()
        self.assertTrue(self.warte(lambda: not self.app.laeuft and z.stand))
        alben = {a["name"]: a for a in z.stand["alben"]}
        self.assertEqual(list(alben), ["Wien"])
        self.assertEqual([f for f, _t, _i in alben["Wien"]["neu"]], [os.path.join(self.bilder, "IMG_1.png")])

        # zurück zu Nextcloud: Titel und Knöpfe wie vorher
        a, _ = self.app.verbindungen.aufnehmen(None, "NC", "https://127.0.0.1:1", "e", "p", False)     # nicht erreichbar
        self.app.verbindung_waehlen(a["id"])
        self.root.update()
        self.assertEqual(self.app.menue.teile["hin"][2].cget("text"), "Fotos → Nextcloud")
        self.assertNotIn("Google", hin.meldung_text)

    def test_menue_google_ohne_verbindung(self):
        """„Google → Fotos“ ohne Google-Verbindung: Einrichtung mit vorgewähltem Dienst, danach gleich die Google-Seite."""
        nc_, _ = self.app.verbindungen.aufnehmen(None, "NC", "https://127.0.0.1:1", "e", "p", False)
        self.app.verbindung_waehlen(nc_["id"])
        self.app.zeige("google")
        s = self.app.seiten["verbindungen"]
        self.assertEqual((self.app.seite, s.art.get(), s.kennung), ("verbindungen", "takeout", None))
        self.assertEqual(self.app.menue.aktiv, "verbindungen")
        s.server.set(self.export)
        s.speichern()
        self.assertTrue(self.warte(lambda: not self.app.laeuft and self.app.seite == "zurueck"))
        self.assertEqual((self.app.art(), self.app.menue.aktiv), ("takeout", "google"))

    def test_menue_wechselt_die_verbindung(self):
        nc_, _ = self.app.verbindungen.aufnehmen(None, "NC", "https://127.0.0.1:1", "e", "p", False)
        g, _ = self.app.verbindungen.aufnehmen(None, "Google", self.export, "", "", False, art="takeout")
        self.app.verbindung_waehlen(nc_["id"])
        self.app.zeige("zurueck")
        self.assertEqual(self.app.menue.aktiv, "zurueck")
        self.app.zeige("google")                                                   # -> Google-Verbindung
        self.assertEqual((self.app.verbindungen.aktiv_id, self.app.seite, self.app.menue.aktiv), (g["id"], "zurueck", "google"))
        self.app.zeige("hin")                                                      # -> zurück zur letzten Nextcloud
        self.assertEqual((self.app.verbindungen.aktiv_id, self.app.seite, self.app.menue.aktiv), (nc_["id"], "hin", "hin"))
        # oben in der Liste Google gewählt, während „Fotos → Nextcloud“ offen ist: die Google-Seite kommt
        self.app.auswahl.set("Google")
        self.app._aus_liste()
        self.assertEqual((self.app.seite, self.app.menue.aktiv), ("zurueck", "google"))
        # Zahl der neuen Fotos am Eintrag „Google → Fotos“, nicht an „Nextcloud → Fotos“
        self.app.verbindungen.aktiv["ordner"] = self.bilder
        self.app._ordner_laden()
        z = self.app.seiten["zurueck"]
        z.pruefen()
        self.assertTrue(self.warte(lambda: not self.app.laeuft and z.stand))
        self.assertEqual(self.app.menue.schilder["google"].cget("text"), "1")
        self.assertFalse(self.app.menue.schilder["zurueck"].winfo_ismapped())

    def test_kein_platzhalter_bleibt_stehen(self):
        """Jeder Text mit {dienst} bekommt den Namen, bei Nextcloud wie bei Google - auf allen Seiten und in den Spalten."""
        def texte(w):
            try:
                yield str(w.cget("text"))
            except tk.TclError:
                pass
            if w.winfo_class() == "Treeview":
                for spalte in ("#0", *w.cget("columns")):
                    yield str(w.heading(spalte, "text"))
            for kind in w.winfo_children():
                yield from texte(kind)
        b, _ = self.app.verbindungen.aufnehmen(None, "Google", self.export, "", "", False, art="takeout")
        a, _ = self.app.verbindungen.aufnehmen(None, "NC", "https://127.0.0.1:1", "e", "p", False)
        for v in (a, b):
            self.app.verbindung_waehlen(v["id"])
            for seite in ("hin", "zurueck", "alben", "sicherungen", "verbindungen", "system"):
                self.app.zeige(seite)
                self.root.update()
            self.app.seiten["zurueck"]._plan_melden() if self.app.seiten["zurueck"].stand else None
            gefunden = [t for t in texte(self.root) if "{" in t and "}" in t]
            self.assertEqual(gefunden, [], v["art"])

    def test_ein_dienst_je_ordner_beim_waehlen(self):
        a, _ = self.app.verbindungen.aufnehmen(None, "A", "https://127.0.0.1:1", "e", "p", False)
        a["ordner"] = self.bilder
        b, _ = self.app.verbindungen.aufnehmen(None, "B", self.export, "", "", False, art="takeout")
        self.app.verbindung_waehlen(b["id"])
        gefragt = []
        alt_dialog, alt_frage = self.n.filedialog.askdirectory, self.n.S.rueckfrage
        self.addCleanup(setattr, self.n.filedialog, "askdirectory", alt_dialog)
        self.addCleanup(setattr, self.n.S, "rueckfrage", alt_frage)
        self.n.filedialog.askdirectory = lambda **k: self.bilder
        self.n.S.rueckfrage = lambda *a, **k: gefragt.append(a[2][0][1])
        self.app.ordner_waehlen()
        self.assertEqual(self.app.verbindungen.aktiv["ordner"], "")
        self.assertIn("„A“", gefragt[0])

    def test_sicherungen_uebersetzt(self):
        import seite_sicherungen as ss
        import sprache
        alt = sprache.SPRACHE
        self.addCleanup(setattr, sprache, "SPRACHE", alt)
        sprache.SPRACHE = "en"
        self.assertEqual(ss.vorgang_text({"vorgang": "Google Fotos → Fotos"}), "Google Photos → Photos")
        self.assertEqual(ss.vorgang_text({"vorgang": "Nextcloud → Fotos"}), "Nextcloud → Photos")
