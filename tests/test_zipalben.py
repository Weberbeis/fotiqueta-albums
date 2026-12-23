"""Album-ZIPs (zipalben.py): Alben aus ZIP-Dateien und Ordnern lesen, egal woher (OneDrive-Download, selbst gepackt …).
Der Aufbau der ZIP folgt einem echten OneDrive-Download vom 22.12.2026: „OneDrive_1_22_12_2026.zip“, die Fotos flach und
unverändert darin, kein Albumname."""
import os
import shutil
import tempfile
import unittest
import zipfile

from basis import HIER  # noqa: F401  (legt die Suchpfade fest)
import dienst_basis as db
import dienste
import zipalben as za


def bild(nr, groesse=None):
    """Bytes eines „Fotos“: jedes nr anders"""
    kopf = b"\xff\xd8\xff\xe0" + f"Foto {nr}".encode()
    return kopf + b"x" * ((groesse or 1000 + nr) - len(kopf))


def png(grau):
    """Kleinstes PNG (1 Pixel) mit diesem Grauwert: verschiedene Werte = verschiedene Bilder"""
    import struct
    import zlib

    def teil(art, daten):
        return struct.pack(">I", len(daten)) + art + daten + struct.pack(">I", zlib.crc32(art + daten))
    return b"\x89PNG\r\n\x1a\n" + teil(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 0, 0, 0, 0)) + \
        teil(b"IDAT", zlib.compress(bytes([0, grau]))) + teil(b"IEND", b"")


class Grundlage(unittest.TestCase):
    def setUp(self):
        import merker
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.addCleanup(setattr, merker, "DATEI", merker.DATEI)
        merker.DATEI = os.path.join(self.tmp, "Einstellungen", "einstellungen.json")
        self.quelle = os.path.join(self.tmp, "Album-ZIPs")
        self.pc = os.path.join(self.tmp, "Bilder")
        os.makedirs(self.quelle)
        os.makedirs(self.pc)

    def am_pc(self, name, inhalt, ordner="2026"):
        p = os.path.join(self.pc, ordner, name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(inhalt)
        return p

    def zip(self, name, fotos):
        """fotos: {Name in der ZIP: Bytes}"""
        p = os.path.join(self.quelle, name)
        with zipfile.ZipFile(p, "w") as z:
            for n, inhalt in fotos.items():
                z.writestr(n, inhalt)
        return p

    def leser(self, quelle=None):
        return za.ZipAlben(quelle or self.quelle, aufnahmezeiten=lambda fotos, stopp=None: {})


class Lesen(Grundlage):
    def test_wie_onedrive_download(self):
        self.zip("Testalbum.zip", {"IMG_20261127_144728.jpg": bild(1), "1796911838573.jpg": bild(2)})
        self.zip("OneDrive_1_22_12_2026.zip", {"IMG_3.jpg": bild(3)})
        z = self.leser()
        self.assertEqual(z.anmelden(), ("zipalben", za.T("zipalben", "version")))
        self.assertEqual(z.alben(), ["Testalbum"], "nicht umbenannte Downloads ergeben kein Album")
        self.assertEqual(sorted(z.album_inhalt("Testalbum").values()), ["1796911838573.jpg", "IMG_20261127_144728.jpg"])
        self.assertEqual(len(z.hinweise), 1)
        self.assertIn("OneDrive_1_22_12_2026.zip", z.hinweise[0])
        self.assertIn("nur_lesen", z.faehigkeiten)
        with self.assertRaises(db.NurLesen):
            z.album_anlegen("X")

    def test_ordner_und_zips_gemischt(self):
        self.zip("Wien 2019.zip", {"unterordner/IMG_1.jpg": bild(1), "film.mp4": b"video", "._IMG_1.jpg": b"mac"})
        os.makedirs(os.path.join(self.quelle, "Karin", "tiefer"))
        with open(os.path.join(self.quelle, "Karin", "IMG_2.jpg"), "wb") as f:
            f.write(bild(2))
        with open(os.path.join(self.quelle, "Karin", "tiefer", "IMG_9.jpg"), "wb") as f:
            f.write(bild(9))
        with open(os.path.join(self.quelle, "lose.jpg"), "wb") as f:                       # direkt im Ordner: kein Album
            f.write(bild(5))
        z = self.leser()
        self.assertEqual(z.alben(), ["Karin", "Wien 2019"])
        self.assertEqual(list(z.album_inhalt("Wien 2019").values()), ["IMG_1.jpg"], "Videos und Mac-Beiwerk zählen nicht")
        self.assertEqual(list(z.album_inhalt("Karin").values()), ["IMG_2.jpg"], "nur Fotos direkt im Album-Ordner")

    def test_einzelne_zip(self):
        p = self.zip("Urlaub.zip", {"a.jpg": bild(1)})
        self.assertEqual(self.leser(p).alben(), ["Urlaub"])

    def test_mehrere_zip_dateien(self):
        """Der Import-Assistent übergibt mehrere gewählte ZIP-Dateien durch Zeilenumbruch getrennt"""
        a = self.zip("A.zip", {"a.jpg": bild(1)})
        b = self.zip("B.zip", {"b.jpg": bild(2)})
        self.zip("C.zip", {"c.jpg": bild(3)})                                      # nicht gewählt
        z = self.leser(a + "\n" + b)
        z.anmelden()
        self.assertEqual(z.alben(), ["A", "B"])
        self.assertTrue(za.ueberschneidung(a + "\n" + os.path.join(self.pc, "x.zip"), self.pc))
        with self.assertRaises(db.DienstFehler):
            self.leser(a + "\n" + os.path.join(self.tmp, "weg.zip")).anmelden()

    def test_doppelte_endung(self):
        """Windows blendet „.zip“ aus: aus „Testalbum_01“ wird beim Umbenennen „Testalbum_01.zip.zip“"""
        self.zip("Testalbum_01.zip.zip", {"a.jpg": bild(1)})
        self.zip("iCloud Fotos.zip.zip", {"b.jpg": bild(2)})
        self.assertEqual(self.leser().alben(), ["Testalbum_01"])
        self.assertEqual(za.albumname(os.path.join("x", "Wien.ZIP")), "Wien")

    def test_dasselbe_foto_in_zwei_alben(self):
        self.zip("A.zip", {"IMG_1.jpg": bild(1)})
        self.zip("B.zip", {"IMG_1.jpg": bild(1)})
        z = self.leser()
        self.assertEqual(z.album_ids("A"), z.album_ids("B"))

    def test_nichts_da(self):
        self.zip("OneDrive_1_22_12_2026.zip", {"a.jpg": bild(1)})
        with self.assertRaises(db.DienstFehler) as f:
            self.leser().anmelden()
        self.assertIn("OneDrive_1_22_12_2026.zip", str(f.exception), "der Grund steht in der Meldung")
        with self.assertRaises(db.DienstFehler):
            self.leser(os.path.join(self.tmp, "gibt es nicht")).anmelden()

    def test_kaputte_zip(self):
        with open(os.path.join(self.quelle, "Kaputt.zip"), "wb") as f:
            f.write(b"keine zip")
        self.zip("Gut.zip", {"a.jpg": bild(1)})
        z = self.leser()
        self.assertEqual(z.alben(), ["Gut"])
        self.assertTrue(any("Kaputt.zip" in h for h in z.hinweise))

    def test_namen_ohne_album(self):
        for n in ("OneDrive_1_22_12_2026.zip", "OneDrive_1_22_12_2026 (1).zip", "OneDrive_2026-12-22.zip", "Photos-001.zip",
                  "photos-002 (3).zip", "iCloud Fotos.zip", "iCloud Photos (1).zip", "iCloud_Fotos.zip"):
            self.assertTrue(za.ohne_namen(n), n)
        for n in ("Album 2019.zip", "Testalbum.zip", "Wien", "OneDrive Urlaub.zip", "Photos 2019.zip"):
            self.assertFalse(za.ohne_namen(n), n)


class Finden(Grundlage):
    def test_bytes_und_name(self):
        a = self.am_pc("IMG_1.jpg", bild(1))
        b = self.am_pc("umbenannt.jpg", bild(2))                     # andere Datei, gleiche Bytes wie in der ZIP
        c = self.am_pc("IMG_3.jpg", bild(3, groesse=5000))            # gleicher Name und gleiche Größe, andere Bytes
        d = self.am_pc("IMG_4.jpg", bild(4))                          # nicht im Album
        self.zip("Testalbum.zip", {"IMG_1.jpg": bild(1), "IMG_2.jpg": bild(2), "IMG_3.jpg": bild(33, groesse=5000)})
        z = self.leser()
        ids = z.album_ids("Testalbum")
        erg = z.finden([a, b, c, d])
        self.assertTrue(all(isinstance(erg[f], db.Fundstelle) and erg[f].id in ids for f in (a, b, c)))
        self.assertIs(erg[d], db.NOCH_NICHT)
        self.assertTrue(os.path.exists(os.path.join(self.tmp, "Einstellungen", "zipalben_zuordnungen.json")))

    def test_nicht_im_bilderordner(self):
        innen = os.path.join(self.pc, "Album-ZIPs")
        os.makedirs(innen)
        self.assertTrue(za.ueberschneidung(innen, self.pc))
        self.assertTrue(za.ueberschneidung(self.tmp, self.pc), "Bilderordner im Album-Ordner")
        self.assertTrue(za.ueberschneidung(self.pc, self.pc))
        self.assertFalse(za.ueberschneidung(self.quelle, self.pc))
        self.assertFalse(za.ueberschneidung(os.path.join(self.quelle, "x.zip"), self.pc))
        self.assertFalse(za.ueberschneidung(os.path.join(self.tmp, "x.zip"), self.pc), "ZIP neben dem Bilderordner geht")
        with self.assertRaises(db.DienstFehler):
            dienste.ordner_pruefen("zipalben", self.pc, [], innen, "")
        self.assertEqual(dienste.ordner_pruefen("zipalben", self.pc, [], self.quelle, ""), ())


class Fotiqueta(Grundlage):
    """Von Fotiqueta umbenannt und getaggt: weder Name noch Bytes stimmen - gefunden über Aufnahmezeit und Kameramodell"""

    def foto(self, pfad, zeit, modell, titel, inhalt=None):
        import subprocess
        import album_tags as at
        from test_alben import PNG
        with open(pfad, "wb") as f:
            f.write(inhalt or PNG)
        subprocess.run([*(at.EXIFTOOL or [at.exiftool_finden()]), "-overwrite_original", f"-EXIF:DateTimeOriginal={zeit}",
                        f"-EXIF:Model={modell}", f"-XMP-dc:Title={titel}", pfad], check=True, capture_output=True)
        with open(pfad, "rb") as f:
            return f.read()

    def test_umbenannt_und_getaggt(self):
        os.makedirs(os.path.join(self.pc, "2026"))
        original = self.foto(os.path.join(self.tmp, "IMG_2186.png"), "2026:11:04 11:42:45", "iPhone SE", "a")
        am_pc = os.path.join(self.pc, "2026", "IMG_20261104_114245.png")
        self.foto(am_pc, "2026:11:04 11:42:45", "iPhone SE", "anders getaggt")
        fremd = os.path.join(self.pc, "2026", "IMG_20261104_114246.png")              # andere Sekunde
        self.foto(fremd, "2026:11:04 11:42:46", "iPhone SE", "b")
        anderes_modell = os.path.join(self.pc, "2026", "DSC_20261104_114245.png")
        self.foto(anderes_modell, "2026:11:04 11:42:45", "Nikon", "c")
        self.zip("iCloud Fotos.zip", {"x.png": original})                          # nicht umbenannt: übergangen
        self.zip("Testalbum.zip", {"iCloud Fotos/IMG_2186.png": original, "iCloud Fotos/IMG_2186-1.png": original})
        z = za.ZipAlben(self.quelle)
        self.assertEqual(z.alben(), ["Testalbum"])
        self.assertEqual(len(z.album_inhalt("Testalbum")), 1, "doppelt geladenes Foto zählt einmal")
        ids = z.album_ids("Testalbum")
        erg = z.finden([am_pc, fremd, anderes_modell], auswahl=lambda n: n.lower() == "img_2186.png")
        self.assertTrue(isinstance(erg[am_pc], db.Fundstelle) and erg[am_pc].id in ids)
        self.assertNotIsInstance(erg.get(fremd), db.Fundstelle)
        self.assertNotIsInstance(erg.get(anderes_modell), db.Fundstelle)

    def test_serienbilder_bildinhalt_entscheidet(self):
        """Durchsicht 22.12.2026, Punkt 1: zwei Fotos am PC in derselben Sekunde - zugeordnet wird das mit gleichem Bild"""
        os.makedirs(os.path.join(self.pc, "2026"))
        original = self.foto(os.path.join(self.tmp, "IMG_1.png"), "2026:11:04 11:42:45", "iPhone SE", "a", png(1))
        richtig = os.path.join(self.pc, "2026", "IMG_20261104_114245_1.png")
        self.foto(richtig, "2026:11:04 11:42:45", "iPhone SE", "getaggt", png(1))
        anderes = os.path.join(self.pc, "2026", "IMG_20261104_114245.png")
        self.foto(anderes, "2026:11:04 11:42:45", "iPhone SE", "Serienbild", png(2))
        self.zip("Testalbum.zip", {"IMG_1.png": original})
        z = za.ZipAlben(self.quelle)
        erg = z.finden([anderes, richtig], auswahl=lambda n: False)
        self.assertIsInstance(erg.get(richtig), db.Fundstelle)
        self.assertNotIsInstance(erg.get(anderes), db.Fundstelle)
        self.assertEqual((z.nicht_auspacken, z.hinweise_finden), (set(), []))

    def test_serienbild_fehlt_am_pc(self):
        """Zwei Album-Fotos derselben Sekunde, am PC liegt nur eines: Das andere ist ein anderes Bild und wird ausgepackt"""
        import uebertragung as ue
        os.makedirs(os.path.join(self.pc, "2026"))
        eins = self.foto(os.path.join(self.tmp, "IMG_1.png"), "2026:11:04 11:42:45", "iPhone SE", "a", png(1))
        zwei = self.foto(os.path.join(self.tmp, "IMG_2.png"), "2026:11:04 11:42:45", "iPhone SE", "b", png(2))
        am_pc = os.path.join(self.pc, "2026", "IMG_20261104_114245.png")
        self.foto(am_pc, "2026:11:04 11:42:45", "iPhone SE", "getaggt", png(1))
        self.zip("Testalbum.zip", {"IMG_1.png": eins, "IMG_2.png": zwei})
        ziel = os.path.join(self.tmp, "Ziel")
        s = ue.pruefen_zurueck(self.quelle, "", "", self.pc, [], art="zipalben", auspacken=ziel)
        a = s["alben"][0]
        self.assertEqual(sorted(f for f, _t, _i in a["neu"]), sorted([am_pc, os.path.join(ziel, "Testalbum", "IMG_2.png")]))
        self.assertEqual((a["fehlt"], s["hinweise"]), ([], []))

    def test_nachbarbild_bekommt_keinen_tag(self):
        """Durchsicht 22.12.2026 (2), Punkt 2: Am PC liegt nur das Nachbarbild der Serie (gleiche Sekunde, gleiche Kamera,
        keine Sekundenbruchteile) - kein Tag für das falsche Foto, nichts auspacken, melden"""
        import uebertragung as ue
        os.makedirs(os.path.join(self.pc, "2026"))
        album = self.foto(os.path.join(self.tmp, "IMG_1.png"), "2026:11:04 11:42:45", "iPhone SE", "a", png(1))
        nachbar = os.path.join(self.pc, "2026", "IMG_20261104_114245.png")
        self.foto(nachbar, "2026:11:04 11:42:45", "iPhone SE", "Nachbar", png(2))
        self.zip("Testalbum.zip", {"IMG_1.png": album})
        s = ue.pruefen_zurueck(self.quelle, "", "", self.pc, [], art="zipalben", auspacken=os.path.join(self.tmp, "Ziel"))
        a = s["alben"][0]
        self.assertEqual((a["neu"], s["auspacken"], [g for _f, g in a["fehlt"]]), ([], {}, [ue.T("grund", "mehrdeutig")]))
        self.assertFalse(os.path.exists(za.ZipAlben(self.quelle)._speicher_datei()), "beim Plan wird nichts gemerkt (Punkt 4)")

    def test_pakete_und_fortschritt(self):
        """Punkt 3: Der Temp-Ordner bleibt klein (Pakete), der Fortschritt wird gemeldet"""
        self.addCleanup(setattr, za, "PAKET_DATEIEN", za.PAKET_DATEIEN)
        za.PAKET_DATEIEN = 2
        os.makedirs(os.path.join(self.pc, "2026"))
        fotos = {f"IMG_{i}.png": self.foto(os.path.join(self.tmp, f"IMG_{i}.png"), f"2026:11:04 11:42:4{i}", "iPhone SE", "a", png(i))
                 for i in range(5)}
        am_pc = os.path.join(self.pc, "2026", "IMG_20261104_114243.png")
        self.foto(am_pc, "2026:11:04 11:42:43", "iPhone SE", "getaggt", png(3))
        self.zip("Testalbum.zip", fotos)
        z = za.ZipAlben(self.quelle)
        groessen, alt = [], za._exif

        def exif(dateien, stopp):
            groessen.append(len(dateien))
            return alt(dateien, stopp)
        self.addCleanup(setattr, za, "_exif", alt)
        za._exif = exif
        schritte = []
        erg = z.finden([am_pc], auswahl=lambda n: False, weiter=lambda i, n: schritte.append((i, n)))
        self.assertIsInstance(erg.get(am_pc), db.Fundstelle)
        self.assertEqual(groessen[:3], [2, 2, 1])
        self.assertIn((5, 5), schritte)

    def test_heic_wird_beim_namen_genannt(self):
        """Punkt 1: iPhone-Originale (HEIC) bekommen keinen Tag - der Grund heißt nicht „Video“"""
        import uebertragung as ue
        self.zip("Testalbum.zip", {"IMG_1.HEIC": b"xxxx"})
        s = ue.pruefen_zurueck(self.quelle, "", "", self.pc, [], art="zipalben", auspacken=os.path.join(self.tmp, "Ziel"))
        self.assertEqual([g for _f, g in s["alben"][0]["fehlt"]], [ue.T("grund", "format", endung="HEIC")])
        self.assertEqual(s["auspacken"], {})

    def test_mehrdeutig_bleibt_offen(self):
        """Zwei Fotos am PC mit gleicher Zeit und gleichem Bild: nichts zuordnen, nichts auspacken, melden"""
        import uebertragung as ue
        os.makedirs(os.path.join(self.pc, "2026"))
        original = self.foto(os.path.join(self.tmp, "IMG_1.png"), "2026:11:04 11:42:45", "iPhone SE", "a", png(1))
        for name in ("IMG_20261104_114245.png", "IMG_20261104_114245_1.png"):
            self.foto(os.path.join(self.pc, "2026", name), "2026:11:04 11:42:45", "iPhone SE", name, png(1))
        self.zip("Testalbum.zip", {"IMG_1.png": original})
        ziel = os.path.join(self.tmp, "Ziel")
        s = ue.pruefen_zurueck(self.quelle, "", "", self.pc, [], art="zipalben", auspacken=ziel)
        a = s["alben"][0]
        self.assertEqual((a["neu"], s["auspacken"], len(a["fehlt"])), ([], {}, 1))
        self.assertEqual(a["fehlt"][0][1], ue.T("grund", "mehrdeutig"))
        self.assertEqual(s["hinweise"], [za.T("zipalben", "mehrdeutig", anzahl=1)])

    def test_keine_kopien_wenn_alles_gefunden(self):
        """Punkt 2: Was über gleiche Bytes gefunden ist, wird nicht in den Temp-Ordner kopiert"""
        os.makedirs(os.path.join(self.pc, "2026"))
        original = self.foto(os.path.join(self.pc, "2026", "IMG_20261104_114245.png"), "2026:11:04 11:42:45", "iPhone SE", "a")
        self.zip("Testalbum.zip", {"IMG_1.png": original})
        kopiert = []
        self.addCleanup(setattr, za.ZipAlben, "_kopie", za.ZipAlben.__dict__["_kopie"])
        za.ZipAlben._kopie = staticmethod(lambda d, ziel, hoechstens=None: kopiert.append(d.name) or False)
        z = za.ZipAlben(self.quelle)
        erg = z.finden([os.path.join(self.pc, "2026", "IMG_20261104_114245.png")], auswahl=lambda n: False)
        self.assertEqual((len(erg), kopiert), (1, []))


class Ablauf(Grundlage):
    """„Album-ZIPs → Fotos“ von Anfang bis Ende: ZIP lesen, Fotos zuordnen, Album-Tags schreiben (ExifTool)."""

    def test_zips_nach_fotos(self):
        import subprocess
        import album_tags as at
        import uebertragung as ue
        from test_alben import PNG
        fotos = []
        inhalt = {}
        for i in range(3):
            p = self.am_pc(f"IMG_{i}.png", PNG)
            subprocess.run([*(at.EXIFTOOL or [at.exiftool_finden()]), "-overwrite_original", f"-XMP-dc:Title=Bild {i}", p],
                           check=True, capture_output=True)
            with open(p, "rb") as f:
                inhalt[f"IMG_{i}.png"] = f.read()
            fotos.append(p)
        self.zip("Wien 2019.zip", {n: inhalt[n] for n in ("IMG_0.png", "IMG_1.png")})
        self.zip("Nur im Download.zip", {"IMG_9.png": b"nicht am PC"})
        s = ue.pruefen_zurueck(self.quelle, "", "", self.pc, [], art="zipalben")
        alben = {a["name"]: a for a in s["alben"]}
        self.assertEqual(sorted(alben), ["Nur im Download", "Wien 2019"])
        wien = alben["Wien 2019"]
        self.assertEqual(sorted(f for f, _t, _i in wien["neu"]), fotos[:2])
        with self.assertRaises(db.NurLesen):
            ue.pruefen(self.quelle, "", "", self.pc, [], art="zipalben")
        wien["gewaehlt"] = True
        self.assertTrue(ue.schreiben_zurueck(s, os.path.join(self.tmp, "Sicherung")) and wien["fertig"])
        tags, _u = at.alben_lesen(fotos)
        self.assertEqual([tags[f] for f in fotos], [["Wien 2019"], ["Wien 2019"], []])
        s = ue.pruefen_zurueck(self.quelle, "", "", self.pc, [], art="zipalben")        # zweiter Lauf: schon da
        wien = {a["name"]: a for a in s["alben"]}["Wien 2019"]
        self.assertEqual((wien["da"], wien["neu"], wien["fehlt"]), (2, [], []))
        with self.assertRaises(Exception):                                                # nicht im Bilderordner
            ue.pruefen_zurueck(self.pc, "", "", self.pc, [], art="zipalben")


    def test_fehlende_auspacken(self):
        """Nutzer 22.12.2026: Was nicht im Bilderordner liegt, wird in einen gewählten Ordner ausgepackt (je Album ein
        Unterordner) und bekommt dort den Tag; was schon da ist, bekommt nur den Tag. Kein zweites Mal beim nächsten Lauf."""
        import subprocess
        import album_tags as at
        import uebertragung as ue
        from test_alben import PNG
        am_pc = self.am_pc("IMG_0.png", PNG)
        fremd = os.path.join(self.tmp, "IMG_9.png")
        with open(fremd, "wb") as f:
            f.write(PNG)
        subprocess.run([*(at.EXIFTOOL or [at.exiftool_finden()]), "-overwrite_original", "-XMP-dc:Title=nur im Download", fremd],
                       check=True, capture_output=True)
        with open(fremd, "rb") as f:
            nur_dort = f.read()
        self.zip("Wien 2019.zip", {"IMG_0.png": PNG, "unter/IMG_9.png": nur_dort})
        ziel = os.path.join(self.tmp, "Ausgepackt")
        os.makedirs(os.path.join(ziel, "Wien 2019"))
        with open(os.path.join(ziel, "Wien 2019", "IMG_9.png"), "wb") as f:     # anderes Foto mit gleichem Namen
            f.write(b"etwas anderes")
        s = ue.pruefen_zurueck(self.quelle, "", "", self.pc, [], art="zipalben", auspacken=ziel)
        wien = s["alben"][0]
        neu = sorted(f for f, _t, _i in wien["neu"])
        erwartet = os.path.join(ziel, "Wien 2019", "IMG_9 (2).png")
        self.assertEqual(neu, sorted([am_pc, erwartet]))
        self.assertEqual((wien["fehlt"], s["ziel"]), ([], ziel))
        self.assertFalse(os.path.exists(erwartet), "Prüfen packt nichts aus")
        wien["gewaehlt"] = True
        ue.schreiben_zurueck(s, os.path.join(self.tmp, "Sicherung"))
        self.assertTrue(wien["fertig"])
        self.assertEqual(s["ausgepackt_jetzt"], 1)
        tags, _u = at.alben_lesen([am_pc, erwartet])
        self.assertEqual((tags[am_pc], tags[erwartet]), (["Wien 2019"], ["Wien 2019"]))
        with open(os.path.join(ziel, "Wien 2019", "IMG_9.png"), "rb") as f:
            self.assertEqual(f.read(), b"etwas anderes", "Vorhandenes wird nie überschrieben")
        s = ue.pruefen_zurueck(self.quelle, "", "", self.pc, [], art="zipalben", auspacken=ziel)
        wien = s["alben"][0]
        self.assertEqual((wien["da"], wien["neu"], wien["fehlt"], s["auspacken"]), (2, [], [], {}), "zweiter Lauf: alles da")

    def test_auspacken_datum_name_und_namensvettern(self):
        """Punkte 6-8: Dateidatum aus der ZIP, für Windows verbotene Zeichen ersetzt, gleicher Name und gleiche Größe mit
        anderem Inhalt sind zwei Fotos"""
        import time
        import uebertragung as ue
        a, b = png(1), png(2)
        self.assertEqual(len(a), len(b))
        with zipfile.ZipFile(os.path.join(self.quelle, "A.zip"), "w") as z:
            z.writestr(zipfile.ZipInfo("IMG_1.png", (2019, 5, 11, 14, 3, 22)), a)
            z.writestr("IMG:2?.png", png(3))
        self.zip("B.zip", {"IMG_1.png": b})
        self.zip(" .zip", {"x.png": png(4)})
        ziel = os.path.join(self.tmp, "Ziel")
        s = ue.pruefen_zurueck(self.quelle, "", "", self.pc, [], art="zipalben", auspacken=ziel)
        self.assertEqual(sorted(x["name"] for x in s["alben"]), ["A", "B"], "„ .zip“ ergibt kein Album")
        self.assertTrue(any(" .zip" in h for h in s["hinweise"]))
        self.assertEqual(sorted(os.path.relpath(p, ziel) for p in s["auspacken"]),
                         [os.path.join("A", "IMG_1.png"), os.path.join("A", "IMG_2_.png"), os.path.join("B", "IMG_1.png")])
        self.assertEqual(sum(s["groessen"].values()), len(a) + len(b) + len(png(3)))
        for x in s["alben"]:
            x["gewaehlt"] = True
        ue.schreiben_zurueck(s, os.path.join(self.tmp, "Sicherung"))
        self.assertEqual(s["ausgepackt_jetzt"], 3)
        self.assertEqual(time.strftime("%Y-%m-%d %H:%M", time.localtime(os.path.getmtime(os.path.join(ziel, "A", "IMG_1.png")))),
                         "2019-05-11 14:03")

    def test_platz_reicht_nicht(self):
        """Punkt 4: vor dem Auspacken wird der freie Platz geprüft - nichts wird angefangen"""
        import sicherung as si
        import uebertragung as ue
        self.zip("A.zip", {"IMG_1.png": png(1)})
        ziel = os.path.join(self.tmp, "Ziel")
        s = ue.pruefen_zurueck(self.quelle, "", "", self.pc, [], art="zipalben", auspacken=ziel)
        s["alben"][0]["gewaehlt"] = True
        self.assertEqual(ue.platz_auspacken(s, [], self.tmp), (True, ""))
        neu = list(s["auspacken"])
        self.addCleanup(setattr, si, "PLATZ_RESERVE", si.PLATZ_RESERVE)
        reserve, si.PLATZ_RESERVE = si.PLATZ_RESERVE, 0
        brauch = 2 * sum(s["groessen"].values())                               # auspacken + sichern, ein Laufwerk
        frei_alt = si.freier_platz
        si.freier_platz = lambda ordner: brauch + 10
        vorhanden = os.path.join(self.pc, "da.png")
        with open(vorhanden, "wb") as f:
            f.write(b"x" * 11)
        self.assertTrue(ue.platz_auspacken(s, neu, os.path.join(self.tmp, "Sicherung"))[0])
        self.assertFalse(ue.platz_auspacken(s, neu, os.path.join(self.tmp, "Sicherung"), [vorhanden])[0],
                         "die Sicherung der vorhandenen Fotos zählt mit (Durchsicht 2, Punkt 7)")
        si.freier_platz, si.PLATZ_RESERVE = frei_alt, reserve
        self.addCleanup(setattr, si, "freier_platz", si.freier_platz)
        si.freier_platz = lambda ordner: si.PLATZ_RESERVE
        reicht, satz = ue.platz_auspacken(s, list(s["auspacken"]), os.path.join(self.tmp, "Sicherung"))
        self.assertFalse(reicht)
        self.assertIn(ue.T("platz_auspacken", "reicht_nicht", reserve=si.groesse_text(si.PLATZ_RESERVE)), satz)
        with self.assertRaises(si.PlatzFehlt):
            ue.schreiben_zurueck(s, os.path.join(self.tmp, "Sicherung"))
        self.assertFalse(os.path.exists(ziel))

    def test_ordnername(self):
        """Albumnamen aus Google-Exporten können Zeichen enthalten, die Windows in Ordnernamen nicht erlaubt
        (ZIP-Dateinamen unter Windows nicht - darum hier direkt geprüft)"""
        import uebertragung as ue
        self.assertEqual(ue._ordnername('Wien: 2019 / "Oper"?'), "Wien_ 2019 _ _Oper__")
        self.assertEqual(ue._ordnername("Ende. "), "Ende")
        self.assertEqual(ue._ordnername("..."), "_")
        self.assertEqual(ue._ordnername("NUL"), "_NUL")
        self.assertEqual(ue._dateiname("ordner/IMG:2?.JPG"), "IMG_2_.JPG")

    def test_ohne_ziel_wie_bisher(self):
        import uebertragung as ue
        self.zip("A.zip", {"IMG_9.png": bild(9)})
        s = ue.pruefen_zurueck(self.quelle, "", "", self.pc, [], art="zipalben")
        self.assertEqual((s["alben"][0]["neu"], len(s["alben"][0]["fehlt"]), s["auspacken"]), ([], 1, {}))


if __name__ == "__main__":
    unittest.main()
