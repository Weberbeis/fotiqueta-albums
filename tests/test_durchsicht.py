"""Tests aus der Code-Durchsicht vom 17.12.2026: seltene, aber mögliche Fälle."""
import json
import os
import tkinter as tk
import unicodedata
import unittest

from test_umbenennen import MehrereVerbindungen, Umbenennen
import album_schreiben as asch
import album_tags as at
import merker
import nc_schnittstelle as nc
import sicherung as si
import uebertragung as ue
import verbindungen as vb


class Durchsicht(Umbenennen):
    for _n in [n for n in dir(Umbenennen) if n.startswith("test_")]:
        locals()[_n] = None

    def namen(self, s):
        return {a["name"]: (len(a["fotos"]), a["gesamt"]) for a in ue.albenliste(s)}

    def test_umlaute_vom_mac(self):
        """Ein am Mac/iPhone angelegtes Album speichert „ü“ als u + Punkte."""
        zerlegt = unicodedata.normalize("NFD", "Müller")
        i = self.bild("M/1.png", "Album/Müller")
        self.w.alben[zerlegt] = {i: "1.png"}
        s = self.stand()
        a = next(a for a in s["alben"] if at.nach_alben and unicodedata.normalize("NFC", a["name"]) == "Müller")
        self.assertEqual((a["gibt_es"], a["da"], len(a["neu"])), (True, 1, 0))       # kein zweites Album
        z = next(a for a in self.pz()["alben"] if unicodedata.normalize("NFC", a["name"]) == "Müller")
        self.assertEqual((z["da"], len(z["neu"]), z["unklar"]), (1, 0, False))
        self.um(s, a["name"], "Maier")
        self.assertIn("Maier", self.w.alben)

    def test_sonderzeichen_im_albumnamen(self):
        """Ein einziges Album mit ungewöhnlichem Namen darf nicht alles blockieren."""
        self.w.alben["A\\B"] = {1: "x.jpg"}
        self.assertIn("A\\B", self.namen(self.stand()))
        self.assertIn("A\\B", [a["name"] for a in self.pz()["alben"]])

    def test_album_verschwindet_beim_lesen(self):
        echt = nc.Nextcloud.alben
        self.addCleanup(setattr, nc.Nextcloud, "alben", echt)
        nc.Nextcloud.alben = lambda s: echt(s) + ["Gerade gelöscht"]
        self.assertNotIn("Gerade gelöscht", self.namen(self.stand()))
        self.assertNotIn("Gerade gelöscht", [a["name"] for a in self.pz()["alben"]])

    def test_strasse_und_straße(self):
        a = self.bild("S/Strasse.png")
        b = self.bild("S/Straße.png")
        self.w.alben["Wege"] = {a: "Strasse.png"}
        neu = [os.path.basename(f) for x in self.pz()["alben"] if x["name"] == "Wege" for f, _t, _i in x["neu"]]
        self.assertEqual(neu, ["Strasse.png"])                                       # nicht das andere Foto
        self.w.alben["Wege"] = {b: "Straße.png"}
        neu = [os.path.basename(f) for x in self.pz()["alben"] if x["name"] == "Wege" for f, _t, _i in x["neu"]]
        self.assertEqual(neu, ["Straße.png"])

    def test_noch_nicht_hochgeladen_aehnlicher_name(self):
        self.bild("S/Strasse.png", "Album/Wege", in_wolke=False)
        self.bild("S/Straße.png")
        a = next(a for a in self.stand()["alben"] if a["name"] == "Wege")
        self.assertEqual((len(a["neu"]), len(a["fehlt"])), (0, 1))

    def test_verbindung_bricht_nach_dem_umbenennen_ab(self):
        """Nextcloud hat umbenannt, aber die Antwort ging verloren."""
        echt = nc.Nextcloud.album_umbenennen
        self.addCleanup(setattr, nc.Nextcloud, "album_umbenennen", echt)

        def verloren(s, alt, neu):
            echt(s, alt, neu)
            raise nc.NcFehler("Der Server antwortet nicht (Zeitüberschreitung).")
        nc.Nextcloud.album_umbenennen = verloren
        erg = self.um(self.stand(), "Karin", "Karl")[3]
        self.assertEqual((erg["nextcloud"], erg["fotos"], erg["rest"]), (True, 3, 0))

    def test_kontrolle_nicht_moeglich(self):
        """Geschrieben ist geschrieben: Das darf nicht als „nichts geändert“ gemeldet werden."""
        echt = asch.lesen
        self.addCleanup(setattr, asch, "lesen", echt)

        def lesen(fotos, *a):
            if len(fotos) > 1:
                raise at.TagFehler("ExifTool wurde nicht gefunden.")
            return echt(fotos, *a)
        s = self.stand()
        asch.lesen = lesen
        erg = self.um(s, "Karin", "Karl")[3]
        self.assertEqual((erg["nextcloud"], erg["rest"], len(erg["fehler"])), (True, 3, 3))
        self.assertIn("kontroll", erg["fehler"][0][1].lower())

    def gesperrt(self, name, ab=1):
        """Die Datei „name“ ist ab dem ab-ten Öffnen zum Lesen gesperrt (Virenscanner, Abgleich)"""
        import builtins
        echt, n = builtins.open, [0]

        def oeffnen(p, modus="r", *a, **k):
            if str(p).endswith(name) and "r" in modus:
                n[0] += 1
                if n[0] >= ab:
                    raise PermissionError(13, "gesperrt")
            return echt(p, modus, *a, **k)
        builtins.open = oeffnen
        self.addCleanup(setattr, builtins, "open", echt)
        return lambda: setattr(builtins, "open", echt)

    def test_gesperrtes_protokoll_beim_zuruecknehmen(self):
        """Hinweis aus Fotiqueta: Danach stand in lauf.json nur noch „zurueckgenommen“."""
        with open(os.path.join(self.wurzel, "_Fotiqueta_Ordner.json"), "w", encoding="utf-8") as f:
            json.dump({"alben": ["Karin"]}, f)
        self.um(self.stand(), "Karin", "Karl")
        lauf = si.laeufe(self.sich)[0]
        with open(os.path.join(lauf["ordner"], "lauf.json"), encoding="utf-8") as f:
            vorher = json.load(f)
        for name, ab in (("lauf.json", 1), ("lauf.jsonl", 1), ("lauf.json", 2), ("lauf.jsonl", 2)):
            frei = self.gesperrt(name, ab)
            try:
                erg = si.zuruecknehmen(self.sich, lauf["id"])
                self.assertEqual(erg, (3, []), (name, ab))                           # wurde gar kein zweites Mal gelesen
            except si.SicherungFehler as e:
                self.assertIn("nicht lesbar", str(e))
            finally:
                frei()
            with open(os.path.join(lauf["ordner"], "lauf.json"), encoding="utf-8") as f:
                jetzt = json.load(f)
            self.assertEqual({k: v for k, v in jetzt.items() if k != "zurueckgenommen"},
                             {k: v for k, v in vorher.items() if k != "zurueckgenommen"}, (name, ab))
            if jetzt["zurueckgenommen"]:
                self.assertEqual(self.angaben()["alben"], ["Karin"])
                break
        self.assertTrue(jetzt["zurueckgenommen"])

    def test_gesperrter_neuerer_lauf_sperrt_den_aelteren(self):
        self.um(self.stand(), "Karin", "Karl")
        self.um(self.stand(), "Karl", "Konrad")
        neu, alt = si.laeufe(self.sich)
        frei = self.gesperrt(os.path.join(neu["id"], "lauf.jsonl"))
        with self.assertRaises(si.SicherungFehler):
            si.zuruecknehmen(self.sich, alt["id"])
        frei()
        self.assertIn("Album/Konrad", self.tags_von(0))

    def test_uneindeutiges_album_nicht_umbenennen(self):
        self.bild("U/1.png", "Album/A/B")
        self.bild("U/2.png", "Album/C/B")
        self.bild("U/3.png", "Album/A - B")
        self.w.alben["A - B"] = {}
        s = self.stand()
        for a in ue.albenliste(s):
            if a["name"] == "A - B":
                with self.assertRaises(at.TagFehler):
                    ue.neuer_name(s, a, "Neu")

    def test_langer_name_bleibt(self):
        """„Karin - Urlaub“ und „Paula - Urlaub“: Wird eines umbenannt, behält das andere sein Album in Nextcloud."""
        i = [self.bild("U/1.png", "Album/Karin2/Urlaub"), self.bild("U/2.png", "Album/Paula/Urlaub")]
        self.w.alben.update({"Karin2 - Urlaub": {i[0]: "x"}, "Paula - Urlaub": {i[1]: "x"}})
        self.um(self.stand(), "Karin2 - Urlaub", "Karin2 Ferien")
        n = self.namen(self.stand())
        self.assertEqual(n.get("Paula - Urlaub"), (1, 1))
        self.assertNotIn("Urlaub", n)

    def test_zwei_leere_dateien(self):
        for n in ("a.jpg", "b.jpg"):
            open(os.path.join(self.bilder, "V", n), "w").close()
        self.assertEqual(len(self.stand()["unlesbar"]), 2)


class Einstellungen(MehrereVerbindungen):
    for _n in [n for n in dir(MehrereVerbindungen) if n.startswith("test_")]:
        locals()[_n] = None

    def test_gesperrte_datei_loescht_nichts(self):
        """Virenscanner oder Abgleich sperrt die Datei kurz: Die Verbindungen dürfen nicht verloren gehen."""
        v = vb.Verbindungen()
        v.aufnehmen(None, "Zuhause", "https://a.example", "erika", "geheim-1", True)
        import builtins
        echt = builtins.open

        def gesperrt(p, modus="r", *a, **k):
            if p == merker.DATEI and "r" in modus:
                raise PermissionError(13, "gesperrt")
            return echt(p, modus, *a, **k)
        builtins.open = gesperrt
        try:
            ok = merker.merken("exiftool", "x")
        finally:
            builtins.open = echt
        self.assertFalse(ok)
        self.assertEqual(vb.Verbindungen().namen(), ["Zuhause"])

    def test_beschaedigte_datei_bleibt_erhalten(self):
        with open(merker.DATEI, "w") as f:
            f.write('{"verbindungen": [{"id": "abc"')
        merker.merken("a", 1)
        self.assertEqual(merker.lesen(), {"a": 1})
        self.assertTrue(os.path.exists(merker.DATEI + ".defekt"))


class Fenster(MehrereVerbindungen):
    for _n in [n for n in dir(MehrereVerbindungen) if n.startswith("test_")]:
        locals()[_n] = None

    def setUp(self):
        super().setUp()
        import Nextcloud_Alben as n
        try:
            self.root = tk.Tk()
        except tk.TclError:
            self.skipTest("kein Bildschirm")
        self.addCleanup(self._zu)
        merker.merken("sicherungsordner", os.path.join(os.path.dirname(merker.DATEI), "Sich"))
        self.n, self.app = n, n.App(self.root, konten=[])

    def test_6_schliessen_ohne_nachlauf(self):
        """Beim Schließen wird die wiederkehrende Abfrage abgemeldet (sonst „invalid command name …_post_holen“)"""
        abgemeldet, echt = [], self.root.after_cancel
        self.root.after_cancel = lambda i: abgemeldet.append(i) or echt(i)
        post = self.app._post_id
        self.app.schliessen()
        self.assertEqual(abgemeldet, [post])

    def test_abschlussfenster_nach_rueckgaengig(self):
        """Nach „Rückgängig machen“ ein Fenster wie in Fotiqueta: grün fertig, gelb mit Hinweis, rot wenn nicht alles ging"""
        s, gesehen = self.app.seiten["sicherungen"], []
        s.abschluss = lambda kopf, stufe, abschnitte: gesehen.append((kopf, stufe, abschnitte))
        s._zurueckgenommen((1, {"a.jpg", "b.jpg"}, [], []), "", {"alben": [("Neu", "Alt")], "angaben": 1})
        kopf, stufe, a = gesehen.pop()
        self.assertEqual((kopf, stufe), ("Rückgängig gemacht", "gruen"))
        self.assertEqual(a[0], ("punkte", [(True, "2 Fotos sind wieder wie vorher."), (True, "In Nextcloud heißt „Neu“ wieder „Alt“."),
                                           (True, "Die Ordner-Angaben von Fotiqueta in 1 Ordner sind wieder wie vorher.")]))
        self.assertTrue(a[-1][1].startswith("1 Lauf zurückgenommen."))
        s._zurueckgenommen((1, set(), [], []), "", {"alben": [("Neu", "Alt")], "angaben": 0})            # nur Nextcloud
        kopf, stufe, a = gesehen.pop()
        self.assertEqual(a[0][1][0], (False, "Fotos am PC waren nicht betroffen."))
        s._zurueckgenommen((1, {"a.jpg"}, [], ["„X“ gibt es nicht mehr."]), "", {})
        self.assertEqual(gesehen[-1][1], "gelb")
        s._zurueckgenommen((0, {"a.jpg"}, [("Nextcloud", "gesperrt")], []), "", {})
        self.assertEqual(gesehen[-1][:2], ("Nur zum Teil rückgängig gemacht", "rot"))
        s._zurueckgenommen(None, "Nicht lesbar.", {})
        self.assertEqual(gesehen[-1][:2], ("Nicht rückgängig gemacht", "rot"))
        del s.abschluss                                                                  # das echte Fenster
        self.root.after(300, lambda: (gesehen.append(self.root.rueckfrage.symbol.ampel), self.root.rueckfrage.nein.invoke()))
        s._zurueckgenommen((1, {"a.jpg"}, [], []), "", {})
        self.assertEqual(gesehen[-1], "gruen")

    def test_r2_6_nach_vorne_ohne_nachlauf(self):
        import stil as S
        f = tk.Toplevel(self.root)
        S.nach_vorne(f)
        vorher = set(self.root.tk.splitlist(self.root.tk.call("after", "info")))
        f.destroy()
        nachher = set(self.root.tk.splitlist(self.root.tk.call("after", "info")))
        self.assertEqual(len(vorher - nachher), 2)                       # beide abgemeldet

    def _zu(self):
        try:
            self.root.destroy()
        except tk.TclError:
            pass

    def warte(self, bis, sekunden=5):
        import time
        ende = time.time() + sekunden
        while time.time() < ende and not bis():
            self.root.update()
            time.sleep(0.01)
        return bis()

    def test_fehler_beim_anzeigen_legt_das_fenster_nicht_lahm(self):
        self.root.report_callback_exception = lambda *a: None
        self.app.arbeiten(self.app.seiten["system"], lambda m, s: 1, lambda erg, fehler: 1 / 0)
        self.warte(lambda: not self.app.laeuft)
        da = []
        self.app.nebenbei(lambda: 5, da.append)
        self.assertTrue(self.warte(lambda: da))

    def test_schild_bleibt_nicht_haengen(self):
        """Verbindungsprobe läuft noch, und eine andere Arbeit beginnt."""
        import threading
        frei = threading.Event()
        echt = self.n.ue.verbinden
        self.addCleanup(setattr, self.n.ue, "verbinden", echt)
        self.n.ue.verbinden = lambda *a: (frei.wait(5), "34.0.7", [])
        self.app.verbindungen.aufnehmen(None, "Z", "https://a.example", "f", "p", False)
        self.app.verbindung_proben()
        self.app.arbeiten(self.app.seiten["system"], lambda m, s: 1, lambda erg, fehler: None)
        self.warte(lambda: not self.app.laeuft)
        frei.set()
        self.assertTrue(self.warte(lambda: "34.0.7" in self.app.nc_schild.cget("text"), 2))

    def test_mausrad_wechselt_die_verbindung_nicht(self):
        for n in "AB":
            self.app.verbindungen.aufnehmen(None, n, f"https://{n}.example", "f", "", False)
        self.app.auffrischen()
        self.root.update()
        vorher = self.app.verbindungen.aktiv_id
        for ereignis in ("<Button-5>", "<Button-4>", "<MouseWheel>"):
            self.app.auswahl.event_generate(ereignis, **({"delta": -120} if "Wheel" in ereignis else {}))
            self.root.update()
        self.assertEqual(self.app.verbindungen.aktiv_id, vorher)

    def test_schliessen_wartet_auf_das_schreiben(self):
        import threading
        frei, zu = threading.Event(), []
        self.root.destroy, echt = lambda: zu.append(1), self.root.destroy
        self.app.arbeiten(self.app.seiten["system"], lambda m, s: frei.wait(5), lambda erg, fehler: None, schreibt=True)
        self.app.schliessen()
        self.app.schliessen()                                                        # ungeduldiger zweiter Klick
        self.assertEqual(zu, [])
        frei.set()
        self.assertTrue(self.warte(lambda: zu))
        self.root.destroy = echt

    def test_updates(self):
        a = self.n.aktualisierung
        self.assertEqual([a.update_meldung(v)[0] for v in (None, "", "v" + a.VERSION, "v26.11.1", "V99.1.2")], [False] * 4 + [True])
        fragen, offen = [], []
        for modul, name, ersatz in ((self.n.S, "rueckfrage", lambda *x, **k: fragen.append(x) or bool(x[3])), (a, "oeffnen", offen.append)):
            self.addCleanup(setattr, modul, name, getattr(modul, name))
            setattr(modul, name, ersatz)
        self.addCleanup(setattr, a, "neueste_version", a.neueste_version)

        def weg():
            raise OSError("kein Netz")
        for nr, f in enumerate((weg, lambda: (None, a.PROJEKT), lambda: ("v99.1.2", a.PROJEKT + "/releases/tag/v99.1.2")), 1):
            a.neueste_version = f
            self.app.nach_updates_suchen()
            self.assertTrue(self.warte(lambda: len(fragen) == nr))
        self.assertIn("nicht erreichbar", fragen[0][1])
        self.assertEqual(offen, [a.PROJEKT + "/releases/tag/v99.1.2"])

    def test_langen_text_einfuegen(self):
        """Fotiqueta hing, als eine ganze Webseite eingefügt wurde."""
        a, v = self.app.seiten["alben"], self.app.seiten["verbindungen"]
        a.feld.configure(state="normal")
        for feld, seite, kurz, grenze in ((a.feld, a, "Mein\nAlbum", 100), (v.felder[3], v, "abc-def\n", 1000)):
            for lang in (grenze + 1, 500000):
                self.root.clipboard_clear()
                self.root.clipboard_append("x" * lang)
                feld.delete(0, "end")
                feld.event_generate("<<Paste>>")
                self.assertEqual(feld.get(), "")
                self.assertIn("zu lang", seite.meldung.text.cget("text"))
            self.assertIn("500.000 Zeichen, erlaubt sind " + f"{grenze:,}".replace(",", "."), seite.meldung.text.cget("text"))
            self.root.clipboard_clear()
            self.root.clipboard_append(kurz)
            feld.event_generate("<<Paste>>")
            self.assertEqual(feld.get(), " ".join(kurz.split()))

    def test_rueckfrage_wie_fotiqueta(self):
        """Ampelsymbol, Liste ✓/–, Bilderordner gekürzt mit vollem Pfad als Hinweis"""
        S = self.n.S
        self.assertEqual(S.ordner_kurz(r"D:\NextCloud\Fotos\Urlaub\2024"), "…\\Urlaub\\2024")
        self.assertEqual(S.ordner_kurz(r"D:\Fotos"), r"D:\Fotos")

        def ansehen():
            d = self.root.rueckfrage
            self.assertEqual(d.symbol.ampel, "rot")
            texte = [w.cget("text") for w in d.winfo_children()[1].winfo_children() if isinstance(w, self.n.tk.Label)]
            self.assertIn("…\\B\\C", texte)
            d.nein.invoke()
        self.root.after(300, ansehen)
        self.assertFalse(S.rueckfrage(self.root, "Löschen?", [("ordner", ("…\\B\\C", r"X:\A\B\C")), ("punkte", [(True, "a"), (False, "b")]),
                                                             ("fehler", "weg")], "Löschen", knopf="Gefahr.TButton", stufe="rot"))

    def test_rueckfrage_passt_auf_den_bildschirm(self):
        werte = {}

        def ansehen():
            d = self.root.rueckfrage
            d.update()
            werte.update(unten=d.winfo_rooty() + d.winfo_height(), knopf=d.ja.winfo_rooty() + d.ja.winfo_height())
            d.nein.invoke()
        self.root.after(200, ansehen)
        self.assertFalse(self.n.S.rueckfrage(self.root, "Wirklich?", [("text", "Wort " * 5000), ("hinweis", "Satz " * 5000)], "Ja"))
        self.assertLessEqual(werte["unten"], self.root.winfo_screenheight())
        self.assertLessEqual(werte["knopf"], werte["unten"])

    def test_sicherungsordner_nicht_in_der_nextcloud(self):
        wurzel = os.path.join(os.path.dirname(merker.DATEI), "NextCloud")
        os.makedirs(os.path.join(wurzel, "Sicherung"))
        open(os.path.join(wurzel, ".sync_abc.db"), "w").close()
        self.addCleanup(setattr, self.n.filedialog, "askdirectory", self.n.filedialog.askdirectory)
        self.n.filedialog.askdirectory = lambda **k: os.path.join(wurzel, "Sicherung")
        self.assertIn("Nextcloud", self.app.sicherungsordner_waehlen())


if __name__ == "__main__":
    unittest.main()
