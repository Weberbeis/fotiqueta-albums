"""Code-Prüfung vom 30.12.2026: jeder Fall wurde zuerst nachgestellt. Alles in Testordnern, ohne Server."""
import os
import shutil
import sys
import tempfile
import tkinter as tk
import unittest
import zipfile
from unittest import mock

HIER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HIER)
sys.path.insert(0, os.path.join(HIER, "tests"))
import album_tags as at                              # noqa: E402
import sicherung as si                               # noqa: E402
import sprache                                       # noqa: E402
import stil as S                                     # noqa: E402
import takeout as to                                 # noqa: E402
import uebertragung as ue                            # noqa: E402
import zipalben as za                                # noqa: E402

BILD = os.path.join(HIER, "tests", "daten", "klein.jpg")


class Ordner(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, si.lang_pfad(self.tmp), ignore_errors=True)      # auch Pfade über 260 Zeichen
        self.pc = os.path.join(self.tmp, "fotos")
        os.makedirs(self.pc)
        alt = at.EXIFTOOL
        at.EXIFTOOL = [os.environ.get("EXIFTOOL_TEST") or at.exiftool_finden()]
        self.addCleanup(setattr, at, "EXIFTOOL", alt)
        for klasse in (to.Takeout, za.ZipAlben):     # gemerkte Zuordnungen nie in die echten Einstellungen
            p = mock.patch.object(klasse, "_speicher_datei", lambda _s: os.path.join(self.tmp, "merken.json"))
            p.start()
            self.addCleanup(p.stop)

    def foto(self, *teile, mehr=b"", wo=None):
        p = os.path.join(wo or self.pc, *teile)
        os.makedirs(si.lang_pfad(os.path.dirname(p)), exist_ok=True)
        with open(BILD, "rb") as q, open(si.lang_pfad(p), "wb") as z:
            z.write(q.read() + mehr)
        return p


class Fotos(Ordner):
    def test_papierkorb_im_bilderordner_zaehlt_nicht(self):
        """Der Bilderordner ist ein ganzes Laufwerk („$RECYCLE.BIN“) oder eine digiKam-Sammlung („.dtrash“)"""
        da = self.foto("Trash-Party", "da.jpg")
        for teile in (("$RECYCLE.BIN", "S-1-5", "$R1.jpg"), (".dtrash", "files", "b.jpg"), (".Trash-1000", "files", "a.jpg"),
                      ("System Volume Information", "c.jpg")):
            self.foto(*teile)
        self.assertEqual(at.fotos_suchen(self.pc), ([da], []))
        direkt = os.path.join(self.pc, ".dtrash", "files")           # selbst gewählt gilt der Ordner
        self.assertEqual(len(at.fotos_suchen(direkt)[0]), 1)

    def test_ein_gesperrtes_foto_bricht_den_plan_nicht_ab(self):
        f, g, echt = self.foto("a.jpg"), self.foto("b.jpg", mehr=b"1"), to.sha1_datei
        with zipfile.ZipFile(os.path.join(self.tmp, "Wien.zip"), "w") as z:
            z.write(f, "a.jpg")
            z.write(g, "b.jpg")

        def gesperrt(p):
            if p.endswith("a.jpg"):
                raise PermissionError(13, "gesperrt")
            return echt(p)
        with mock.patch.object(to, "sha1_datei", gesperrt):
            s = ue.pruefen_zurueck(os.path.join(self.tmp, "Wien.zip"), "", "", self.pc, [], art="zipalben",
                                   auspacken=os.path.join(self.pc, "Import"))
        self.assertEqual(sorted(x[0] for x in s["alben"][0]["neu"]), [f, g])      # gefunden, nicht noch einmal ausgepackt
        self.assertEqual(s["auspacken"], {})

    def test_import_findet_fotos_mit_sehr_langem_pfad(self):
        """Unter Windows echte Pfade über 260 Zeichen, am PC und in der Quelle"""
        tief = ["x" * 60] * 5
        f = self.foto(*tief, "IMG_1.jpg")
        self.assertGreater(len(f), 300)
        with zipfile.ZipFile(os.path.join(self.tmp, "Wien.zip"), "w") as z:
            z.write(BILD, "anders.jpg")              # nur an den Bytes zu erkennen
        self.foto("Takeout", "Google Fotos", "Wien", "IMG_1.jpg", wo=os.path.join(self.tmp, "export", *tief))
        self.foto("Wien", "IMG_1.jpg", wo=os.path.join(self.tmp, "alben", *tief))
        for leser in (za.ZipAlben(os.path.join(self.tmp, "Wien.zip")), to.Takeout(os.path.join(self.tmp, "export")),
                      za.ZipAlben(os.path.join(self.tmp, "alben", *tief))):
            leser.anmelden()
            self.assertEqual(leser.alben(), ["Wien"])
            gefunden = leser.finden([f])[f]
            self.assertIsInstance(gefunden, to.db.Fundstelle, leser.quelle)
            self.assertIn(gefunden.id, leser.album_inhalt("Wien"))

    def test_import_fragt_immer_mit_der_langen_schreibweise(self):
        """Derselbe Fall auf jedem System nachgestellt: „normal“ gibt es nicht, nur über sicherung.lang_pfad ist es lesbar"""
        normal, echt = os.path.join(self.tmp, "normal"), os.path.join(self.tmp, "lang")
        for teile in (("fotos", "a.jpg"), ("export", "Takeout", "Google Fotos", "Wien", "a.jpg"), ("alben", "Wien", "a.jpg")):
            self.foto(*teile, wo=echt)
        with zipfile.ZipFile(os.path.join(echt, "alben", "Graz.zip"), "w") as z:
            z.write(BILD, "anders.jpg")
        f = os.path.join(normal, "fotos", "a.jpg")
        with mock.patch.object(to, "_lang_pfad", lambda p: echt + p[len(normal):] if p.startswith(normal) else p):
            for leser, alben in ((za.ZipAlben(os.path.join(normal, "alben")), ["Graz", "Wien"]), (to.Takeout(os.path.join(normal, "export")), ["Wien"]),
                                 (za.ZipAlben(os.path.join(normal, "alben", "Graz.zip")), ["Graz"])):
                leser.anmelden()
                self.assertEqual(leser.alben(), alben)
                self.assertIsInstance(leser.finden([f])[f], to.db.Fundstelle, leser.quelle)
                self.assertFalse(leser.liegt_in(os.path.join(normal, "fotos")))
                ziel = os.path.join(self.tmp, f"{len(alben)}_{leser.art}.jpg")
                leser.auspacken(next(iter(leser.album_inhalt(alben[0]))), ziel)
                self.assertEqual(os.path.getsize(ziel), os.path.getsize(BILD))
                leser.schliessen()


class Kopfzeile(unittest.TestCase):
    def test_im_kleinsten_fenster_ist_alles_zu_sehen(self):
        import Nextcloud_Alben as n
        self.addCleanup(sprache.setzen, "de")
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for code in ("de", "en", "es"):
            sprache.setzen(code)
            with mock.patch.object(n.merker, "DATEI", os.path.join(tmp.name, code, "e.json")), \
                    mock.patch.object(n.App, "verbindung_proben"), mock.patch.object(n.App, "exiftool_pruefen"):
                root = tk.Tk()
                app = n.App(root, konten=[])
                try:
                    app.verbindungen.aufnehmen(None, "Zuhause", "https://cloud.example.com", "anna", "x", False)
                    app.verbunden("34.0.6")
                    S.schild(app.et_schild, sprache.text("haupt", "schild", "exiftool", version="13.68"), "ok")
                    app.auffrischen()
                    root.geometry(f"{root.minsize()[0]}x{root.minsize()[1]}+0+0")
                    for _ in range(5):
                        root.update()
                    if root.winfo_width() < root.winfo_screenwidth() - S.px(40):      # sehr kleiner Bildschirm: dann geht es nicht
                        links = app.et_schild.master.winfo_children()[-1].winfo_children()
                        self.assertEqual(len(links), 3)
                        rand = root.winfo_rootx() + root.winfo_width()
                        for w in (app.et_schild, app.nc_schild, *([app.k_fotiqueta] if app.k_fotiqueta.winfo_manager() else []), *links,
                                  app.k_ordner, app.k_verwalten):
                            text = f"{code}: {w.cget('text')}"
                            self.assertGreaterEqual(w.winfo_width(), w.winfo_reqwidth(), text)
                            self.assertLessEqual(w.winfo_rootx() + w.winfo_width(), rand, text)
                finally:
                    app._zerstoeren()


if __name__ == "__main__":
    unittest.main()
