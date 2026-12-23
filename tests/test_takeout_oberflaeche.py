"""Google Fotos (Takeout) in den gespeicherten Verbindungen und in der Oberfläche: Dienst wählen, Export angeben, „Google Fotos →
Fotos“ prüfen; „Fotos → Google Fotos“ und Umbenennen gehen nicht; nur ein Dienst je Bilderordner."""
import os
import shutil
import tempfile
import tkinter as tk

from test_takeout import Export
import test_umbenennen as tu
import merker
import seite_verbindungen as sv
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
        """Eine Verbindung zu einem Takeout-Export, wie sie frühere Versionen anlegten: Neu gibt es nur noch Nextcloud
        (Durchsicht 22.12.2026, Punkt 10), bearbeiten und speichern geht weiter."""
        s = self.app.seiten["verbindungen"]
        self.app.zeige("verbindungen")
        s.neu()
        self.root.update()
        self.assertEqual((sv.NEU, s.art.get()), (("nextcloud",), "nextcloud"))
        self.assertFalse(s.k_art.winfo_ismapped(), "ohne Auswahl keine Zeile „Dienst“")
        v, _ok = self.app.verbindungen.aufnehmen(None, "Google alt", self.export, "", "", False, art="takeout")
        s._laden(v["id"])
        self.root.update()
        self.assertEqual((s.art.get(), list(s.k_art.cget("values"))), ("takeout", [sv.T("arten", "takeout")]))
        self.assertTrue(s.k_art.winfo_ismapped())
        self.assertFalse(s.felder[2].winfo_ismapped() or s.felder[3].winfo_ismapped())   # kein Benutzer, kein Passwort
        self.assertTrue(s.export_knoepfe.winfo_ismapped())
        s.name.set("Google")
        self.assertEqual(str(s.k_speichern.cget("state")), "normal")
        s.speichern()
        self.assertTrue(self.warte(lambda: not self.app.laeuft))
        self.assertIn("Im Export: 1 Album", s.meldung.text.cget("text"))
        self.assertEqual(len(self.app.verbindungen.liste), 1)
        return self.app.verbindungen.liste[-1]

    def test_takeout_als_verbindung_geht_noch(self):
        """Früher als Verbindung eingerichtete Exporte bleiben gültig; der Import-Assistent schlägt den Pfad vor."""
        v = self.takeout_anlegen()
        self.assertEqual((v["art"], v["server"]), ("takeout", self.export))
        z = self.n.AlbenSeite(self.app.flaeche, self.app, True)
        self.assertEqual(z.pfade.get("takeout"), self.export)

    def test_import_assistent_google(self):
        """Import-Assistent mit Google-Export als Datei-Quelle - ohne Verbindung (Nutzer 22.12.2026)"""
        z = self.app.seiten["zurueck"]
        self.app.zeige("zurueck")
        self.app.ordner.set(self.bilder)
        z.pfad_setzen("takeout", self.export)
        self.assertEqual((z.art_jetzt(), z.schritt), ("takeout", "quelle"))
        self.assertEqual(str(z.k_weiter_quelle.cget("state")), "normal")
        self.assertEqual(self.app.dienst(), "Google Fotos")
        z.gehe("plan")
        z.pruefen()
        self.assertTrue(self.warte(lambda: not self.app.laeuft and z.stand))
        self.assertEqual(z.schritt, "auswahl", "nach dem Plan gleich zur Auswahl")
        alben = {a["name"]: a for a in z.stand["alben"]}
        self.assertEqual(list(alben), ["Wien"])
        self.assertEqual([f for f, _t, _i in alben["Wien"]["neu"]], [os.path.join(self.bilder, "IMG_1.png")])
        self.assertEqual(str(z.k_weiter_auswahl.cget("state")), "disabled", "noch nichts gewählt")
        z.alle_umschalten()
        self.assertEqual(str(z.k_weiter_auswahl.cget("state")), "normal")
        z.gehe("schreiben")
        self.assertIn("1 Album-Tag", z.schreiben_text.cget("text"))
        self.assertEqual(self.app.menue.schilder["zurueck"].cget("text"), "1")
        z.gehe("quelle")                                                       # zurück: der Plan bleibt
        self.assertTrue(z.stand)
        z.pfad_setzen("eigene", self.tmp)                                    # andere Quelle: Plan gilt nicht mehr
        self.assertIsNone(z.stand)

    def test_einzelne_zip_ohne_auswahlschritt(self):
        """Nutzer 22.12.2026: Wer eine ZIP-Datei wählt, hat das Album gewählt - nach dem Plan gleich zum Schreiben"""
        import zipfile
        from test_alben import PNG
        zip_datei = os.path.join(self.tmp, "Testalbum_01.zip.zip")
        with zipfile.ZipFile(zip_datei, "w") as z:
            z.writestr("iCloud Fotos/IMG_1.png", PNG)
        z = self.app.seiten["zurueck"]
        self.app.zeige("zurueck")
        self.app.ordner.set(self.bilder)
        z.pfad_setzen("icloud", zip_datei)
        self.assertTrue(z.auswahl_vorab())
        z.gehe("plan")
        z.pruefen()
        self.assertTrue(self.warte(lambda: not self.app.laeuft and z.stand))
        self.assertEqual(z.schritt, "schreiben", "„Alben auswählen“ entfällt")
        self.assertEqual([a["name"] for a in z.stand["alben"] if a["gewaehlt"]], ["Testalbum_01"])
        self.assertIn("Testalbum_01", z.schreiben_text.cget("text"))
        self.assertEqual(str(z.k_start.cget("state")), "normal")
        z.zurueck_gehen()
        self.assertEqual(z.schritt, "plan")
        z.pfad_setzen("eigene", self.tmp)                                       # Ordner voller Alben: Auswahl bleibt
        self.assertFalse(z.auswahl_vorab())

    def test_bilderordner_ohne_verbindung_gemerkt(self):
        """Durchsicht 22.12.2026, Punkt 3: Wer nur Album-ZIPs importiert, hat keine Verbindung - der Bilderordner bleibt
        trotzdem über den Neustart erhalten"""
        from tkinter import filedialog
        self.addCleanup(setattr, filedialog, "askdirectory", filedialog.askdirectory)
        filedialog.askdirectory = lambda **k: self.bilder
        self.assertEqual(self.app.verbindungen.liste, [])
        self.app.ordner_waehlen()
        self.assertEqual(merker.lesen().get("bilderordner"), os.path.normpath(self.bilder))
        nc_, _ = self.app.verbindungen.aufnehmen(None, "NC", "https://127.0.0.1:1", "e", "p", False)
        self.app.verbindung_waehlen(nc_["id"])
        anderer = os.path.join(self.tmp, "Andere Bilder")
        os.makedirs(anderer)
        filedialog.askdirectory = lambda **k: anderer
        self.app.ordner_waehlen()                                               # mit Verbindung gewählt: auch gemerkt
        self.assertEqual(merker.lesen().get("bilderordner"), os.path.normpath(anderer))
        filedialog.askdirectory = lambda **k: self.bilder
        self.app.ordner_waehlen()
        self.app.verbindungen.entfernen(nc_["id"])
        self.app.ordner.set("")
        self.app._ordner_laden()                                                # wie beim nächsten Start
        self.assertEqual(self.app.ordner.get(), os.path.normpath(self.bilder))
        shutil.rmtree(self.bilder)
        self.app._ordner_laden()
        self.assertEqual(self.app.ordner.get(), "", "ein verschwundener Ordner wird nicht angeboten")

    def zip_plan(self, dateien, name="Wien.zip"):
        import zipfile
        zip_datei = os.path.join(self.tmp, name)
        with zipfile.ZipFile(zip_datei, "w") as z:
            for n, inhalt in dateien.items():
                z.writestr(n, inhalt)
        z = self.app.seiten["zurueck"]
        self.app.zeige("zurueck")
        self.app.ordner.set(self.bilder)
        z.pfad_setzen("eigene", zip_datei)
        z.gehe("plan")
        z.pruefen()
        self.assertTrue(self.warte(lambda: not self.app.laeuft and z.stand))
        return z

    def test_zu_wenig_platz_zum_auspacken(self):
        """Punkt 4: Reicht der Platz für die Fotos aus der ZIP nicht, gibt es nur eine Mitteilung - gestartet wird nichts"""
        import sicherung as si
        import stil as S
        from test_zipalben import png
        z = self.zip_plan({"neu.png": png(7)})
        self.assertEqual(len(z._auspacken_gewaehlt()), 1)
        self.addCleanup(setattr, si, "freier_platz", si.freier_platz)
        si.freier_platz = lambda ordner: si.PLATZ_RESERVE
        gezeigt = []
        self.addCleanup(setattr, S, "rueckfrage", S.rueckfrage)
        S.rueckfrage = lambda eltern, kopf, abschnitte, ja, *a, **k: gezeigt.append((kopf, abschnitte, ja)) and False
        z.starten()
        self.assertTrue(self.warte(lambda: gezeigt))
        kopf, abschnitte, ja = gezeigt[0]
        import seite_alben as sa
        self.assertEqual((kopf, ja), (sa.A("kein_platz"), None))
        self.assertTrue(any(a[0] == "hinweis" and "frei" in a[1] for a in abschnitte))
        self.assertFalse(z.uebertraegt)
        self.assertFalse(os.path.exists(z.auspacken_ziel()))

    def test_hinweise_des_lesers_im_plan(self):
        """Was der Leser übergeht oder nicht eindeutig zuordnen kann, steht im Plan"""
        from test_zipalben import png
        z = self.zip_plan({"neu.png": png(7)})
        z.stand["hinweise"] = ["Photos-001.zip wurde übergangen."]
        z._plan_melden()
        self.assertIn("Photos-001.zip wurde übergangen.", z.meldung_text)

    def test_albums_im_kopf_kleiner_als_der_name(self):
        """Nutzer 23.12.2026 (Variante D1): „Albums“ fett im Blau des Namens, etwas kleiner als „Fotiqueta“"""
        from tkinter import font as tkfont
        import stil as S
        f = tkfont.Font(self.root, font=self.app.marke.unter.cget("font")).actual()
        self.assertEqual(f["weight"], "bold")
        self.assertIn(abs(f["size"]), (11, 12, 13, 14), "kleiner als der Name (16), je nach Schriftbreite")
        self.root.update()
        m = self.app.marke
        self.assertLessEqual(abs(m.zeile.winfo_reqwidth() - m.name_breite), 1, "Zeile so breit wie „Fotiqueta“ - steht nicht vor")
        self.assertEqual(self.app.marke.unter.cget("fg"), S.TITEL_BLAU)
        self.root.update()
        self.assertTrue(self.app.marke.symbol.winfo_ismapped(), "Fotokarten vor „Albums“")
        self.assertLess(self.app.marke.symbol.winfo_x(), self.app.marke.unter.winfo_x())

    def test_link_zur_seite_des_anbieters(self):
        """Nutzer 23.12.2026: Schritt 1 öffnet die Seite des Anbieters im Browser - nur feste https-Adressen"""
        import aktualisierung
        import seite_alben as sa
        geoeffnet = []
        self.addCleanup(setattr, aktualisierung, "oeffnen", aktualisierung.oeffnen)
        aktualisierung.oeffnen = geoeffnet.append
        z = self.app.seiten["zurueck"]
        self.app.zeige("zurueck")
        for art, adresse in sa.WEBSEITEN.items():
            z.quelle_var.set(art)
            z._quelle_gewaehlt()
            self.root.update()
            self.assertTrue(z.browser_link.winfo_ismapped(), art)
            self.assertIn(adresse, z.browser_link.cget("text"))
            self.assertIn("Strg+A" if art in ("onedrive", "icloud") else "ZIP", z.quelle_info_text)
            z._im_browser()
        self.assertEqual(geoeffnet, ["https://" + a for a in sa.WEBSEITEN.values()])
        z.quelle_var.set("eigene")
        z._quelle_gewaehlt()
        self.root.update()
        self.assertFalse(z.browser_link.winfo_ismapped())

    def test_kein_rufzeichen_ohne_verbindung(self):
        """Nutzer 23.12.2026: Ohne Verbindung steht bei „Verbindungen“ kein gelbes „!“ - nur, wenn einer vorhandenen etwas fehlt"""
        self.assertEqual(self.app.verbindungen.liste, [])
        self.app._schilder()
        self.assertEqual(self.app.menue.schilder["verbindungen"].cget("text"), "")
        nc_, _ = self.app.verbindungen.aufnehmen(None, "NC", "https://127.0.0.1:1", "e", "", False)    # ohne Passwort
        self.app.verbindung_waehlen(nc_["id"])
        self.app._schilder()
        self.assertEqual(self.app.menue.schilder["verbindungen"].cget("text"), "!")

    def test_anleitung_zur_quelle_und_kleines_fenster(self):
        """Durchsicht 23.12.2026: Der Link in Schritt 1 öffnet den Teil der Anleitung zur Quelle; ohne Platz für den Kasten
        zeigt „So geht es …“ die Schritte in einem Fenster; der Satz zum Hochladen nennt nie die Import-Quelle"""
        import aktualisierung
        import seite_alben as sa
        import stil as S
        geoeffnet, gezeigt = [], []
        self.addCleanup(setattr, aktualisierung, "oeffnen", aktualisierung.oeffnen)
        self.addCleanup(setattr, aktualisierung, "dokument", aktualisierung.dokument)
        aktualisierung.oeffnen, aktualisierung.dokument = geoeffnet.append, lambda name: name
        z = self.app.seiten["zurueck"]
        self.app.zeige("zurueck")
        self.app.ordner.set(self.bilder)
        for art in sa.IMPORT_QUELLEN:
            z.quelle_var.set(art)
            z._quelle_gewaehlt()
            z._anleitung()
        self.assertEqual(geoeffnet, ["04_Nextcloud.pdf", "05_Google_Fotos.pdf", "06_OneDrive.pdf", "07_iCloud.pdf",
                                     "08_Eigene_Alben.pdf"])
        self.app.seiten["hin"]._anleitung()
        self.assertEqual(geoeffnet[-1], "09_Export-Assistent.pdf")
        z.quelle_var.set("icloud")
        z._quelle_gewaehlt()
        self.assertEqual(z._nachher_satz(self.bilder), sa.T("frage", "fotiqueta_kurz"))
        open(os.path.join(self.bilder, ".sync_abc.db"), "w").close()                # Bilderordner im Nextcloud-Abgleich
        self.assertIn("Nextcloud", z._nachher_satz(self.bilder))
        self.assertNotIn("iCloud", z._nachher_satz(self.bilder))
        self.addCleanup(setattr, S, "rueckfrage", S.rueckfrage)
        S.rueckfrage = lambda eltern, kopf, abschnitte, ja, *a, **k: gezeigt.append((kopf, abschnitte, ja))
        z._info_fenster()
        kopf, abschnitte, ja = gezeigt[0]
        self.assertEqual((kopf, ja), (z.quelle_info_text.split("\n")[0], None))
        self.assertTrue(any("Strg+A" in t for _a, t in abschnitte))
        self.root.geometry("1000x600")
        self.assertTrue(self.warte(lambda: z.info_link.winfo_ismapped(), 3), "kleines Fenster: Link „So geht es …“")
        # Großes Fenster: Der Link verschwindet, sobald der Kasten Platz hat. Wie groß das Fenster wirklich wird, hängt vom
        # Bildschirm ab (Windows begrenzt es darauf, der Testrechner von GitHub hat 1024 x 768) - geprüft wird deshalb,
        # dass Link und Platz zusammenpassen, nicht eine feste Fenstergröße.
        self.root.geometry("1400x1000")

        def passt():
            eng = not z.info_kasten.winfo_ismapped() or z.info_kasten.winfo_height() < S.px(58)
            return bool(z.info_link.winfo_ismapped()) == eng
        self.warte(lambda: False, 0.5)
        self.assertTrue(self.warte(passt, 3), "Link „So geht es …“ genau dann, wenn der Kasten keinen Platz hat")
        hoehe = z.info_kasten.winfo_height                    # und die Entscheidung selbst, ohne echtes Fenster
        self.addCleanup(setattr, z.info_kasten, "winfo_height", hoehe)
        z.info_kasten.winfo_ismapped = lambda: True
        z.info_kasten.winfo_height = lambda: S.px(200)
        z._info_platz()
        self.assertFalse(z.info_link.winfo_manager(), "Platz genug: kein Link")
        z.info_kasten.winfo_height = lambda: S.px(20)
        z._info_platz()
        self.assertEqual(z.info_link.winfo_manager(), "pack", "kein Platz: Link")
        del z.info_kasten.winfo_ismapped

    def test_schild_nennt_die_verbindung(self):
        """Nutzer 22.12.2026 (Bildschirmfoto „iCloud 34.0.6 verbunden“): Das Schild im Kopf gehört zur Verbindung, nicht
        zur Quelle, die im Import-Assistenten gewählt ist"""
        nc_, _ = self.app.verbindungen.aufnehmen(None, "NC", "https://127.0.0.1:1", "e", "p", False)
        self.app.verbindung_waehlen(nc_["id"])
        z = self.app.seiten["zurueck"]
        self.app.zeige("zurueck")
        z.quelle_var.set("icloud")
        z._quelle_gewaehlt()
        self.assertEqual(self.app.dienst(), "iCloud")
        self.app.verbunden("34.0.6")
        self.assertEqual(self.app.nc_schild.cget("text"), "● Nextcloud 34.0.6 verbunden")

    def test_schritt_1_sagt_was_fehlt(self):
        """Solange „Weiter“ grau ist, steht unten der Grund - nicht „Weiter mit ‚Plan erstellen‘“"""
        import seite_alben as sa
        z = self.app.seiten["zurueck"]
        self.app.zeige("zurueck")
        self.app.ordner.set(self.bilder)
        z.quelle_var.set("takeout")
        z._quelle_gewaehlt()
        self.root.update()
        self.assertEqual(str(z.k_weiter_quelle.cget("state")), "disabled")
        self.assertEqual((z.meldung_text, z.meldung_art), (sa.A("fehlt", "datei"), "hinweis"))
        z.pfad_setzen("takeout", self.export)
        self.root.update()
        self.assertEqual(str(z.k_weiter_quelle.cget("state")), "normal")
        self.assertEqual((z.meldung_text, z.meldung_art), (sa.T("info"), "info"))
        z.quelle_var.set("nextcloud")
        z._quelle_gewaehlt()
        self.assertEqual(z.meldung_text, sa.A("fehlt", "verbindung"))
        self.app.ordner.set("")
        z.auffrischen()
        self.root.update()
        self.assertEqual(z.meldung_text, sa.A("kein_ordner"))
        self.assertFalse(z.ordner_zeile.winfo_ismapped(), "derselbe Satz nicht zweimal")
        self.app.ordner.set(self.bilder)
        z.quelle_var.set("takeout")
        z._quelle_gewaehlt()
        z.veraltet("Ordner gewählt.")                                           # Grund davor bleibt, dahinter stimmt es
        z.pfad_setzen("takeout", "")
        z.auffrischen()
        self.assertEqual(z.meldung_text, "Ordner gewählt. " + sa.A("fehlt", "datei"))

    def test_export_waehlt_nextcloud(self):
        nc_, _ = self.app.verbindungen.aufnehmen(None, "NC", "https://127.0.0.1:1", "e", "p", False)
        g, _ = self.app.verbindungen.aufnehmen(None, "Google", self.export, "", "", False, art="takeout")
        self.app.verbindung_waehlen(g["id"])
        self.app.zeige("hin")
        self.assertEqual((self.app.verbindungen.aktiv_id, self.app.seite), (nc_["id"], "hin"))
        hin = self.app.seiten["hin"]
        self.assertEqual(hin.verb_auswahl["nextcloud"].get(), "NC")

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
