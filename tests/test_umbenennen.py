"""Tests: Alben auflisten und umbenennen, Läufe zurücknehmen, mehrere Verbindungen."""
import json
import os
import shutil
import tempfile
import threading
import unittest

from test_zurueck import Zurueck, md5
import album_schreiben as asch
import album_tags as at
import merker
import nc_schnittstelle as nc
import sicherung as si
import tresor
import uebertragung as ue
import verbindungen as vb
from nachgestellter_server import PASSWORT


class Umbenennen(Zurueck):
    for _n in [n for n in dir(Zurueck) if n.startswith("test_")]:
        locals()[_n] = None

    def setUp(self):
        super().setUp()
        self.tags = [self.bild(f"V/{i}.png", "Orte/Wien", "Album/Reise/Reise 2019", "Album/Karin") for i in range(3)]
        self.w.alben.update({"Reise 2019": {i: "x" for i in self.tags}, "Karin": {}})

    def stand(self):
        return ue.pruefen(self.w.adresse, self.w.login, PASSWORT, self.wurzel, [])

    def v(self, i):
        return os.path.join(self.bilder, "V", f"{i}.png")

    def tags_von(self, i):
        return asch.lesen([self.v(i)])[self.v(i)]["TagsList"]

    def album(self, s, name):
        return next(a for a in ue.albenliste(s) if a["name"] == name)

    def um(self, s, alt, neu, **k):
        a = self.album(s, alt)
        name, schl, _h = ue.neuer_name(s, a, neu)
        return a, name, schl, ue.umbenennen(s, a, name, schl, self.sich, **k)

    def test_liste(self):
        erg = [(a["name"], len(a["fotos"]), a["gesamt"]) for a in ue.albenliste(self.stand())]
        self.assertEqual(erg, [("Handy", 0, 4), ("Karin", 3, 0), ("Reise 2019", 3, 3)])

    def test_beides_und_zuruecknehmen(self):
        vorher, s = [md5(self.v(i)) for i in range(3)], self.stand()
        self.w.protokoll.clear()
        a, name, schl, erg = self.um(s, "Reise 2019", "2020")                        # Unteralbum: Oberalbum bleibt vorn
        self.assertEqual((name, schl), ("Reise 2020", "Reise/Reise 2020"))
        self.assertEqual((erg["nextcloud"], erg["fotos"], erg["rest"]), (True, 3, 0))
        self.assertEqual(self.w.alben["Reise 2020"], {i: "x" for i in self.tags})    # Fotos bleiben im Album
        self.assertNotIn("Reise 2019", self.w.alben)
        self.assertEqual([p[0] for p in self.w.protokoll if p[0] not in ("GET", "PROPFIND")], ["MOVE"])
        self.assertEqual(self.tags_von(0), ["Orte/Wien", "Album/Karin", "Album/Reise/Reise 2020"])
        neu = [(x["name"], len(x["fotos"]), x["gesamt"]) for x in ue.albenliste(ue.umbenannt(s, a, name, schl))]
        self.assertEqual(neu, [(x["name"], len(x["fotos"]), x["gesamt"]) for x in ue.albenliste(self.stand())])
        lauf, = si.laeufe(self.sich)
        self.assertEqual((len(lauf["fotos"]), lauf["vorgang"]), (3, "„Reise 2019“ in „Reise 2020“ umbenannt"))
        self.assertEqual(si.zuruecknehmen(self.sich, lauf["id"]), (3, []))
        self.assertEqual([md5(self.v(i)) for i in range(3)], vorher)
        self.assertTrue(si.laeufe(self.sich)[0]["zurueckgenommen"])
        with self.assertRaises(si.SicherungFehler):
            si.zuruecknehmen(self.sich, lauf["id"])

    def angaben(self, *teile, **werte):
        p = os.path.join(self.wurzel, *teile, "_Fotiqueta_Ordner.json")
        if werte:
            with open(p, "w", encoding="utf-8") as f:
                json.dump(werte, f)
        with open(p, encoding="utf-8") as f:
            return json.load(f)

    def test_ordner_angaben_von_fotiqueta(self):
        v = self.angaben("Fotos+Videos", "V", tags=["x"], alben=["Reise/2019", "Karin"], alben_entfernt=["Reise/Reise 2020", "Alt"], version=1, eigen=5)
        oben = self.angaben(alben=["reise/reise 2019"], offen=["alben"])
        fremd = self.angaben("Fotos+Videos", "G", alben=["Reise 2019"])              # gleicher Name, aber kein Unteralbum
        s = self.stand()
        self.w.alben["Reise 2020"] = {}                                              # Nextcloud lehnt ab -> Angaben wie vorher
        with self.assertRaises(nc.NcFehler):
            self.um(s, "Reise 2019", "2020")
        self.assertEqual((self.angaben("Fotos+Videos", "V"), self.angaben()), (v, oben))
        del self.w.alben["Reise 2020"]
        self.assertEqual(self.um(s, "Reise 2019", "2020")[3]["angaben"], 2)
        self.assertEqual(self.angaben("Fotos+Videos", "V"),
                         dict(v, alben=["Reise/Reise 2020", "Karin"], alben_entfernt=["Alt", "Reise/2019"]))      # wie Fotiqueta
        self.assertEqual(self.angaben(), {"alben": ["Reise/Reise 2020"], "offen": ["alben"], "alben_entfernt": ["reise/reise 2019"]})
        self.assertEqual(self.angaben("Fotos+Videos", "G"), fremd)
        si.zuruecknehmen(self.sich, si.laeufe(self.sich)[0]["id"])
        self.assertEqual(self.angaben("Fotos+Videos", "V")["alben"], ["Reise/Reise 2019", "Karin"])

    def test_nur_nextcloud(self):
        """Ohne Fotos am PC entsteht trotzdem ein Lauf, damit „Sicherungen“ den Namen in Nextcloud zurücknehmen kann"""
        self.assertEqual(self.um(self.stand(), "Handy", "Musik ü+#")[3]["nextcloud"], True)
        self.assertEqual(len(self.w.alben["Musik ü+#"]), 4)
        lauf = si.laeufe(self.sich)
        self.assertEqual((len(lauf), lauf[0]["fotos"], lauf[0]["kopf"]["nextcloud"]["neu"]), (1, [], "Musik ü+#"))
        n, fotos, fehler, hinweise = ue.zuruecknehmen(self.sich, {lauf[0]["id"]}, (self.w.adresse, self.w.login, PASSWORT))
        self.assertEqual((n, fotos, fehler, hinweise), (1, set(), [], []))
        self.assertTrue("Handy" in self.w.alben and "Musik ü+#" not in self.w.alben)

    def test_verbotene_namen(self):
        s = self.stand()
        for eingabe in ("", "  ", "a/b", "a\\b", "a|b", "..", "Karin", "karin", "Handy", "reise 2019", "x" * 101):
            with self.assertRaises(at.TagFehler, msg=eingabe):
                ue.neuer_name(s, self.album(s, "Karin"), eingabe)

    def test_name_inzwischen_vergeben(self):
        s = self.stand()
        vorher = [md5(self.v(i)) for i in range(3)]
        self.w.alben["Neu"] = {}                                                     # am Handy dazugekommen
        with self.assertRaises(nc.NcFehler):
            self.um(s, "Karin", "Neu")
        self.assertIn("Karin", self.w.alben)
        self.assertEqual([md5(self.v(i)) for i in range(3)], vorher)

    def test_stoppen_und_fertigmachen(self):
        halt = threading.Event()
        erg = self.um(self.stand(), "Reise 2019", "Meer", melden=lambda t, i=0, n=0: halt.set() if i == 1 else None, stopp=halt.is_set)[3]
        self.assertEqual((erg["nextcloud"], erg["fotos"], erg["rest"], erg["abbruch"]), (True, 1, 2, "gestoppt"))
        s = self.stand()
        rest = next(a for a in ue.albenliste(s) if a["name"] == "Reise 2019")
        self.assertEqual((len(rest["fotos"]), rest["gesamt"]), (2, None))
        erg = self.um(s, "Reise 2019", "Meer")[3]
        self.assertEqual((erg["fotos"], erg["rest"]), (2, 0))
        self.assertEqual([x["name"] for x in ue.albenliste(self.stand())], ["Handy", "Karin", "Reise Meer"])

    def test_zuruecknehmen_nur_neuester_und_nur_eigene(self):
        self.um(self.stand(), "Karin", "Karl")
        self.um(self.stand(), "Karl", "Konrad")
        neu, alt = si.laeufe(self.sich)
        self.assertEqual((neu["spaeter"], alt["spaeter"]), ({}, {neu["id"]: si.ART}))
        with self.assertRaises(si.SicherungFehler):
            si.zuruecknehmen(self.sich, alt["id"])
        si.zuruecknehmen(self.sich, neu["id"])
        si.zuruecknehmen(self.sich, alt["id"])
        self.assertIn("Album/Karin", self.tags_von(0))

    def test_zuruecknehmen_auch_in_nextcloud(self):
        zugang, vorher = (self.w.adresse, self.w.login, PASSWORT), [md5(self.v(i)) for i in range(3)]
        self.um(self.stand(), "Karin", "Karl")
        self.um(self.stand(), "Karl", "Konrad")
        self.assertIn("Konrad", self.w.alben)
        geschrieben = [md5(self.v(i)) for i in range(3)]
        ids = {x["id"] for x in si.laeufe(self.sich)}
        for falsch in (None, (self.w.adresse, self.w.login, "falsch")):              # ohne Nextcloud wird nichts geändert
            with self.assertRaises((at.TagFehler, nc.NcFehler)):
                ue.zuruecknehmen(self.sich, ids, falsch)
        echt, ue._konto = ue._konto, lambda w: "andere"
        try:
            with self.assertRaisesRegex(at.TagFehler, "anderen Nextcloud"):
                ue.zuruecknehmen(self.sich, ids, zugang)
        finally:
            ue._konto = echt
        self.assertEqual([md5(self.v(i)) for i in range(3)], geschrieben)
        n, fotos, fehler, hinweise = ue.zuruecknehmen(self.sich, ids, zugang)
        self.assertEqual((n, len(fotos), fehler, hinweise), (2, 3, [], []))
        self.assertTrue("Karin" in self.w.alben and "Karl" not in self.w.alben and "Konrad" not in self.w.alben)
        self.assertEqual([md5(self.v(i)) for i in range(3)], vorher)
        with open(os.path.join(si.laeufe(self.sich)[0]["ordner"], "lauf.json"), encoding="utf-8") as f:
            self.assertNotIn(self.w.login, f.read())

    def test_zuruecknehmen_album_inzwischen_anders(self):
        zugang = (self.w.adresse, self.w.login, PASSWORT)
        self.um(self.stand(), "Karin", "Karl")
        lauf = {si.laeufe(self.sich)[0]["id"]}
        self.w.stoerung = {"MOVE": 423}                                              # gerade gesperrt: Lauf bleibt offen
        fehler = ue.zuruecknehmen(self.sich, lauf, zugang)[2]
        self.assertEqual((fehler[0][0], si.laeufe(self.sich)[0]["zurueckgenommen"]), ("Nextcloud", ""))
        self.w.stoerung = {}
        self.w.alben["Karin"] = {}                                                   # alter Name inzwischen neu vergeben
        n, _f, fehler, hinweise = ue.zuruecknehmen(self.sich, lauf, zugang)
        self.assertEqual((n, fehler, len(hinweise)), (1, [], 1))
        self.assertIn("Karl", self.w.alben)
        self.um(self.stand(), "Reise 2019", "Meer")
        del self.w.alben["Reise Meer"]                                               # Album inzwischen gelöscht
        n, _f, fehler, hinweise = ue.zuruecknehmen(self.sich, {si.laeufe(self.sich)[0]["id"]}, zugang)
        self.assertEqual((n, fehler, len(hinweise)), (1, [], 1))

    def test_mehrere_auf_einmal(self):
        vorher = [md5(self.v(i)) for i in range(3)]
        self.um(self.stand(), "Karin", "Karl")
        self.um(self.stand(), "Karl", "Konrad")
        n, fotos, fehler = si.mehrere_zuruecknehmen(self.sich, [x["id"] for x in si.laeufe(self.sich)])
        self.assertEqual((n, len(fotos), fehler), (2, 3, []))
        self.assertEqual([md5(self.v(i)) for i in range(3)], vorher)

    def test_nur_eigene_loeschen(self):
        self.um(self.stand(), "Karin", "Karl")
        eigen = si.laeufe(self.sich)[0]
        fremd = os.path.join(self.sich, "Laeufe", "2020-01-01_00-00-00")
        shutil.copytree(eigen["ordner"], fremd)
        with open(os.path.join(fremd, "lauf.json"), "w") as f:
            json.dump({"art": "Fotos taggen"}, f)
        weg = []
        self.addCleanup(setattr, si, "in_papierkorb", si.in_papierkorb)
        si.in_papierkorb = lambda pfade: weg.extend(pfade) or [shutil.rmtree(p) for p in pfade]
        self.assertEqual(si.loeschen(self.sich, [eigen["id"], os.path.basename(fremd), "..", "../.."]), 1)
        self.assertEqual(weg, [eigen["ordner"]])
        self.assertTrue(os.path.isdir(fremd))

    def test_platz(self):
        self.assertTrue(si.platz_satz([self.v(0)], self.sich)[0])
        self.addCleanup(setattr, si, "PLATZ_RESERVE", si.PLATZ_RESERVE)
        si.PLATZ_RESERVE = 1 << 60
        self.assertFalse(si.platz_satz([self.v(0)], self.sich)[0])
        self.assertEqual([si.groesse_text(n) for n in (5, 1536, 1234.5 * 1024 ** 3)], ["5 Bytes", "1,5 KB", "1.234,5 GB"])

    def test_fremde_zeile_im_protokoll(self):
        self.um(self.stand(), "Karin", "Karl")
        lauf = si.laeufe(self.sich)[0]
        opfer = os.path.join(self.tmp, "opfer.jpg")
        with open(os.path.join(lauf["ordner"], "lauf.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps({"original": opfer, "sicherung": "../../x.jpg"}) + "\n")
        self.assertNotIn(opfer, [d["original"] for d in si.laeufe(self.sich)[0]["fotos"]])


class MehrereVerbindungen(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.addCleanup(setattr, merker, "DATEI", merker.DATEI)
        merker.DATEI = os.path.join(t.name, "e.json")
        self.schrank = {}                                                            # nachgestellte Windows-Anmeldeinformationen
        for name, f in (("verfuegbar", lambda: True), ("lesen", lambda ziel=tresor.ZIEL: self.schrank.get(ziel)),
                        ("merken", lambda s, b, p, ziel=tresor.ZIEL: self.schrank.__setitem__(ziel, (s, b, p))),
                        ("vergessen", lambda ziel=tresor.ZIEL: self.schrank.pop(ziel, None))):
            self.addCleanup(setattr, tresor, name, getattr(tresor, name))
            setattr(tresor, name, f)

    def test_uebernahme_der_ersten_fassung(self):
        self.schrank[tresor.ZIEL] = ("https://a.example", "erika", "geheim-1")
        merker.merken("fotoordner", "/fotos")
        v = vb.Verbindungen([{"url": "https://a.example", "benutzer": "Erika", "ordner": []}])
        self.assertEqual([(x["server"], x["ordner"], x["merken"]) for x in v.liste], [("https://a.example", "/fotos", True)])
        self.assertNotIn(tresor.ZIEL, self.schrank)
        self.assertEqual(vb.Verbindungen().passwort(v.aktiv_id), "geheim-1")          # nächster Start

    def test_zwei_verbindungen(self):
        v = vb.Verbindungen()
        self.assertIsNone(v.aktiv)
        a, ok = v.aufnehmen(None, "Zuhause", "https://a.example", "erika", "geheim-1", True)
        b, _ = v.aufnehmen(None, "Firma", "https://b.example", "erika", "geheim-2", False)
        self.assertTrue(ok and v.doppelt("https://a.example", "ERIKA") and not v.doppelt("https://a.example", "erika", a["id"]))
        self.assertEqual([v.passwort(x["id"]) for x in (a, b)], ["geheim-1", "geheim-2"])
        with open(merker.DATEI, encoding="utf-8") as f:
            self.assertNotIn("geheim", f.read())                                     # nie in der Datei
        neu = vb.Verbindungen()
        self.assertEqual((neu.namen(), neu.passwort(a["id"]), neu.passwort(b["id"])), (["Zuhause", "Firma"], "geheim-1", ""))
        neu.aufnehmen(a["id"], "Zuhause", "https://a.example", "erika", "geheim-1", False)
        self.assertEqual(self.schrank, {})                                           # Häkchen weg -> Eintrag weg
        neu.entfernen(a["id"])
        self.assertEqual(vb.Verbindungen().namen(), ["Firma"])

    def test_sicherungsordner(self):
        standard = si.ordner_finden()
        merker.merken("sicherungsordner", "/anderswo")
        self.assertEqual((si.ordner_finden(), si.ordner_finden(standard=True)), ("/anderswo", standard))

    def test_ordner_passt_nicht_zur_verbindung(self):
        k = [{"url": "https://a.example", "benutzer": "erika", "ordner": [("/nc", "/")]}]
        self.assertEqual(nc.konten_fuer(k, "https://a.example", "erika", "/nc/Fotos"), k)
        with self.assertRaises(nc.NcFehler):
            nc.konten_fuer(k, "https://b.example", "erika", "/nc/Fotos")


if __name__ == "__main__":
    unittest.main()
