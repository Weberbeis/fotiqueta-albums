"""Tests für den Google-Takeout-Leser (takeout.py) mit nachgebauten Exporten. Der Aufbau folgt dem, was über echte Exporte
bekannt ist; sobald ein echter Export vorliegt, gehört ein Ausschnitt davon (ohne Bilder) als weiterer Test hierher."""
import base64
import json
import os
import shutil
import tempfile
import unittest
import zipfile

from basis import HIER  # noqa: F401  (legt die Suchpfade fest)
import dienst_basis as db
import takeout as to


def zeit(ts):
    return {"timestamp": str(ts), "formatted": "egal"}


class Export:
    """Baut einen Takeout-Export in einem Ordner."""

    def __init__(self, wurzel, sprache="Google Fotos"):
        self.basis = os.path.join(wurzel, "Takeout", sprache)

    def foto(self, ordner, name, inhalt, json_name=None, titel=None, ts=1557583402, json_ja=True):
        p = os.path.join(self.basis, ordner, name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(inhalt)
        if json_ja:
            with open(os.path.join(self.basis, ordner, json_name or f"{name}.supplemental-metadata.json"), "w",
                      encoding="utf-8") as f:
                json.dump({"title": titel or name, "photoTakenTime": zeit(ts)}, f)
        return p

    def album(self, ordner, titel, datei="metadata.json"):
        os.makedirs(os.path.join(self.basis, ordner), exist_ok=True)
        with open(os.path.join(self.basis, ordner, datei), "w", encoding="utf-8") as f:
            json.dump({"title": titel, "description": "", "access": "protected"}, f)


class Hilfen(unittest.TestCase):
    def test_json_namen(self):
        self.assertEqual(to._json_schluessel("a.jpg.supplemental-metadata.json"), ("a.jpg", ""))
        self.assertEqual(to._json_schluessel("a.jpg.supplemental-metadata(1).json"), ("a.jpg", "(1)"))
        self.assertEqual(to._json_schluessel("a.jpg.supplemental-meta.json"), ("a.jpg", ""))
        self.assertEqual(to._json_schluessel("a.jpg(2).json"), ("a.jpg", "(2)"))
        self.assertEqual(to._json_schluessel("a.json"), ("a", ""))
        self.assertEqual(to._teile_name("IMG(1).jpg"), ("IMG.jpg", "(1)"))

    def test_bearbeitet(self):
        namen = {"a.jpg": 1, "a-edited.jpg": 1, "b.jpg": 1, "b-bearbeitet.jpg": 1, "c(1).jpg": 1, "c-edited(1).jpg": 1,
                 "c-edit(1).jpg": 1}
        self.assertEqual(to._original_von("a-edited.jpg", namen), "a.jpg")
        self.assertEqual(to._original_von("b-bearbeitet.jpg", namen), "b.jpg")
        self.assertEqual(to._original_von("c-edited(1).jpg", namen), "c(1).jpg")
        self.assertIsNone(to._original_von("c-edit(1).jpg", namen))                # gekürzt nur an der Längengrenze
        self.assertIsNone(to._original_von("a.jpg", namen))
        self.assertIsNone(to._original_von("x-y.jpg", namen))

    def test_zeit(self):
        self.assertTrue(to.zeit_passt("2019:05:11 16:03:22", 1557583402))        # Wien = UTC + 2 h
        self.assertTrue(to.zeit_passt("2019:05:11 14:03:22", 1557583402))
        self.assertFalse(to.zeit_passt("2019:05:11 14:04:22", 1557583402))
        self.assertFalse(to.zeit_passt("2019:05:12 14:03:22", 1557583402))
        self.assertFalse(to.zeit_passt(None, 1557583402))
        self.assertFalse(to.zeit_passt("0000:00:00 00:00:00", 0))


class Lesen(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.quelle = os.path.join(self.tmp, "Export")
        self.speicher = os.path.join(self.tmp, "gemerkt.json")
        self.e = Export(self.quelle)
        e = self.e
        # Jahresordner mit allen Fotos, Albumordner mit Kopien
        for o in ("Photos from 2019", "Wien 2019"):
            e.foto(o, "IMG_1.jpg", b"eins")
            e.foto(o, "IMG_2.jpg", b"zwei", ts=1557583500)
        e.album("Wien 2019", "Wien 2019")
        e.foto("Photos from 2019", "IMG_3.jpg", b"drei")
        # Album, dessen Ordnername gekürzt/verändert ist: der Titel kommt aus metadata.json
        e.album("Urlaub_ Kärnten", "Urlaub: Kärnten")
        e.foto("Urlaub_ Kärnten", "IMG_1.jpg", b"eins")
        # Foto nur im Album, alter JSON-Name, gekürzter Dateiname
        lang = "Screenshot_20190511-140322_Ein sehr langer App Name.jpg"
        e.foto("Urlaub_ Kärnten", lang[:47] + ".jpg", b"lang", json_name=lang[:40] + ".json", titel=lang)
        # bearbeitete Fassung im Album zählt als dasselbe Foto
        e.foto("Urlaub_ Kärnten", "IMG_2.jpg", b"zwei", ts=1557583500)
        e.foto("Urlaub_ Kärnten", "IMG_2-edited.jpg", b"zwei, heller", json_ja=False)
        # Doppelter Name im selben Ordner
        e.foto("Urlaub_ Kärnten", "IMG_4.jpg", b"vier", ts=1)
        e.foto("Urlaub_ Kärnten", "IMG_4(1).jpg", b"vier anders", json_name="IMG_4.jpg.supplemental-metadata(1).json",
               titel="IMG_4.jpg", ts=2)
        # Sonderordner sind keine Alben
        e.foto("Archive", "IMG_9.jpg", b"neun")
        e.foto("Papierkorb", "IMG_8.jpg", b"acht")

    def t(self):
        t = to.Takeout(self.quelle, aufnahmezeiten=lambda fotos, stopp=None: {}, speicher=self.speicher)
        self.addCleanup(t.schliessen)
        self.assertEqual(t.anmelden(), ("takeout", "Google Takeout"))
        return t

    def test_alben(self):
        t = self.t()
        self.assertEqual(t.alben(), ["Urlaub: Kärnten", "Wien 2019"])
        self.assertEqual(sorted(t.album_inhalt("Wien 2019").values()), ["IMG_1.jpg", "IMG_2.jpg"])
        k = t.album_inhalt("Urlaub: Kärnten")
        self.assertEqual(sorted(k.values()), ["IMG_1.jpg", "IMG_2.jpg", "IMG_4.jpg", "IMG_4.jpg",
                                              "Screenshot_20190511-140322_Ein sehr langer App Name.jpg"])
        # gleiche Fotos in beiden Alben haben dieselbe ID
        self.assertEqual(len(set(k) & set(t.album_inhalt("Wien 2019"))), 2)
        with self.assertRaises(db.DienstFehler):
            t.album_inhalt("Gibt es nicht")

    def test_nur_lesen(self):
        t = self.t()
        self.assertIn("nur_lesen", t.faehigkeiten)
        for aufruf in (lambda: t.album_anlegen("X"), lambda: t.ins_album(None, "X"), lambda: t.album_umbenennen("A", "B")):
            with self.assertRaises(db.NurLesen):
                aufruf()

    def test_finden(self):
        t = self.t()
        pc = os.path.join(self.tmp, "PC")
        os.makedirs(pc)

        def datei(name, inhalt):
            p = os.path.join(pc, name)
            with open(p, "wb") as f:
                f.write(inhalt)
            return p
        gleich = datei("IMG_1.jpg", b"eins")
        umbenannt = datei("Wien-001.jpg", b"zwei")                      # andere Name, gleiche Bytes
        langer = datei("Screenshot_20190511-140322_Ein sehr langer App Name.jpg", b"lang")
        neu_gespeichert = datei("IMG_3.jpg", b"drei, von Google verkleinert")
        fremd = datei("IMG_7.jpg", b"sieben")
        zweideutig = datei("IMG_4.jpg", b"vier, anders gross")
        erg = t.finden([gleich, umbenannt, langer, neu_gespeichert, fremd, zweideutig])
        wien = t.album_inhalt("Wien 2019")
        self.assertIsInstance(erg[gleich], db.Fundstelle)
        self.assertEqual(wien[erg[gleich].id], "IMG_1.jpg")
        self.assertEqual(wien[erg[umbenannt].id], "IMG_2.jpg")
        self.assertIn(erg[langer].id, t.album_inhalt("Urlaub: Kärnten"))
        self.assertEqual(erg[neu_gespeichert], db.NOCH_NICHT)            # ohne passende Aufnahmezeit nicht zuordnen
        self.assertEqual(erg[fremd], db.NOCH_NICHT)
        self.assertEqual(erg[zweideutig], db.NOCH_NICHT)                 # zwei Fotos „IMG_4.jpg“: nicht raten
        self.assertEqual(list(erg), [gleich, umbenannt, langer, neu_gespeichert, fremd, zweideutig])

        # 3. Aufnahmezeit: verkleinertes Foto mit gleicher Zeit (Ortszeit Wien) wird erkannt
        t2 = to.Takeout(self.quelle, aufnahmezeiten=lambda fotos, stopp=None: {f: "2019:05:11 16:03:22" for f in fotos},
                        speicher=os.path.join(self.tmp, "anders.json"))
        self.addCleanup(t2.schliessen)
        erg = t2.finden([neu_gespeichert, zweideutig])
        self.assertIsInstance(erg[neu_gespeichert], db.Fundstelle)
        self.assertEqual(erg[zweideutig], db.NOCH_NICHT)                 # IMG_4: Zeit passt zu keinem

    def test_zip_in_mehreren_teilen(self):
        zips = os.path.join(self.tmp, "Zips")
        os.makedirs(zips)
        dateien = []
        for wurzel, _d, files in os.walk(self.quelle):
            dateien += [os.path.join(wurzel, n) for n in files]
        dateien.sort()
        for nr, teil in enumerate((dateien[::2], dateien[1::2]), 1):      # ein Album über zwei ZIP-Dateien verteilt
            with zipfile.ZipFile(os.path.join(zips, f"takeout-20261219T000000Z-00{nr}.zip"), "w") as z:
                for p in teil:
                    z.write(p, os.path.relpath(p, self.quelle).replace(os.sep, "/"))
        a = self.t()
        b = to.Takeout(zips, aufnahmezeiten=lambda fotos, stopp=None: {}, speicher=self.speicher)
        self.addCleanup(b.schliessen)
        b.anmelden()
        self.assertEqual(a.alben(), b.alben())
        for name in a.alben():
            self.assertEqual(a.album_inhalt(name), b.album_inhalt(name))
        einzeln = to.Takeout(os.path.join(zips, "takeout-20261219T000000Z-001.zip"))
        self.addCleanup(einzeln.schliessen)
        einzeln.anmelden()

    def test_kein_export(self):
        leer = os.path.join(self.tmp, "leer")
        os.makedirs(leer)
        for quelle in (leer, os.path.join(self.tmp, "fehlt"), ""):
            with self.assertRaises(db.DienstFehler):
                to.Takeout(quelle).anmelden()


class Durchsicht(unittest.TestCase):
    """Fälle aus der Code-Durchsicht vom 19.12.2026, je einer pro behobenem Punkt."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def t(self, quelle, zeiten=None):
        t = to.Takeout(quelle, aufnahmezeiten=zeiten or (lambda fotos, stopp=None: {}),
                       speicher=os.path.join(self.tmp, "gemerkt.json"))
        self.addCleanup(t.schliessen)
        t.anmelden()
        return t

    def pc(self, name, inhalt):
        p = os.path.join(self.tmp, "PC", name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(inhalt)
        return p

    def test_1_teile_einzeln_entpackt(self):
        """Windows entpackt jeden Teil in einen eigenen Ordner; Foto in Teil 1, seine Angaben in Teil 2."""
        q = os.path.join(self.tmp, "Export")
        e1 = Export(os.path.join(q, "takeout-20261219T000000Z-001"))
        e2 = Export(os.path.join(q, "takeout-20261219T000000Z-002"))
        e1.foto("Photos from 2019", "IMG_1.jpg", b"eins")
        e1.foto("Wien", "IMG_1.jpg", b"eins", json_ja=False)
        os.makedirs(os.path.join(e2.basis, "Wien"))
        with open(os.path.join(e2.basis, "Wien", "IMG_1.jpg.supplemental-metadata.json"), "w", encoding="utf-8") as f:
            json.dump({"title": "IMG_1.jpg", "photoTakenTime": zeit(1557583402)}, f)
        e2.album("Wien", "Wien")
        t = self.t(q)
        self.assertEqual(t.alben(), ["Wien"])
        self.assertEqual(len({d.schluessel for d in t._dateien}), 1)              # alle Kopien: eine ID
        p = self.pc("IMG_1.jpg", b"eins")
        self.assertIn(t.finden([p])[p].id, t.album_inhalt("Wien"))

    def test_2_bearbeitete_fassung_am_pc(self):
        q = os.path.join(self.tmp, "Export")
        e = Export(q)
        for o in ("Photos from 2019", "Wien"):
            e.foto(o, "IMG_2.jpg", b"original")
            e.foto(o, "IMG_2-edited.jpg", b"bearbeitet", json_ja=False)
        e.album("Wien", "Wien")
        t = self.t(q)
        self.assertEqual(list(t.album_inhalt("Wien").values()), ["IMG_2.jpg"])
        for name, inhalt in (("IMG_2-edited.jpg", b"bearbeitet"), ("IMG_2.jpg", b"original")):
            p = self.pc(name, inhalt)
            self.assertIn(t.finden([p])[p].id, t.album_inhalt("Wien"), name)

    def test_2b_bearbeitung_nimmt_original_keine_angaben_weg(self):
        lang = "Screenshot_20190511-140322_Ein sehr langerN"              # 43 Zeichen: „-edited“ wird zu „-edi“
        self.assertEqual(len(lang) + 4, to.NAMENSGRENZE)
        q = os.path.join(self.tmp, "Export")
        e = Export(q)
        e.foto("Wien", lang + ".jpg", b"o", json_name=lang[:40] + ".json", titel="Screenshot_20190511-140322_Ein sehr langer Name.jpg")
        e.foto("Wien", lang + "-edi.jpg", b"b", json_ja=False)
        e.album("Wien", "Wien")
        self.assertEqual(list(self.t(q).album_inhalt("Wien").values()), ["Screenshot_20190511-140322_Ein sehr langer Name.jpg"])

    def test_3_fremde_ordner_sind_keine_alben(self):
        q = os.path.join(self.tmp, "Downloads")
        e = Export(q)
        e.foto("Wien", "IMG_1.jpg", b"eins")
        e.album("Wien", "Wien")
        for teile, name in ((("Bewerbungsfotos",), "portrait.jpg"), (("Software", "icons"), "logo.png")):
            os.makedirs(os.path.join(q, *teile))
            with open(os.path.join(q, *teile, name), "wb") as f:
                f.write(b"fremd")
        t = self.t(q)
        self.assertEqual(t.alben(), ["Wien"])
        self.assertEqual([d.name for d in t._dateien], ["IMG_1.jpg"])
        # ein direkt gewählter Ordner „Google Fotos“ (ohne „Takeout“ darüber) gilt weiter
        self.assertEqual(self.t(e.basis).alben(), ["Wien"])

    def test_4_kurze_namen_mit_bindestrich(self):
        q = os.path.join(self.tmp, "Export")
        e = Export(q)
        for name, inhalt, ts in (("Party.jpg", b"A", 1), ("Party-e.jpg", b"B", 2), ("Urlaub.jpg", b"C", 3),
                                 ("Urlaub-b.jpg", b"D", 4), ("Fest.jpg", b"E", 5)):
            e.foto("Fest", name, inhalt, ts=ts)
        e.foto("Fest", "Fest-ed.jpg", b"F", json_ja=False)                # ohne Angaben, aber kurzer Name: eigenes Foto
        e.album("Fest", "Fest")
        self.assertEqual(sorted(self.t(q).album_inhalt("Fest").values()),
                         ["Fest-ed.jpg", "Fest.jpg", "Party-e.jpg", "Party.jpg", "Urlaub-b.jpg", "Urlaub.jpg"])
        self.assertIsNone(to._original_von("Party-e.jpg", {"Party.jpg"}))
        lang = "x" * (to.NAMENSGRENZE - 4) + "-ed"
        self.assertEqual(to._original_von(lang + ".jpg", {"x" * (to.NAMENSGRENZE - 4) + ".jpg"}),
                         "x" * (to.NAMENSGRENZE - 4) + ".jpg")

    def test_5_zeit_eine_sekunde_frueher(self):
        self.assertTrue(to.zeit_passt("2019:05:11 16:03:21", 1557583402))
        self.assertTrue(to.zeit_passt("2019:05:11 16:03:23", 1557583402))
        self.assertTrue(to.zeit_passt("2019:05:12 04:03:21", 1557583402))          # +14 h, 1 s früher
        self.assertFalse(to.zeit_passt("2019:05:11 16:03:19", 1557583402))

    def test_6_platzhalter_mit_auswahl(self):
        q = os.path.join(self.tmp, "Export")
        e = Export(q)
        e.foto("Wien", "IMG_6.jpg", b"sechs")
        e.album("Wien", "Wien")
        t = self.t(q)
        p = self.pc("IMG_6.jpg.nextcloud", b"")
        namen = {to._klein(n) for n in t.album_inhalt("Wien").values()}
        erg = t.finden([p], online={p}, auswahl=lambda n: to._klein(n) in namen)
        self.assertIn(erg[p].id, t.album_inhalt("Wien"))

    def test_7_zip_wird_wieder_geschlossen(self):
        zq = os.path.join(self.tmp, "Zips")
        os.makedirs(zq)
        z = os.path.join(zq, "takeout-001.zip")
        with zipfile.ZipFile(z, "w") as f:
            f.writestr("Takeout/Google Fotos/Wien/metadata.json", json.dumps({"title": "Wien"}))
            f.writestr("Takeout/Google Fotos/Wien/a.jpg", b"aaaa")
            f.writestr("Takeout/Google Fotos/Wien/a.jpg.supplemental-metadata.json",
                       json.dumps({"title": "a.jpg", "photoTakenTime": zeit(5)}))
        t = self.t(zq)
        self.assertEqual(t._zips, {})                                            # nach anmelden()
        p = self.pc("umbenannt.jpg", b"aaaa")                                    # Bytes-Vergleich liest aus der ZIP
        self.assertIn(t.finden([p])[p].id, t.album_inhalt("Wien"))
        self.assertEqual(t._zips, {})                                            # nach finden()
        os.rename(z, z + ".weg")                                                 # unter Windows nur möglich, wenn zu

    def test_8_stoppen_beim_einlesen_und_exiftool(self):
        q = os.path.join(self.tmp, "Export")
        e = Export(q)
        for i in range(to.MELDEN_ALLE):
            e.foto("Photos from 2019", f"IMG_{i}.jpg", bytes([i % 256]) * (i + 1))
        e.album("Wien", "Wien")
        e.foto("Wien", "IMG_0.jpg", b"\0")

        class Halt(Exception):
            pass
        gemeldet = []

        def weiter(i, n):
            gemeldet.append((i, n))
            if i >= to.MELDEN_ALLE:
                raise Halt
        t = to.Takeout(q, speicher=os.path.join(self.tmp, "g.json"))
        t.beobachten(weiter, lambda: True)
        with self.assertRaises(Halt):
            t.anmelden()
        self.assertEqual(gemeldet[0][0], 0)
        self.assertEqual(t._zips, {})
        # ExifTool bekommt die Stopp-Abfrage
        erhalten = []
        t = self.t(q, zeiten=lambda fotos, stopp=None: erhalten.append(stopp) or {})
        t.beobachten(lambda i, n: None, lambda: "stopp")
        t.finden([self.pc("IMG_0.jpg", b"anders gross")])
        self.assertEqual([s() for s in erhalten], ["stopp"])

    def test_videos_werden_ignoriert(self):
        q = os.path.join(self.tmp, "Export")
        e = Export(q)
        e.foto("Urlaub", "IMG_1.jpg", b"foto")
        e.foto("Urlaub", "VID_1.mp4", b"film" * 1000)
        e.foto("Urlaub", "Clip.MOV", b"clip")
        e.album("Urlaub", "Urlaub")
        e.foto("Nur Filme", "VID_2.mp4", b"film2")
        e.album("Nur Filme", "Nur Filme")
        t = self.t(q)
        self.assertEqual(t.alben(), ["Urlaub"])
        self.assertEqual(list(t.album_inhalt("Urlaub").values()), ["IMG_1.jpg"])
        self.assertTrue(all(not d.name.lower().endswith((".mp4", ".mov")) for d in t._dateien))

    def test_11_gemerkte_zuordnungen_aufraeumen(self):
        q = os.path.join(self.tmp, "Export")
        e = Export(q)
        e.foto("Wien", "IMG_1.jpg", b"eins")
        e.album("Wien", "Wien")
        t = self.t(q)
        weg, bleibt = self.pc("weg.jpg", b"eins"), self.pc("IMG_1.jpg", b"eins")
        t.finden([weg, bleibt])
        speicher = os.path.join(self.tmp, "gemerkt.json")
        with open(speicher, encoding="utf-8") as f:
            self.assertEqual(len(json.load(f)), 2)
        os.remove(weg)
        t.finden([bleibt])
        with open(speicher, encoding="utf-8") as f:
            self.assertEqual(list(json.load(f)), [os.path.normcase(os.path.abspath(bleibt))])

    def test_9_fotos_nach_takeout_ohne_zu_lesen(self):
        import dienste
        import uebertragung as ue
        gelesen = []
        alt = dienste.verbinden
        self.addCleanup(setattr, dienste, "verbinden", alt)
        dienste.verbinden = lambda *a, **k: gelesen.append(a) or alt(*a, **k)
        os.makedirs(os.path.join(self.tmp, "Bilder"))
        with self.assertRaises(db.NurLesen):
            ue.pruefen(os.path.join(self.tmp, "gibt es nicht"), "", "", os.path.join(self.tmp, "Bilder"), [], art="takeout")
        self.assertEqual(gelesen, [])


class EchterExport(unittest.TestCase):
    """Aufbau eines echten Exports (tests/daten/takeout_echt.json: Ordner, Dateinamen, Größen, Titel, Aufnahmezeiten -
    ohne Bilder, GPS und Beschreibungen). Die Fotos werden als kleine Platzhalter nachgebaut, Kopien desselben Fotos mit
    gleichem Inhalt. Jahresordner „Fotos von …“, Album-Angaben in „Metadaten.json“, jedes Foto doppelt."""

    @classmethod
    def setUpClass(cls):
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "daten", "takeout_echt.json"),
                  encoding="utf-8") as f:
            cls.eintraege = json.load(f)["eintraege"]
        cls.tmp = tempfile.mkdtemp()
        cls.quelle = os.path.join(cls.tmp, "takeout-20261219T061228Z-1-001")      # wie von Windows entpackt
        cls.erwartet = {}
        for e in cls.eintraege:
            teile = e["pfad"].split("/")
            p = os.path.join(cls.quelle, *teile)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            if "json" in e:
                with open(p, "w", encoding="utf-8") as f:
                    json.dump(e["json"], f, ensure_ascii=False)
            else:
                with open(p, "wb") as f:                     # 1/1000 der echten Größe (sonst 2,7 GB unter Windows);
                    kopf = f"{teile[-1]}|{e['groesse']}".encode()            # Kopien bleiben gleich
                    f.write(kopf + b"\0" * max(0, e["groesse"] // 1000 - len(kopf)))
                if not teile[-2].startswith("Fotos von"):
                    cls.erwartet.setdefault(teile[-2], set()).add(teile[-1])

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, True)

    def t(self, quelle):
        t = to.Takeout(quelle, aufnahmezeiten=lambda fotos, stopp=None: {}, speicher=os.path.join(self.tmp, "g.json"))
        self.addCleanup(t.schliessen)
        t.anmelden()
        return t

    def test_alben_und_kopien(self):
        t = self.t(self.quelle)
        self.assertEqual(t.alben(), ["Aichbergmesse 2019", "Baum fällt", "Feuerwehr Ausflug"])
        for album, namen in self.erwartet.items():
            self.assertEqual(sorted(t.album_inhalt(album).values()), sorted(namen), album)
        self.assertEqual((len(t._dateien), len({d.schluessel for d in t._dateien})), (418, 209))
        self.assertTrue(all(d.zeit for d in t._dateien))

    def test_als_zip(self):
        z = os.path.join(self.tmp, "zip", "takeout-20261219T061228Z-1-001.zip")
        os.makedirs(os.path.dirname(z), exist_ok=True)
        with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as f:
            for e in self.eintraege:
                p = os.path.join(self.quelle, *e["pfad"].split("/"))
                f.write(p, e["pfad"])
        a, b = self.t(self.quelle), self.t(z)
        self.assertEqual(a.alben(), b.alben())
        for album in a.alben():
            self.assertEqual(a.album_inhalt(album), b.album_inhalt(album))

    def test_fotos_am_pc(self):
        t = self.t(self.quelle)
        pc = os.path.join(self.tmp, "PC")
        os.makedirs(pc, exist_ok=True)
        erg_soll = {}
        for album, namen in sorted(self.erwartet.items()):
            n = sorted(namen)[0]
            d = next(d for d in t._dateien if d.name == n)
            with d.oeffnen() as q:
                inhalt = q.read()
            for name in (n, "kopie_" + n):
                with open(os.path.join(pc, name), "wb") as f:
                    f.write(inhalt)
                erg_soll[os.path.join(pc, name)] = album
        erg = t.finden(list(erg_soll))
        for p, album in erg_soll.items():
            self.assertIn(erg[p].id, t.album_inhalt(album), os.path.basename(p))


# kleinstes JPG (1 x 1 Pixel), in das ExifTool die Aufnahmezeit schreibt
JPG = base64.b64decode(
    "/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDABALDA4MChAODQ4SERATGCgaGBYWGDEjJR0oOjM9PDkzODdASFxOQERXRTc4UG1RV19iZ2hnPk1xeXBkeFxl"
    "Z2P/2wBDARESEhgVGC8aGi9jQjhCY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2P/wAARCAABAAEDASIAAhEB"
    "AxEB/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQFBgcICQoL/8QAtRAAAgEDAwIEAwUFBAQAAAF9AQIDAAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS"
    "0fAkM2JyggkKFhcYGRolJicoKSo0NTY3ODk6Q0RFRkdISUpTVFVWV1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJipKTlJWWl5iZmqKjpKWmp6ipqrKz"
    "tLW2t7i5usLDxMXGx8jJytLT1NXW19jZ2uHi4+Tl5ufo6erx8vP09fb3+Pn6/8QAHwEAAwEBAQEBAQEBAQAAAAAAAAECAwQFBgcICQoL/8QAtREAAgEC"
    "BAQDBAcFBAQAAQJ3AAECAxEEBSExBhJBUQdhcRMiMoEIFEKRobHBCSMzUvAVYnLRChYkNOEl8RcYGRomJygpKjU2Nzg5OkNERUZHSElKU1RVVldYWVpj"
    "ZGVmZ2hpanN0dXZ3eHl6goOEhYaHiImKkpOUlZaXmJmaoqOkpaanqKmqsrO0tba3uLm6wsPExcbHyMnK0tPU1dbX2Nna4uPk5ebn6Onq8vP09fb3+Pn6"
    "/9oADAMBAAIRAxEAPwCSiiivGPWP/9k=")


class Aufnahmezeit(unittest.TestCase):
    """Die echte Aufnahmezeit aus EXIF (ExifTool), nicht ersetzt wie in den Tests oben."""

    def setUp(self):
        import subprocess
        import album_tags as at
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.exiftool = at.EXIFTOOL or [at.exiftool_finden()]
        self.subprocess = subprocess

    def jpg(self, name, zeit=None):
        p = os.path.join(self.tmp, "PC", name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(JPG)
        if zeit:
            self.subprocess.run([*self.exiftool, "-overwrite_original", f"-EXIF:DateTimeOriginal={zeit}", p], check=True,
                                capture_output=True)
        return p

    def test_lesen(self):
        mit = self.jpg("IMG_20190602_194218.jpg", "2019:06:02 19:42:18")
        umlaut = self.jpg("Müller & Söhne – Grüße.jpg", "2018:03:23 08:24:23")       # Windows: Pfad nicht als ANSI
        ohne = self.jpg("ohne Zeit.jpg")
        fehlt = os.path.join(self.tmp, "PC", "gibt es nicht.jpg")
        zeiten = to.aufnahmezeiten_exiftool([mit, umlaut, ohne, fehlt])
        self.assertEqual(zeiten, {mit: "2019:06:02 19:42:18", umlaut: "2018:03:23 08:24:23"})

    def test_finden_ueber_aufnahmezeit(self):
        """Foto am PC neu gespeichert (andere Bytes, andere Größe), Google kennt es mit derselben Aufnahmezeit in UTC."""
        q = os.path.join(self.tmp, "Export")
        e = Export(q)
        e.foto("Fotos von 2019", "IMG_20190602_194218.jpg", b"Google-Kopie", ts=1559497338)   # 17:42:18 UTC
        e.foto("Aichbergmesse 2019", "IMG_20190602_194218.jpg", b"Google-Kopie", ts=1559497338)
        e.foto("Aichbergmesse 2019", "IMG_20190602_190134.jpg", b"andere", ts=1559494894)
        e.album("Aichbergmesse 2019", "Aichbergmesse 2019", datei="Metadaten.json")
        sommer = self.jpg("IMG_20190602_194218.jpg", "2019:06:02 19:42:18")              # Wien, Sommerzeit: +2 h
        falsch = self.jpg("IMG_20190602_190134.jpg", "2019:06:02 19:05:00")              # gleicher Name, andere Zeit
        t = to.Takeout(q, speicher=os.path.join(self.tmp, "g.json"))                    # echte ExifTool-Abfrage
        self.addCleanup(t.schliessen)
        t.anmelden()
        erg = t.finden([sommer, falsch])
        self.assertIn(erg[sommer].id, t.album_inhalt("Aichbergmesse 2019"))
        self.assertEqual(erg[falsch], db.NOCH_NICHT)


class Ablauf(unittest.TestCase):
    """„Google Fotos → Fotos“ von Anfang bis Ende: Takeout lesen, Fotos am PC zuordnen, Album-Tags schreiben (ExifTool)."""

    def setUp(self):
        import subprocess
        import album_tags as at
        import merker
        from test_alben import PNG
        self.at = at
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.addCleanup(setattr, merker, "DATEI", merker.DATEI)
        merker.DATEI = os.path.join(self.tmp, "Einstellungen", "einstellungen.json")
        self.pc = os.path.join(self.tmp, "Bilder")
        self.quelle = os.path.join(self.tmp, "Export")
        e = Export(self.quelle)
        self.fotos = []
        for i in range(3):                                               # drei verschiedene Bilder (eigener Titel im XMP)
            p = os.path.join(self.pc, "2019", f"IMG_{i}.png")
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "wb") as f:
                f.write(PNG)
            subprocess.run([*(at.EXIFTOOL or [at.exiftool_finden()]), "-overwrite_original", f"-XMP-dc:Title=Bild {i}", p],
                           check=True, capture_output=True)
            with open(p, "rb") as f:
                inhalt = f.read()
            e.foto("Photos from 2019", f"IMG_{i}.png", inhalt, ts=1557583402 + i)
            if i < 2:
                e.foto("Wien 2019", f"IMG_{i}.png", inhalt, ts=1557583402 + i)
            self.fotos.append(p)
        e.album("Wien 2019", "Wien 2019")
        e.foto("Nur bei Google", "IMG_9.png", b"nicht am PC")

    def test_google_nach_fotos(self):
        import uebertragung as ue
        s = ue.pruefen_zurueck(self.quelle, "", "", self.pc, [], art="takeout")
        alben = {a["name"]: a for a in s["alben"]}
        self.assertEqual(sorted(alben), ["Nur bei Google", "Wien 2019"])
        wien = alben["Wien 2019"]
        self.assertEqual(sorted(f for f, _t, _i in wien["neu"]), self.fotos[:2])
        self.assertEqual(len(alben["Nur bei Google"]["fehlt"]), 1)
        with self.assertRaises(db.NurLesen):                             # Fotos -> Google gibt es nicht
            ue.pruefen(self.quelle, "", "", self.pc, [], art="takeout")

        wien["gewaehlt"] = True
        sicherung = ue.schreiben_zurueck(s, os.path.join(self.tmp, "Sicherung"))
        self.assertTrue(sicherung and wien["fertig"])
        tags, unlesbar = self.at.alben_lesen(self.fotos)
        self.assertEqual(unlesbar, [])
        self.assertEqual([tags[f] for f in self.fotos], [["Wien 2019"], ["Wien 2019"], []])

        # Zweiter Lauf: Die Tags haben Bytes und Größe geändert, eine EXIF-Aufnahmezeit haben die PNG nicht. Erkannt
        # werden sie über die gemerkte Zuordnung (Pfad + Änderungszeit) und zählen als „schon da“.
        self.assertTrue(os.path.exists(os.path.join(self.tmp, "Einstellungen", "takeout_zuordnungen.json")))
        s = ue.pruefen_zurueck(self.quelle, "", "", self.pc, [], art="takeout")
        wien = {a["name"]: a for a in s["alben"]}["Wien 2019"]
        self.assertEqual((wien["da"], wien["neu"], wien["fehlt"]), (2, [], []))


if __name__ == "__main__":
    unittest.main()
