"""Code-Prüfung vom 31.12.2026: jeder Fall wurde zuerst nachgestellt. Alles in Testordnern, ohne Server."""
import json
import os
import shutil
import sys
import tempfile
import unittest
import zipfile
from unittest import mock

HIER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HIER)
sys.path.insert(0, os.path.join(HIER, "tests"))
import album_schreiben as asch                       # noqa: E402
import album_tags as at                              # noqa: E402
import nc_schnittstelle as nc                        # noqa: E402
import ordner_angaben as oa                          # noqa: E402
import sicherung as si                               # noqa: E402
import takeout as to                                 # noqa: E402
import uebertragung as ue                            # noqa: E402
import zipalben as za                                # noqa: E402

BILD = os.path.join(HIER, "tests", "daten", "klein.jpg")


class Ordner(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, si.lang_pfad(self.tmp), ignore_errors=True)
        self.pc, self.sich = os.path.join(self.tmp, "fotos"), os.path.join(self.tmp, "sicherung")
        os.makedirs(self.pc)
        p = mock.patch.object(za.ZipAlben, "_speicher_datei", lambda s: os.path.join(self.tmp, "gemerkt.json"))
        p.start()
        self.addCleanup(p.stop)

    def foto(self, *teile, wo=None, mehr=b""):
        p = os.path.join(wo or self.tmp, *teile)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(BILD, "rb") as q, open(p, "wb") as z:
            z.write(q.read() + mehr)
        return p

    def zip(self, *teile, fotos=("a.jpg",)):
        p = os.path.join(self.tmp, *teile)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with zipfile.ZipFile(p, "w") as z:
            for n in fotos:
                z.write(BILD, n)
        return p

    def taggen(self, foto, album="Wien"):
        fehler = ue._tags_schreiben([(foto, (album,), (), 1)], self.sich, self.pc, "Test", lambda *a: None, lambda: False)[2]
        self.assertEqual(fehler, {})


class Iptc(Ordner):
    """Alte IPTC-Texte ohne Angabe des Zeichensatzes: Latin (Windows) oder UTF-8"""
    TEXTE = {"Caption-Abstract": "Grüße – aus Köln Í", "City": "Köln"}

    def et(self, *args):
        return at._exiftool(list(args), lambda: False, 60)[0]    # Argumentdatei: Umlaute gehen auch unter Windows

    def test_alte_texte_bleiben_lesbar(self):
        for satz in (("-charset", "iptc=Latin"), ("-charset", "iptc=UTF8"), ("-codedcharacterset=utf8",)):
            with self.subTest(satz=satz):
                f = self.foto("fotos", f"{len(satz)}{satz[-1][-4:]}.jpg")
                self.et("-q", "-overwrite_original", *satz, *(f"-IPTC:{k}={v}" for k, v in self.TEXTE.items()), "-IPTC:Keywords=Müll", "-IPTC:Keywords=Hund", f)
                self.assertEqual(asch.lesen([f])[f]["Keywords"], ["Müll", "Hund"])
                self.taggen(f, "Čapek")
                d = json.loads(self.et("-j", "-G0", "-IPTC:all", "-XMP:Subject", f))[0]
                self.assertEqual({k: d["IPTC:" + k] for k in self.TEXTE}, self.TEXTE)
                self.assertEqual((d["IPTC:Keywords"], d["XMP:Subject"]), (["Müll", "Hund", "Čapek"],) * 2)

    def test_nur_ein_ort_und_keine_neuen_schlagwoerter(self):
        """Die Schlagwörter ändern sich nicht - auch dann werden die übrigen Texte umgeschrieben"""
        f = self.foto("fotos", "a.jpg")
        self.et("-q", "-overwrite_original", "-charset", "iptc=Latin", "-IPTC:City=Köln", "-IPTC:Keywords=Müll", "-XMP:Subject=Müll", "-XMP:Subject=Wien", f)
        self.taggen(f)
        d = json.loads(self.et("-j", "-G0", "-IPTC:City", "-IPTC:Keywords", "-XMP:TagsList", f))[0]
        self.assertEqual((d["IPTC:City"], d["IPTC:Keywords"], d["XMP:TagsList"]), ("Köln", "Müll", ["Müll", "Wien", "Album/Wien"]))


    def test_latin_und_utf8_im_selben_foto(self):
        """Zwei Programme, zwei Zeichensätze, keine Angabe: je Feld entscheiden (Hinweis aus Fotiqueta, Schritt 568)"""
        soll = {"ObjectName": "Übersicht", "Headline": "Größe", "City": "Köln", "Caption-Abstract": "Grüße\nCafé", "Country-PrimaryLocationName": "Österreich"}
        for mehr in ((), ("-XMP:Subject=Müll", "-XMP:Subject=Bär", "-XMP:Subject=Wien")):      # Schlagwörter kommen dazu / bleiben gleich
            f = self.foto("fotos", f"{len(mehr)}.jpg")
            self.et("-q", "-overwrite_original", "-charset", "iptc=UTF8", "-IPTC:ObjectName=Übersicht", "-IPTC:Headline=Größe", "-IPTC:Keywords=Müll", *mehr, f)
            self.et("-q", "-overwrite_original", "-charset", "iptc=Latin", "-ec", "-IPTC:Caption-Abstract=Grüße\\nCafé", "-IPTC:City=Köln",
                    "-IPTC:Country-PrimaryLocationName=Österreich", "-IPTC:Keywords+=Bär", f)
            self.taggen(f)
            d = json.loads(self.et("-j", "-G0", "-IPTC:all", "-XMP:Subject", f))[0]
            self.assertEqual({k: d["IPTC:" + k] for k in soll}, soll)
            self.assertEqual(d["XMP:Subject"], ["Müll", "Bär", "Wien"])
            self.assertEqual(d["IPTC:Keywords"], ["Müll", "Bär"] if mehr else ["Müll", "Bär", "Wien"])

    def test_erkennung(self):
        utf8 = lambda t, n=None: t.encode("utf-8")[:n].decode("latin-1")            # so liest ExifTool UTF-8 als Latin  # noqa: E731
        for d, soll in (({"City": "Café"}, ([], ["City"], {})), ({"City": "Köln", "Headline": utf8("Köln")}, ([], ["City"], {})), ({}, ([], [], {})),
                        ({"Keywords": utf8("voilà")}, (["voilà"], [], {})), ({"Keywords": [utf8("Köln"), utf8("Üä", 3)]}, (["Köln", "Ü"], [], {})),
                        ({"Keywords": ["Müll", "Hund"], "CodedCharacterSet": "UTF8"}, (["Müll", "Hund"], [], {})),
                        ({"Keywords": ["Müll", "Hund", utf8("Köln")]}, (["Müll", "Hund", "Köln"], [], {"Keywords": ["Müll", "Hund", "Köln"]})),
                        ({"Subject": ["Müll"], "Keywords": "Hund"}, (["Hund"], [], {})), ({"Subject": ["Müll"], "Keywords": "Müll"}, (["Müll"], ["Keywords"], {}))):
            self.assertEqual(asch._iptc({"SourceFile": "/ä.jpg", **d}), soll)


class Plan(Ordner):
    def test_album_mit_punkt_am_anfang(self):
        """„... am Meer“: Der Ordner gälte als versteckt, die ausgepackten Fotos wären danach nicht mehr zu finden"""
        for name, ordner in (("... am Meer", "_... am Meer"), (".Urlaub", "_.Urlaub"), ("Wien", "Wien"), ("con", "_con")):
            self.assertEqual(ue._ordnername(name), ordner)
        self.assertEqual(ue._dateiname(".a.jpg"), ".a.jpg")      # Dateinamen bleiben, wie sie sind
        s = ue.pruefen_zurueck(self.zip("... am Meer.zip"), "", "", self.pc, [], art="zipalben", auspacken=os.path.join(self.pc, "Import"))
        s["alben"][0]["gewaehlt"] = True
        ue.schreiben_zurueck(s, self.sich)
        f = os.path.join(self.pc, "Import", "_... am Meer", "a.jpg")
        self.assertEqual(at.fotos_suchen(self.pc), ([f], []))
        self.assertEqual(at.alben_lesen([f])[0], {f: ["... am Meer"]})

    def test_gesperrte_fotos_brechen_den_plan_nicht_ab(self):
        """Je Paket gibt ExifTool gar nichts aus, wenn sich darin kein Foto öffnen lässt"""
        gut = self.foto("fotos", "a.jpg")
        weg = [os.path.join(self.pc, n) for n in ("x.png", "y.png")]
        self.assertEqual(at.alben_lesen([gut, *weg]), ({gut: []}, weg))
        with mock.patch.object(at, "_exiftool", lambda *a, **k: ("", "Perl fehlt")), self.assertRaises(at.TagFehler):
            at.alben_lesen([gut, self.foto("fotos", "b.jpg")])   # ExifTool selbst geht nicht: das ist ein Fehler
        with self.assertRaises(at.TagFehler):                    # Laufwerk weg: nicht tausende Fotos „nicht lesbar“
            at.alben_lesen([os.path.join(self.tmp, "weg", n) for n in ("a.jpg", "b.jpg")])

    def test_zip_neuerer_bauart(self):
        """Python lehnt sie mit NotImplementedError ab - die anderen ZIP-Dateien gelten trotzdem"""
        neu = self.zip("q", "Neu.zip")
        with open(neu, "rb") as f:
            b = bytearray(f.read())
        b[b.index(b"PK\1\2") + 6] = 99
        with open(neu, "wb") as f:
            f.write(b)
        self.zip("q", "Wien.zip")
        leser = za.ZipAlben(os.path.join(self.tmp, "q"))
        leser.anmelden()
        self.assertEqual(leser.alben(), ["Wien"])
        self.assertTrue(any("Neu.zip" in h for h in leser.hinweise))
        self.zip("t", "takeout-1.zip", fotos=("Takeout/Google Fotos/Wien/a.jpg",))
        shutil.copy(neu, os.path.join(self.tmp, "t", "Neu.zip"))
        leser = to.Takeout(os.path.join(self.tmp, "t"), speicher=os.path.join(self.tmp, "t.json"))
        leser.anmelden()
        self.assertEqual(leser.alben(), ["Wien"])
        self.assertTrue(any("Neu.zip" in h for h in leser.hinweise))

    def test_abgezogenes_laufwerk_vergisst_nichts(self):
        q, usb = self.zip("Wien.zip"), os.path.join(self.tmp, "usb")
        f, g, h = self.foto("usb", "a", "b.jpg", mehr=b"1"), self.foto("pc", "c.jpg", mehr=b"22"), self.foto("pc", "d.jpg", mehr=b"333")
        leser = za.ZipAlben(q)
        kennung = next(iter(leser.album_inhalt("Wien")))
        leser.zuordnungen_merken({f: kennung, h: kennung})
        os.rename(usb, usb + "_ab")
        os.remove(h)                                             # wirklich gelöscht: Der Eintrag fällt weg
        leser.finden([g])
        os.rename(usb + "_ab", usb)
        self.assertIsInstance(za.ZipAlben(q).finden([f])[f], to.db.Fundstelle)
        self.assertEqual(list(za.ZipAlben(q)._gemerkt_laden()), [os.path.normcase(os.path.abspath(f))])

    def test_export_im_bilderordner_mit_ausrufezeichen(self):
        """„!“ trennt sonst ZIP-Datei und Eintrag - ein Ordner „Hurra!“ ist aber keine ZIP-Datei"""
        self.foto("Hurra!", "Takeout", "Google Fotos", "Wien", "a.jpg")
        leser = to.Takeout(os.path.join(self.tmp, "Hurra!"), speicher=os.path.join(self.tmp, "t.json"))
        leser.anmelden()
        self.assertTrue(leser.liegt_in(self.tmp))
        leser = za.ZipAlben(self.zip("pc", "Hurra! 2.zip"))
        leser.anmelden()
        self.assertFalse(leser.liegt_in(self.tmp))               # ZIP-Dateien stören dort nicht


class Umbenennen(Ordner):
    def test_netz_faellt_nach_dem_umbenennen_aus(self):
        """Nextcloud hat umbenannt, nur das Nachsehen ging nicht mehr: Das ist kein Fehler, sonst würden die Ordner-Angaben
        zurückgenommen und die Fotos behielten den alten Namen"""
        class Wolke:
            namen, weg, verloren = ["Alt"], False, False

            def alben(self):
                if self.weg:
                    raise nc.NcFehler("Keine Verbindung")
                return list(self.namen)

            def album_umbenennen(self, _alt, neu):
                self.namen, self.weg = [neu], True
                if self.verloren:
                    raise nc.NcFehler("Antwort verloren")
        with mock.patch.object(ue, "WARTEN", (0,)):
            self.assertTrue(ue._in_nextcloud_umbenennen(Wolke(), {"name": "Alt", "gesamt": 3}, "Neu", lambda *a: None))
            w = Wolke()
            w.verloren = True                                    # weder Antwort noch Nachsehen: weiter ein Fehler
            with self.assertRaises(nc.NcFehler):
                ue._in_nextcloud_umbenennen(w, {"name": "Alt", "gesamt": 3}, "Neu", lambda *a: None)

    def test_ordner_angaben_im_langen_pfad(self):
        """„normal“ gibt es nicht, nur über sicherung.lang_pfad ist es lesbar (wie ein Pfad über 260 Zeichen)"""
        normal, echt = os.path.join(self.tmp, "normal"), os.path.join(self.tmp, "lang")
        os.makedirs(os.path.join(echt, "tief"))
        with open(os.path.join(echt, "tief", oa.DATEI), "w", encoding="utf-8") as f:
            json.dump({"alben": ["Wien"], "ort": "bleibt"}, f)
        with mock.patch.object(si, "lang_pfad", lambda p: echt + p[len(normal):] if p.startswith(normal) else p):
            dateien = oa.betroffen(normal, "Wien")
            self.assertEqual(dateien, [os.path.join(normal, "tief", oa.DATEI)])
            zurueck = oa.umbenennen(dateien, "Wien", "Graz")
            self.assertEqual(oa._lesen(dateien[0])[1], {"alben": ["Graz"], "ort": "bleibt", "alben_entfernt": ["Wien"]})
            zurueck()
            self.assertEqual(oa._lesen(dateien[0])[1], {"alben": ["Wien"], "ort": "bleibt"})


class Adresse(unittest.TestCase):
    def test_umlaute_im_servernamen(self):
        for eingabe, soll in (("wolke.Müller.example", "https://wolke.xn--mller-kva.example"), ("https://wolke.xn--mller-kva.example/", "https://wolke.xn--mller-kva.example"),
                              ("straße.example:8443/nc", "https://xn--strae-oqa.example:8443/nc"), ("cloud.example.com", "https://cloud.example.com")):
            self.assertEqual(nc.server_adresse(eingabe), soll)
        seite = "https://wolke.xn--mller-kva.example/index.php/login/v2/flow/abc"
        self.assertEqual(nc._anmelde_adresse(seite, nc.server_adresse("wolke.müller.example"), "flow/[a-z]+"), seite)


if __name__ == "__main__":
    unittest.main()
