"""Tests zur Durchsicht des ganzen Programms vom 23.12.2026 (Punkte 1 bis 7). Jeder Test zeigt den Fehler am alten Stand.

1  Sicherungsordner und Bilderordner ineinander: Die Sicherungskopien galten als Fotos und bekamen selbst die Tags.
2  Umbenennen, während Fotiqueta schreibt, dann „Stoppen“: Nextcloud war schon umbenannt, die Fotos nicht.
3  Fremdes Foto am geplanten Auspack-Platz bekam den Album-Tag.
4  Album-ZIP mit Passwort oder unbekanntem Packverfahren: „Programmfehler“.
5  Album-ZIP vom Mac: Umlaute in den Fotonamen verstümmelt.
6  Übergabe von Fotiqueta bei offener Rückfrage: Plan weg, „Ja“ führte zum Programmfehler.
7  „Liste zeigen“ blieb leer, wenn ein Foto auf einem anderen Laufwerk lag als der Bilderordner."""
import os
import struct
import time
import unittest

from basis import HIER  # noqa: F401  (legt die Suchpfade fest)
import album_tags as at
import dienst_basis as db
import sicherung as si
import stil
import test_uebergabe as tue
import test_umbenennen as tum
import test_zipalben as tza
import test_zurueck as tz
import uebergabe as ug
import uebertragung as ue
import zipalben as za

ECHTE_RUECKFRAGE = stil.rueckfrage                # die Fenster-Tests ersetzen sie durch eine stumme Fassung


class SicherungImBilderordner(tz.Zurueck):
    """Punkt 1"""
    for _n in [n for n in dir(tz.Zurueck) if n.startswith("test_")]:
        locals()[_n] = None

    def test_ueberschneidet(self):
        a, b = os.path.join(self.tmp, "Fotos"), os.path.join(self.tmp, "Fotos", "Sicherung")
        self.assertTrue(si.ueberschneidet(b, a))                 # Sicherung im Bilderordner
        self.assertTrue(si.ueberschneidet(a, b))                 # Bilderordner in der Sicherung
        self.assertTrue(si.ueberschneidet(a, a + os.sep))        # derselbe Ordner
        self.assertFalse(si.ueberschneidet(a + "2", a))          # nur gleicher Anfang im Namen
        self.assertFalse(si.ueberschneidet("", a) or si.ueberschneidet(a, ""))

    def _sicherung_ist(self, ordner):
        alt = si.ordner_finden
        self.addCleanup(setattr, si, "ordner_finden", alt)
        si.ordner_finden = lambda standard=False: ordner

    def test_plan_wird_abgelehnt(self):
        innen = os.path.join(self.wurzel, "Fotiqueta_Sicherung")
        for sich in (innen, os.path.dirname(self.wurzel)):       # darin und darüber
            self._sicherung_ist(sich)
            for pruefen in (self.pz, lambda: ue.pruefen(self.w.adresse, self.w.login, "x", self.wurzel, [])):
                with self.assertRaises(at.TagFehler) as e:
                    pruefen()
                self.assertIn(sich, str(e.exception))
        self._sicherung_ist(self.sich)                           # daneben: geht
        self.assertTrue(self.pz()["alben"])

    def test_schreiben_wird_abgelehnt(self):
        """Sicherungsordner nach dem Plan gewechselt („Standard“): Geschrieben wird nichts."""
        s = self.waehle(self.pz())
        vorher = [tz.md5(self.pfad(i)) for i in range(4)]
        innen = os.path.join(self.wurzel, "Fotiqueta_Sicherung")
        with self.assertRaises(si.SicherungFehler):
            ue.schreiben_zurueck(s, innen)
        self.assertEqual([tz.md5(self.pfad(i)) for i in range(4)], vorher)
        self.assertFalse(os.path.exists(innen))


class SicherungImBilderordnerFenster(tue.Fenster):
    """Punkt 1 im Fenster: Wahl des Bilderordners, Übergabe von Fotiqueta, Wahl des Sicherungsordners"""
    for _n in [n for n in dir(tue.Fenster) if n.startswith("test_")]:
        locals()[_n] = None

    def setUp(self):
        super().setUp()
        self.sich = os.path.join(self.b, "Fotiqueta_Sicherung")
        os.makedirs(self.sich)
        alt = self.n.sicherung.ordner_finden
        self.addCleanup(setattr, self.n.sicherung, "ordner_finden", alt)
        self.n.sicherung.ordner_finden = lambda standard=False: self.sich
        alt_dialog = self.n.filedialog.askdirectory
        self.addCleanup(setattr, self.n.filedialog, "askdirectory", alt_dialog)

    def test_bilderordner_ueber_der_sicherung(self):
        app = self.app_mit()
        self.n.filedialog.askdirectory = lambda **k: self.b
        app.ordner_waehlen()
        self.assertEqual(app.ordner.get(), self.a)               # bleibt beim bisherigen
        self.assertIn(self.sich, self.gefragt[0][0][1])
        self.n.filedialog.askdirectory = lambda **k: self.sich   # und der Sicherungsordner selbst
        app.ordner_waehlen()
        self.assertEqual((app.ordner.get(), len(self.gefragt)), (self.a, 2))

    def test_uebergabe(self):
        app = self.app_mit()
        app.uebergabe_anwenden(ug.bauen("fotiqueta", "albums", self.b, "hin"))
        self.assertEqual((app.verbindungen.aktiv["ordner"], app.ordner.get()), (self.a, self.a))
        self.assertIn(self.sich, self.gefragt[0][0][1])

    def test_sicherungsordner_ueber_dem_bilderordner(self):
        app = self.app_mit()
        self.n.filedialog.askdirectory = lambda **k: self.tmp    # self.a (Bilderordner) liegt darin
        self.assertEqual(app.sicherungsordner_waehlen(), self.n.T("sicherung_ueber_fotoordner"))
        self.n.filedialog.askdirectory = lambda **k: os.path.join(self.a, "2019")
        self.assertEqual(app.sicherungsordner_waehlen(), self.n.T("sicherung_im_fotoordner"))


class UmbenennenUndSchreibsperre(tum.Umbenennen):
    """Punkt 2: Die Sperre mit Fotiqueta gibt es nur unter Windows - hier ist sie nachgestellt („Fotiqueta schreibt gerade“)."""
    for _n in [n for n in dir(tum.Umbenennen) if n.startswith("test_")]:
        locals()[_n] = None

    def _fotiqueta_schreibt(self):
        alt = ue.Schreibsperre.__enter__
        self.addCleanup(setattr, ue.Schreibsperre, "__enter__", alt)
        self.gewartet = []

        def belegt(sperre):
            sperre.warten()
            self.gewartet.append(sorted(self.w.alben))           # Stand in Nextcloud, während gewartet wird
            if sperre.stopp():
                raise sperre.abbruch()
            return sperre
        ue.Schreibsperre.__enter__ = belegt

    def test_stoppen_beim_warten_aendert_nichts(self):
        s = self.stand()
        v = self.angaben("Fotos+Videos", "V", alben=["Reise/2019"])
        vorher = [tz.md5(self.v(i)) for i in range(3)]
        self._fotiqueta_schreibt()
        with self.assertRaises(at.Gestoppt):
            self.um(s, "Reise 2019", "2020", stopp=lambda: True)
        self.assertEqual(sorted(self.w.alben), ["Handy", "Karin", "Reise 2019"])     # Nextcloud nicht umbenannt
        self.assertEqual(self.angaben("Fotos+Videos", "V"), v)                       # Ordner-Angaben wie vorher
        self.assertEqual([tz.md5(self.v(i)) for i in range(3)], vorher)
        self.assertEqual(si.laeufe(self.sich), [])                                   # kein Lauf unter „Sicherungen“

    def test_gewartet_wird_vor_der_ersten_aenderung(self):
        s = self.stand()
        self._fotiqueta_schreibt()
        erg = self.um(s, "Reise 2019", "2020")[3]
        self.assertEqual(self.gewartet, [["Handy", "Karin", "Reise 2019"]])          # beim Warten hieß das Album noch wie vorher
        self.assertEqual((erg["nextcloud"], erg["fotos"], erg["rest"]), (True, 3, 0))
        self.assertEqual(self.tags_von(0), ["Orte/Wien", "Album/Karin", "Album/Reise/Reise 2020"])

    def test_nur_nextcloud_braucht_keine_sperre(self):
        self._fotiqueta_schreibt()
        self.assertTrue(self.um(self.stand(), "Handy", "Musik", stopp=lambda: True)[3]["nextcloud"])
        self.assertEqual(self.gewartet, [])

    def test_meldung_der_seite(self):
        """„gestoppt“ ist ein internes Kennzeichen und darf nicht als Text erscheinen."""
        import seite_umbenennen as su

        class Stumm:
            def __init__(self):
                self.text = None

            def configure(self, **k):
                self.text = k.get("text", self.text)

            def setzen(self, art, text):
                self.art, self.text = art, text

        class App:
            def fotos_geaendert(self, ausser=None):
                raise AssertionError("es wurde nichts geändert")
        seite = su.UmbenennenSeite.__new__(su.UmbenennenSeite)
        seite.app, seite.fortschritt, seite.meldung, seite.stand = App(), Stumm(), Stumm(), "Stand"
        seite._umbenannt({"name": "A", "fotos": []}, "B", None, None, "gestoppt")
        self.assertEqual((seite.meldung.art, seite.meldung.text), ("hinweis", su.T("gestoppt_vorher")))
        self.assertNotIn("gestoppt", seite.meldung.text)
        self.assertEqual(seite.stand, "Stand")                                       # die Liste gilt weiter


class FremdesFotoAmPlatz(tza.Grundlage):
    """Punkt 3: Zwischen „Plan erstellen“ und „Schreiben“ erscheint am geplanten Auspack-Platz eine Datei."""

    def _plan(self):
        import subprocess
        from test_alben import PNG
        self.et = at.EXIFTOOL or [at.exiftool_finden()]
        nur_dort = os.path.join(self.tmp, "IMG_9.png")
        with open(nur_dort, "wb") as f:
            f.write(PNG)
        subprocess.run([*self.et, "-overwrite_original", "-XMP-dc:Title=nur im Download", nur_dort], check=True, capture_output=True)
        with open(nur_dort, "rb") as f:
            self.album_foto = f.read()
        self.zip("Wien 2019.zip", {"IMG_9.png": self.album_foto})
        self.ziel = os.path.join(self.tmp, "Ausgepackt")
        s = ue.pruefen_zurueck(self.quelle, "", "", self.pc, [], art="zipalben", auspacken=self.ziel)
        self.wien = s["alben"][0]
        self.wien["gewaehlt"] = True
        self.geplant = self.wien["neu"][0][0]
        os.makedirs(os.path.dirname(self.geplant))
        return s, PNG

    def test_fremdes_foto_bekommt_keinen_tag(self):
        import subprocess
        s, png = self._plan()
        with open(self.geplant, "wb") as f:                      # ein ANDERES Foto mit demselben Namen
            f.write(png)
        subprocess.run([*self.et, "-overwrite_original", "-XMP-dc:Title=fremdes Foto", self.geplant], check=True, capture_output=True)
        vorher = tz.md5(self.geplant)
        ue.schreiben_zurueck(s, os.path.join(self.tmp, "Sicherung"))
        self.assertEqual(tz.md5(self.geplant), vorher)           # unverändert
        self.assertEqual(self.wien["fehler"], [(self.geplant, ue.T("grund", "platz_belegt"))])
        self.assertEqual((self.wien["fertig"], self.wien["dazu"], s["ausgepackt_jetzt"], s["sicherung"]), (False, 0, 0, None))
        # der nächste Plan weicht aus, wie bei jeder vorhandenen Datei gleichen Namens
        s = ue.pruefen_zurueck(self.quelle, "", "", self.pc, [], art="zipalben", auspacken=self.ziel)
        self.assertEqual([f for f, _t, _i in s["alben"][0]["neu"]], [os.path.join(self.ziel, "Wien 2019", "IMG_9 (2).png")])

    def test_dasselbe_foto_bekommt_den_tag(self):
        """Liegt dort genau das Album-Foto (gleiche Bytes), wird nicht noch einmal ausgepackt, aber getaggt."""
        s, _png = self._plan()
        with open(self.geplant, "wb") as f:
            f.write(self.album_foto)
        ue.schreiben_zurueck(s, os.path.join(self.tmp, "Sicherung"))
        self.assertEqual((self.wien["fertig"], self.wien["dazu"], s["ausgepackt_jetzt"]), (True, 1, 0))
        self.assertEqual(at.alben_lesen([self.geplant])[0][self.geplant], ["Wien 2019"])


def zip_aendern(pfad, kennzeichen_weg=0, kennzeichen_dazu=0, verfahren=None, ersetzen=None):
    """ZIP-Datei nachträglich verändern, wie sie Python nicht schreiben kann: Kennzeichen im Kopf jedes Eintrags (Bit 0 =
    Passwort, Bit 11 = Namen sind UTF-8), Packverfahren, oder Bytes ersetzen (alt, neu gleich lang)."""
    with open(pfad, "rb") as f:
        roh = bytearray(f.read())
    for kopf, wo in ((b"PK\x03\x04", 6), (b"PK\x01\x02", 8)):
        i = roh.find(kopf)
        while i != -1:
            wert = struct.unpack_from("<H", roh, i + wo)[0]
            struct.pack_into("<H", roh, i + wo, (wert & ~kennzeichen_weg) | kennzeichen_dazu)
            if verfahren is not None:
                struct.pack_into("<H", roh, i + wo + 2, verfahren)
            i = roh.find(kopf, i + 4)
    if ersetzen:
        alt, neu = ersetzen
        assert len(alt) == len(neu) and alt in roh
        roh = roh.replace(alt, neu)
    with open(pfad, "wb") as f:
        f.write(roh)


class AlbumZips(tza.Grundlage):
    """Punkte 4 und 5"""

    def plan(self, **mehr):
        return ue.pruefen_zurueck(self.quelle, "", "", self.pc, [], art="zipalben", **mehr)

    def test_zip_mit_passwort(self):
        from test_alben import PNG
        self.am_pc("IMG_1.png", b"x" * len(PNG))                 # gleiche Größe: vorher wurde hier verglichen -> Programmfehler
        zip_aendern(self.zip("Urlaub.zip", {"IMG_1.png": PNG, "IMG_2.png": PNG + b"2"}), kennzeichen_dazu=1)
        with self.assertRaises(db.DienstFehler) as e:            # nichts Lesbares: Meldung mit Grund, kein Programmfehler
            self.plan()
        hinweis = za.T("zipalben", "zip_passwort", name="Urlaub.zip", anzahl=2)
        self.assertIn(hinweis, str(e.exception))
        self.zip("Wien 2019.zip", {"IMG_3.png": PNG + b"3"})     # daneben ein lesbares Album: Es geht normal weiter
        s = self.plan(auspacken=os.path.join(self.tmp, "Ziel"))
        self.assertEqual([a["name"] for a in s["alben"]], ["Wien 2019"])
        self.assertEqual(s["hinweise"], [hinweis])

    def test_unbekanntes_packverfahren(self):
        from test_alben import PNG
        self.am_pc("IMG_1.png", b"x" * len(PNG))
        zip_aendern(self.zip("Urlaub.zip", {"IMG_1.png": PNG}), verfahren=9)         # 9 = Deflate64
        self.zip("Wien 2019.zip", {"IMG_3.png": PNG + b"3"})
        s = self.plan()
        self.assertEqual([a["name"] for a in s["alben"]], ["Wien 2019"])
        self.assertEqual(s["hinweise"], [za.T("zipalben", "zip_verfahren", name="Urlaub.zip", anzahl=1)])

    def test_beschaedigte_zip(self):
        """Inhalt passt nicht zur Prüfsumme der ZIP: je Foto ein verständlicher Grund, kein Abbruch und kein Rohtext."""
        from test_alben import PNG
        self.am_pc("anders.png", b"y" * len(PNG))                # gleiche Größe: Das Foto in der ZIP wird zum Vergleich gelesen
        zip_aendern(self.zip("Wien 2019.zip", {"IMG_1.png": PNG}), ersetzen=(PNG[-12:], b"\0" * 12))
        ziel = os.path.join(self.tmp, "Ziel")
        s = self.plan(auspacken=ziel)
        wien = s["alben"][0]
        wien["gewaehlt"] = True
        ue.schreiben_zurueck(s, os.path.join(self.tmp, "Sicherung"))
        geplant = os.path.join(ziel, "Wien 2019", "IMG_1.png")
        self.assertEqual(wien["fehler"], [(geplant, ue.T("grund", "nicht_ausgepackt", art="BadZipFile"))])
        self.assertFalse(os.path.exists(geplant) or os.path.exists(geplant + ".teil"))

    def test_namen_vom_mac(self):
        """UTF-8-Namen ohne das Kennzeichen dafür (Mac): vorher „F├╢hn ├╝ber ├æand├║.png“"""
        from test_alben import PNG
        zip_aendern(self.zip("Österreich.zip", {"Föhn über Ñandú.png": PNG}), kennzeichen_weg=0x800)
        ziel = os.path.join(self.tmp, "Ziel")
        s = self.plan(auspacken=ziel)
        album = s["alben"][0]
        geplant = os.path.join(ziel, "Österreich", "Föhn über Ñandú.png")
        self.assertEqual([f for f, _t, _i in album["neu"]], [geplant])
        album["gewaehlt"] = True
        ue.schreiben_zurueck(s, os.path.join(self.tmp, "Sicherung"))
        self.assertEqual((album["fertig"], os.listdir(os.path.dirname(geplant))), (True, ["Föhn über Ñandú.png"]))

    def test_namen_in_cp437_bleiben(self):
        """Echte CP437-Namen (ältere Windows-Programme) sind kein gültiges UTF-8 und werden gelesen wie bisher."""
        from test_alben import PNG
        zip_aendern(self.zip("Alt.zip", {"F#hn.png": PNG}), ersetzen=(b"F#hn.png", "Föhn.png".encode("cp437")))
        leser = self.leser()
        leser.anmelden()
        self.assertEqual(list(leser.album_inhalt("Alt").values()), ["Föhn.png"])


class UebergabeBeiOffenerRueckfrage(tue.Fenster):
    """Punkt 6: Fotiqueta schickt einen Ordner, während im Import-Assistenten die Rückfrage vor dem Schreiben offen ist."""
    for _n in [n for n in dir(tue.Fenster) if n.startswith("test_")]:
        locals()[_n] = None

    def _plan(self, app):
        foto = os.path.join(self.a, "x.jpg")
        with open(foto, "wb") as f:
            f.write(b"x" * 10)
        imp = app.seiten["zurueck"]
        imp.stand = {"zurueck": True, "wolke": object(), "version": "x", "ordner": self.a, "fotos": 1, "online": [], "unlesbar": [],
                     "ohne": 0, "mit": 1, "auspacken": {}, "ziel": None, "ausgepackt": {}, "groessen": {}, "hinweise": [],
                     "alben": [{"name": "Alb", "schluessel": "Alb", "lang": False, "unklar": False, "gibt_es": True, "gesamt": 1,
                                "da": 0, "neu": [(foto, None, 1)], "fehlt": [], "fehler": [], "dazu": 0, "fertig": False,
                                "gewaehlt": True, "fotos": [1]}]}
        return imp

    def _laufen(self, sekunden, bis=lambda: False):
        ende = time.time() + sekunden
        while time.time() < ende and not bis():
            self.root.update()
            time.sleep(0.02)

    def test_uebergabe_wartet_bis_die_rueckfrage_zu_ist(self):
        self.n.S.rueckfrage = ECHTE_RUECKFRAGE                   # diesmal mit dem echten Fenster
        app = self.app_mit()
        app.zeige("zurueck")
        imp = self._plan(app)
        stand = imp.stand
        imp.gehe("schreiben")
        fehler, gesehen = [], {}
        self.root.report_callback_exception = lambda *a: fehler.append(f"{a[0].__name__}: {a[1]}")

        def uebergabe():                                         # die Rückfrage „Album-Tags schreiben?“ ist jetzt offen
            gesehen["offen"] = bool(self.root.rueckfrage.winfo_exists())
            ug.ablegen(ug.bauen("fotiqueta", "albums", self.a, "hin"), "albums")

        def nachsehen():                                         # gut 1,5 s später: Die Übergabe liegt noch im Eingang
            gesehen["wartet"] = (os.path.exists(ug.eingang("albums")), app.seite, imp.stand is stand)
            self.root.rueckfrage.nein.invoke()
        self.root.after(1300, uebergabe)
        self.root.after(3200, nachsehen)
        imp.starten()
        self._laufen(8, lambda: "wartet" in gesehen and app.seite == "hin")
        self.assertEqual(gesehen, {"offen": True, "wartet": (True, "zurueck", True)})
        self.assertEqual((app.seite, os.path.exists(ug.eingang("albums")), fehler), ("hin", False, []))

    def test_start_nur_mit_dem_plan_der_rueckfrage(self):
        app = self.app_mit()
        imp = self._plan(app)
        stand, los = imp.stand, []
        imp._los = lambda: los.append(1)
        imp._rueckfrage = lambda platz: True
        imp._nach_rueckfrage({"anderer": "Plan"}, [])            # der Plan wurde ersetzt, bevor die Rückfrage kam
        self.assertEqual(los, [])

        def verwerfen(platz):                                    # ... oder während sie offen war
            imp.stand = None
            return True
        imp._rueckfrage = verwerfen
        imp._nach_rueckfrage(stand, [])
        self.assertEqual(los, [])
        imp.stand, imp._rueckfrage = stand, lambda platz: True   # unverändert: Es geht los
        imp._nach_rueckfrage(stand, [])
        self.assertEqual(los, [1])


class ListeZeigen(unittest.TestCase):
    """Punkt 7"""

    def test_listenpfad(self):
        import ntpath
        import posixpath
        import seite_alben as sa
        ordner = "D:\\Fotos"
        self.assertEqual(sa.listenpfad("D:\\Fotos\\2019\\a.jpg", ordner, ntpath), "2019\\a.jpg")
        self.assertEqual(sa.listenpfad("E:\\Import\\Wien\\a.jpg", ordner, ntpath), "E:\\Import\\Wien\\a.jpg")    # anderes Laufwerk
        self.assertEqual(sa.listenpfad("D:\\Import\\Wien\\a.jpg", ordner, ntpath), "D:\\Import\\Wien\\a.jpg")    # daneben
        self.assertEqual(sa.listenpfad("D:\\Fotos\\..x\\a.jpg", ordner, ntpath), "..x\\a.jpg")                    # Name mit Punkten
        self.assertEqual(sa.listenpfad("/f/2019/a.jpg", "/f", posixpath), "2019/a.jpg")
        self.assertEqual(sa.listenpfad("/g/a.jpg", "/f", posixpath), "/g/a.jpg")


if __name__ == "__main__":
    unittest.main()
