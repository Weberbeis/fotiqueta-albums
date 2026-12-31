"""Tests zu den Punkten der Code-Prüfung vom 18.12.2026 (aus dem Fotiqueta-Chat)."""
import json
import os
import unittest

from test_umbenennen import Umbenennen
from nachgestellter_server import PASSWORT
import album_schreiben as asch
import nc_schnittstelle as nc
import ordner_angaben as oa
import sicherung as si
import uebertragung as ue


class Pruefpunkte(Umbenennen):
    for _n in [n for n in dir(Umbenennen) if n.startswith("test_")]:
        locals()[_n] = None

    def zugang(self):
        return self.w.adresse, self.w.login, PASSWORT

    def test_1_lauf_ordner_nie_mitbenutzen(self):
        """Hat Fotiqueta in derselben Sekunde einen Lauf angelegt, bekommt unserer „_2“ - der fremde bleibt unberührt"""
        lauf = si.Lauf(self.sich, self.bilder, "x", "Test")
        fremd = lauf.ordner
        os.makedirs(fremd)
        with open(os.path.join(fremd, "lauf.json"), "w", encoding="utf-8") as f:
            json.dump({"art": "Fotos taggen", "id": os.path.basename(fremd)}, f)
        lauf.sichern(self.v(0))
        lauf.beenden()
        self.assertEqual(lauf.ordner, fremd + "_2")
        self.assertEqual(lauf.kopf["id"], os.path.basename(fremd) + "_2")
        with open(os.path.join(fremd, "lauf.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f)["art"], "Fotos taggen")
        self.assertFalse(os.path.exists(os.path.join(fremd, "lauf.jsonl")))
        with open(os.path.join(lauf.ordner, "lauf.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f)["id"], os.path.basename(lauf.ordner))

    def test_3_angaben_ueber_dem_bilderordner(self):
        """Runde 2, Punkt 2: Angaben über dem Bilderordner gelten auch für Nachbarordner. Der alte Name kommt wie in Fotiqueta
        nach „alben_entfernt“, dann nimmt Fotiqueta ihn dort beim nächsten Lauf heraus. Zurücknehmen dreht es um."""
        oben = os.path.dirname(self.wurzel)
        p = os.path.join(oben, oa.DATEI)
        with open(p, "w", encoding="utf-8") as f:
            json.dump({"alben": ["Karin", "Reise"], "alben_entfernt": ["Karl", "Alt"], "tags": ["x"]}, f)
        self.addCleanup(lambda: os.path.exists(p) and os.remove(p))
        self.assertEqual(self.um(self.stand(), "Karin", "Karl")[3]["angaben"], 1)
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        self.assertEqual((d["alben"], d["alben_entfernt"], d["tags"]), (["Karl", "Reise"], ["Alt", "Karin"], ["x"]))
        self.assertEqual(ue.zuruecknehmen(self.sich, {si.laeufe(self.sich)[0]["id"]}, self.zugang())[2], [])
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        self.assertEqual((d["alben"], d["alben_entfernt"]), (["Karin", "Reise"], ["Alt", "Karl"]))

    def test_r2_7_spaeterer_lauf_scheitert(self):
        """Mehrere Läufe: Geht ein älterer nicht, sind die neueren schon zurück - das wird gemeldet, nicht „nichts geändert“"""
        self.um(self.stand(), "Karin", "Karl")
        self.um(self.stand(), "Reise 2019", "Meer")
        alt, neu = sorted(x["id"] for x in si.laeufe(self.sich))
        p = os.path.join(self.sich, "Laeufe", alt, "lauf.json")
        with open(p, encoding="utf-8") as f:
            kopf = json.load(f)
        kopf["zurueckgenommen"] = "2026-01-01 00:00:00"
        with open(p, "w", encoding="utf-8") as f:
            json.dump(kopf, f)
        n, fotos, fehler = si.mehrere_zuruecknehmen(self.sich, [alt, neu])
        self.assertEqual((n, len(fotos), fehler[0][0]), (1, 3, "Lauf"))
        with self.assertRaises(si.SicherungFehler):                          # nur der eine: wirklich nichts geändert
            si.mehrere_zuruecknehmen(self.sich, [alt])

    def test_r2_8_zahlen_bleiben_text(self):
        import subprocess
        import album_tags as at
        with open(os.path.join(self.tmp, "z.args"), "w", encoding="utf-8") as f:
            f.write("\n".join(["-overwrite_original", "-XMP:Subject=24.10", "-XMP:Subject=007", "-XMP-digiKam:TagsList=Album/24.10", self.v(1)]))
        subprocess.run([*(at.EXIFTOOL or [at.exiftool_finden()]), "-charset", "filename=utf8", "-@", os.path.join(self.tmp, "z.args")],
                       check=True, capture_output=True)
        meta = asch.lesen([self.v(1)])[self.v(1)]
        self.assertEqual(meta["Subject"], ["24.10", "007"])
        self.assertIn("Album/24.10", meta["TagsList"])
        import json as j
        self.assertEqual(j.loads('[{"Subject": [24.10, 7]}]', parse_float=str, parse_int=str)[0]["Subject"], ["24.10", "7"])

    def test_4_abbruch_beim_ersten_foto(self):
        """Kein Platz schon beim ersten Foto: Nextcloud ist umbenannt, der Lauf nimmt es trotzdem zurück"""
        self.addCleanup(setattr, si, "PLATZ_RESERVE", si.PLATZ_RESERVE)
        si.PLATZ_RESERVE = 10 ** 18
        erg = self.um(self.stand(), "Karin", "Karl")[3]
        self.assertEqual((erg["nextcloud"], erg["fotos"], erg["rest"]), (True, 0, 3))
        self.assertTrue(erg["abbruch"])
        lauf = si.laeufe(self.sich)
        self.assertEqual((len(lauf), lauf[0]["fotos"]), (1, []))
        si.PLATZ_RESERVE = 0
        self.assertEqual(ue.zuruecknehmen(self.sich, {lauf[0]["id"]}, self.zugang())[2], [])
        self.assertTrue("Karin" in self.w.alben and "Karl" not in self.w.alben)

    def test_bericht_fuers_abschlussfenster(self):
        oben = os.path.join(self.wurzel, oa.DATEI)
        with open(oben, "w", encoding="utf-8") as f:
            json.dump({"alben": ["Karin"]}, f)
        self.addCleanup(lambda: os.path.exists(oben) and os.remove(oben))
        self.um(self.stand(), "Karin", "Karl")
        bericht = {}
        erg = ue.zuruecknehmen(self.sich, {si.laeufe(self.sich)[0]["id"]}, self.zugang(), bericht=bericht)
        self.assertEqual((erg[0], len(erg[1]), erg[2]), (1, 3, []))
        self.assertEqual(bericht, {"alben": [("Karl", "Karin")], "angaben": 1})

    def test_4_fehler_in_nextcloud_hinterlaesst_keinen_lauf(self):
        self.w.stoerung = {"MOVE": 403}                                   # Nextcloud lehnt ab: nichts geändert
        self.addCleanup(setattr, self.w, "stoerung", {})
        with self.assertRaises(nc.NcFehler):
            self.um(self.stand(), "Karin", "Karl")
        self.assertEqual(si.laeufe(self.sich), [])
        self.assertFalse(os.listdir(os.path.join(self.sich, "Laeufe")))

    def test_5_sicherung_bleibt_wenn_trotz_fehler_geschrieben(self):
        echt = asch.schreiben
        self.addCleanup(setattr, asch, "schreiben", echt)

        def geschrieben_aber_fehler(foto, felder, _alt=None):
            echt(foto, felder)
            raise asch.SchreibFehler("Warnung")
        asch.schreiben = geschrieben_aber_fehler
        erg = self.um(self.stand(), "Karin", "Karl")[3]
        self.assertEqual(len(erg["fehler"]), 3)
        self.assertEqual(len(si.laeufe(self.sich)[0]["fotos"]), 3)       # alle Sicherungen da

        def nichts_geschrieben(foto, felder, _alt=None):
            raise asch.SchreibFehler("nein")
        asch.schreiben = nichts_geschrieben
        self.um(self.stand(), "Karl", "Konrad")
        self.assertEqual(si.laeufe(self.sich)[0]["fotos"], [])           # unverändert: Sicherungen verworfen

    def test_8_groesse_anders_gilt_als_nicht_in_nextcloud(self):
        schluessel = ("Fotos+Videos", "V", "0.png")
        i, _g, b = self.w.dateien[schluessel]
        self.w.dateien[schluessel] = (i, 999999, b)                       # gleicher Name, andere Datei
        a = self.album(self.stand(), "Karin")
        s = self.stand()
        karin = next(x for x in s["alben"] if x["name"] == "Karin")
        self.assertEqual([os.path.basename(f) for f, _g in karin["fehlt"]], ["0.png"])
        self.assertEqual(len(karin["neu"]), 2)
        self.assertTrue(a)


class Kleinigkeiten(unittest.TestCase):
    def test_r2_5_sicherungsordner_von_fotiqueta(self):
        import tempfile
        import merker
        with tempfile.TemporaryDirectory() as t:
            alt = {k: os.environ.get(k) for k in ("APPDATA", "HOME", "USERPROFILE")}
            self.addCleanup(lambda: [os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v) for k, v in alt.items()])
            self.addCleanup(setattr, merker, "DATEI", merker.DATEI)
            os.environ.update(APPDATA=os.path.join(t, "AppData"), HOME=t, USERPROFILE=t)
            merker.DATEI = os.path.join(t, "einstellungen.json")
            self.assertEqual(si.ordner_finden(), os.path.join(t, "Nextcloud-Alben_Sicherung"))   # kein Fotiqueta
            self.assertIsNone(si.anderer_als_fotiqueta())
            os.makedirs(os.path.join(t, "AppData", "Fotiqueta"))
            fq = os.path.join(t, "Fotiqueta Sicherung")
            with open(os.path.join(t, "AppData", "Fotiqueta", "gui_einstellungen.json"), "w", encoding="utf-8") as f:
                json.dump({"SICHERUNG_ORDNER": fq}, f)
            self.assertEqual((si.ordner_finden(), si.ordner_finden(standard=True)), (fq, fq))
            self.assertIsNone(si.anderer_als_fotiqueta())
            merker.merken("sicherungsordner", os.path.join(t, "eigen"))
            self.assertEqual((si.ordner_finden(), si.anderer_als_fotiqueta()), (os.path.join(t, "eigen"), fq))


    def test_7_ipv6(self):
        self.assertEqual(nc.server_adresse("https://[::1]:8443/index.php/apps/photos"), "https://[::1]:8443")
        self.assertEqual(nc.server_adresse("[2001:db8::1]"), "https://[2001:db8::1]")
        self.assertEqual(nc.server_adresse("cloud.example.com/"), "https://cloud.example.com")

    def test_2_nur_ein_fenster(self):
        import Nextcloud_Alben as n
        if os.name != "nt":
            self.assertFalse(n.schon_offen("Local\\Test"))
            return
        name = f"Local\\Fotiqueta-Albums-Test-{os.getpid()}"
        self.assertFalse(n.schon_offen(name))
        self.assertTrue(n.schon_offen(name))

    def test_5_inhalt_vergleichen(self):
        import tempfile
        with tempfile.TemporaryDirectory() as t:
            a, b = os.path.join(t, "a.png"), os.path.join(t, "b.png")
            for p, inhalt in ((a, b"x" * 10), (b, b"x" * 10)):
                with open(p, "wb") as f:
                    f.write(inhalt)
            self.assertTrue(ue._inhalt_gleich(a, b))
            zeit = os.stat(b).st_mtime_ns
            with open(b, "wb") as f:
                f.write(b"y" * 10)                                         # gleich groß, anderer Inhalt
            os.utime(b, ns=(zeit, zeit))                                   # gleiches Datum wie beim Schreiben mit -P
            self.assertFalse(ue._inhalt_gleich(a, b))
            self.assertFalse(ue._inhalt_gleich(a, os.path.join(t, "fehlt.png")))


if __name__ == "__main__":
    unittest.main()
