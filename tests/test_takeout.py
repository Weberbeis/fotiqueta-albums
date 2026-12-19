"""Tests für den Google-Takeout-Leser (takeout.py) mit nachgebauten Exporten. Der Aufbau folgt dem, was über echte Exporte
bekannt ist; sobald ein echter Export vorliegt, gehört ein Ausschnitt davon (ohne Bilder) als weiterer Test hierher."""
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
        namen = {"a.jpg": 1, "a-edited.jpg": 1, "b.jpg": 1, "b-bearbeitet.jpg": 1, "c(1).jpg": 1, "c-edit(1).jpg": 1}
        self.assertEqual(to._original_von("a-edited.jpg", namen), "a.jpg")
        self.assertEqual(to._original_von("b-bearbeitet.jpg", namen), "b.jpg")
        self.assertEqual(to._original_von("c-edit(1).jpg", namen), "c(1).jpg")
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
        t = to.Takeout(self.quelle, aufnahmezeiten=lambda fotos: {}, speicher=self.speicher)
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
        t2 = to.Takeout(self.quelle, aufnahmezeiten=lambda fotos: {f: "2019:05:11 16:03:22" for f in fotos},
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
        b = to.Takeout(zips, aufnahmezeiten=lambda fotos: {}, speicher=self.speicher)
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
