"""Externe Code-Prüfung 23.12.2026 (Gemini, vom Nutzer übergeben) und die Gegenprobe dazu: was davon umgesetzt wurde.

Sicherung: Reihenfolge beim Verwerfen, kein doppeltes Sichern/Verwerfen, Kopien fest auf der Platte vor dem Ersetzen.
Schnittstelle: Antworten haben eine Obergrenze, XML mit DTD wird nicht gelesen."""
import json
import os
import tempfile
import unittest

from basis import Basis
from nachgestellter_server import PASSWORT
import nc_schnittstelle as nc
import sicherung as si

VORHER, NACHHER = b"Stand vor dem Lauf " * 40, b"vom Programm geaendert " * 40


def inhalt(pfad):
    with open(pfad, "rb") as f:
        return f.read()


def schreibe(pfad, daten):
    with open(pfad, "wb") as f:
        f.write(daten)


class Sicherung(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.tmp = os.path.realpath(t.name)
        self.sich = os.path.join(self.tmp, "Sicherung")
        self.foto = os.path.join(self.tmp, "Bilder", "foto.jpg")
        os.makedirs(os.path.dirname(self.foto))
        schreibe(self.foto, VORHER)

    def lauf(self):
        return si.Lauf(self.sich, os.path.dirname(self.foto), "Test", "Test")

    def zeilen(self, lauf):
        with open(os.path.join(lauf.ordner, "lauf.jsonl"), encoding="utf-8") as f:
            return [json.loads(z) for z in f if z.strip()]

    def test_verwerfen_erst_der_vermerk_dann_loeschen(self):
        """Scheitert der Vermerk „verworfen“ (Platte voll), muss die Sicherung bleiben: Vorher war sie schon gelöscht, das
        Foto stand aber noch im Lauf - „Rückgängig machen“ meldete einen Fehler und der Lauf galt nie als zurückgenommen."""
        lauf = self.lauf()
        lauf.sichern(self.foto)
        echt = lauf._zeile

        def voll(daten):
            raise OSError(28, "Platte voll")
        lauf._zeile = voll
        lauf.verwerfen(self.foto)
        lauf._zeile = echt
        lauf.beenden()
        self.assertEqual(lauf.anzahl, 1)
        self.assertEqual(inhalt(si.ziel(self.foto, lauf.ordner)), VORHER)
        eintrag = si.laeufe(self.sich)[0]
        self.assertEqual(len(eintrag["fotos"]), 1)
        self.assertEqual(si.zuruecknehmen(self.sich, eintrag["id"]), (1, []))      # lässt sich ganz zurücknehmen
        self.assertEqual(inhalt(self.foto), VORHER)
        self.assertTrue(si.laeufe(self.sich)[0]["zurueckgenommen"])

    def test_verwerfen_nur_einmal_und_nur_gesicherte_fotos(self):
        lauf = self.lauf()
        lauf.verwerfen(self.foto)                                              # nie gesichert: nichts zu tun
        self.assertEqual((lauf.anzahl, lauf.angelegt, os.path.exists(lauf.ordner)), (0, False, False))
        lauf.sichern(self.foto)
        lauf.verwerfen(self.foto)
        lauf.verwerfen(self.foto)                                              # zweimal: zählt nicht doppelt
        self.assertEqual(lauf.anzahl, 0)
        self.assertEqual(sum(bool(z.get("verworfen")) for z in self.zeilen(lauf)), 1)
        self.assertFalse(os.path.exists(si.ziel(self.foto, lauf.ordner)))
        lauf.sichern(self.foto)                                                # danach wieder sichern geht
        lauf.beenden()
        self.assertEqual((lauf.anzahl, len(si.laeufe(self.sich)[0]["fotos"])), (1, 1))
        self.assertEqual(json.loads(inhalt(os.path.join(lauf.ordner, "lauf.json")))["anzahl"], 1)

    def test_zweites_sichern_behaelt_den_stand_davor(self):
        """Dasselbe Foto zweimal im selben Lauf: Die Sicherung darf nicht mit dem schon geänderten Foto überschrieben werden"""
        lauf = self.lauf()
        lauf.sichern(self.foto)
        schreibe(self.foto, NACHHER)
        lauf.sichern(self.foto)
        if os.name == "nt":                                                    # Windows: andere Schreibweise, dasselbe Foto
            lauf.sichern(self.foto.upper())
        lauf.beenden()
        self.assertEqual((lauf.anzahl, len(self.zeilen(lauf))), (1, 1))
        self.assertEqual(inhalt(si.ziel(self.foto, lauf.ordner)), VORHER)
        self.assertEqual(si.zuruecknehmen(self.sich, si.laeufe(self.sich)[0]["id"]), (1, []))
        self.assertEqual(inhalt(self.foto), VORHER)

    def _fsync_mitschreiben(self):
        """Merkt sich, welche Dateien fest auf die Platte gebracht wurden (Laufwerk und Dateinummer - die bleiben beim
        Ersetzen erhalten, auch unter Windows)"""
        echt, gesehen = os.fsync, set()

        def fsync(nummer):
            st = os.fstat(nummer)
            gesehen.add((st.st_dev, st.st_ino))
            return echt(nummer)
        self.addCleanup(setattr, os, "fsync", echt)
        os.fsync = fsync
        return gesehen

    def _kennung(self, pfad):
        with open(pfad, "rb") as f:                                            # wie beim Mitschreiben über die offene Datei:
            st = os.fstat(f.fileno())                                          # os.stat(Pfad) kann unter Windows anders zählen
        return st.st_dev, st.st_ino

    def test_kopien_liegen_fest_auf_der_platte(self):
        """Stromausfall: Die Sicherungskopie muss fest auf der Platte liegen, bevor das Foto geändert wird - ebenso das
        zurückgespielte Foto und der Vermerk „zurückgenommen“, bevor sie an ihren Platz kommen."""
        gesehen = self._fsync_mitschreiben()
        lauf = self.lauf()
        lauf.sichern(self.foto)
        self.assertIn(self._kennung(si.ziel(self.foto, lauf.ordner)), gesehen)
        self.assertIn(self._kennung(os.path.join(lauf.ordner, "lauf.json")), gesehen)
        lauf.beenden()
        schreibe(self.foto, NACHHER)
        gesehen.clear()
        self.assertEqual(si.zuruecknehmen(self.sich, lauf.kopf["id"]), (1, []))
        self.assertEqual(inhalt(self.foto), VORHER)
        self.assertIn(self._kennung(self.foto), gesehen)
        self.assertIn(self._kennung(os.path.join(lauf.ordner, "lauf.json")), gesehen)
        self.assertFalse([n for n in os.listdir(os.path.dirname(self.foto)) if n != "foto.jpg"])     # kein Rest

    def test_kurz_gesperrte_kopie_wird_noch_einmal_versucht(self):
        """Durchsicht 23.12.2026: Ist die frische Kopie kurz gesperrt (Virenscanner, Abgleich - unter Windows „Zugriff
        verweigert“), galt das Foto sofort als nicht gesichert und wurde nicht geschrieben. Jetzt wie beim Ersetzen:
        mehrere Versuche mit kurzer Pause."""
        echt, versuche, pausen = os.fsync, [], []

        def fsync(nummer):
            if os.fstat(nummer).st_size == len(VORHER):                        # nur die Kopie des Fotos
                versuche.append(1)
                if len(versuche) <= 2:
                    raise PermissionError(13, "gesperrt")
            return echt(nummer)
        self.addCleanup(setattr, os, "fsync", echt)
        self.addCleanup(setattr, si.time, "sleep", si.time.sleep)
        os.fsync, si.time.sleep = fsync, pausen.append
        lauf = self.lauf()
        lauf.sichern(self.foto)
        self.assertEqual((lauf.anzahl, len(versuche), pausen), (1, 3, [0.5, 1.0]))
        self.assertEqual(inhalt(si.ziel(self.foto, lauf.ordner)), VORHER)
        os.fsync = lambda nummer: (_ for _ in ()).throw(PermissionError(13, "gesperrt")) \
            if os.fstat(nummer).st_size == len(NACHHER) else echt(nummer)
        zweites = os.path.join(os.path.dirname(self.foto), "zweites.jpg")
        schreibe(zweites, NACHHER)
        with self.assertRaises(si.SicherungFehler):                            # dauernd gesperrt: nicht gesichert, nicht geschrieben
            lauf.sichern(zweites)
        self.assertEqual(lauf.anzahl, 1)

    def test_laufwerk_kann_nicht_fest_schreiben(self):
        """Kann das Laufwerk der Sicherung es nicht, wird das Foto nicht gesichert und damit nicht geschrieben (wie bisher
        schon beim Protokoll des Laufs). Beim Zurücknehmen geht das Zurücknehmen vor."""
        lauf = self.lauf()
        lauf.sichern(self.foto)
        lauf.beenden()
        schreibe(self.foto, NACHHER)
        echt = si._auf_platte

        def geht_nicht(pfad, versuche=1):
            raise OSError(22, "nicht unterstützt")
        self.addCleanup(setattr, si, "_auf_platte", echt)
        si._auf_platte = geht_nicht
        zweiter, anderes = self.lauf(), os.path.join(os.path.dirname(self.foto), "anderes.jpg")
        schreibe(anderes, VORHER)
        with self.assertRaises(si.SicherungFehler):
            zweiter.sichern(anderes)
        self.assertEqual(zweiter.anzahl, 0)
        self.assertFalse(os.path.exists(si.ziel(anderes, zweiter.ordner)))        # keine halbe Sicherung
        self.assertEqual(si.zuruecknehmen(self.sich, lauf.kopf["id"]), (1, []))
        self.assertEqual(inhalt(self.foto), VORHER)


class Antworten(Basis):
    def verbunden(self):
        c = nc.Nextcloud(self.w.adresse, self.w.login, PASSWORT)
        c.anmelden()
        return c

    def test_antwort_hat_eine_obergrenze(self):
        self.w.alben = {f"Album {i}": {} for i in range(40)}
        c = self.verbunden()
        self.assertEqual(len(c.alben()), 40)
        self.addCleanup(setattr, nc, "ANTWORT_HOECHSTENS", nc.ANTWORT_HOECHSTENS)
        nc.ANTWORT_HOECHSTENS = 2000
        with self.assertRaises(nc.NcFehler) as f:
            c.alben()
        self.assertEqual(str(f.exception), nc.T("nc", "zu_gross", mb=1))
        self.w.alben = {"Album": {}}                                           # kleine Antwort: geht weiter
        self.assertEqual(c.alben(), ["Album"])
        self.assertGreater(nc.ANMELDE_HOECHSTENS, 10_000)
        self.addCleanup(setattr, nc, "ANMELDE_HOECHSTENS", nc.ANMELDE_HOECHSTENS)
        nc.ANMELDE_HOECHSTENS = 50                                             # auch die Anmeldung im Browser
        with self.assertRaises(nc.NcFehler) as f:
            nc.anmeldung_beginnen(self.w.adresse)
        self.assertEqual(str(f.exception), nc.T("nc", "zu_gross", mb=1))

    def test_abgebrochene_antwort_ist_ein_verbindungsfehler(self):
        """Durchsicht 23.12.2026: Seit der Obergrenze galt eine mitten drin abgebrochene Antwort als vollständig und wurde
        als „keine Nextcloud“ bzw. „nicht lesbar“ gemeldet. Sie ist ein Verbindungsfehler - der Abgleich versucht es dann
        noch einmal (Status None)."""
        self.w.alben = {f"Album {i}": {} for i in range(5)}
        c = self.verbunden()
        self.w.abbrechen = True
        soll = nc.T("nc", "verbindungsfehler", art="IncompleteRead")
        for name, aufruf in (("Liste", c.alben), ("Anmeldung", c.anmelden),
                             ("Anmeldung im Browser", lambda: nc.anmeldung_beginnen(self.w.adresse))):
            with self.subTest(name=name), self.assertRaises(nc.NcFehler) as f:
                aufruf()
            self.assertEqual((str(f.exception), f.exception.status), (soll, None), name)
        self.w.abbrechen = False
        self.assertEqual(len(c.alben()), 5)

    def test_xml_mit_dtd_wird_nicht_gelesen(self):
        """WebDAV-Antworten haben nie eine DTD. Mit DTD (eigene Entities) kommt die Antwort gar nicht erst zum Leser."""
        c = self.verbunden()
        self.w.alben = {"Wien": {}}
        self.assertEqual(c.alben(), ["Wien"])
        gelesen, echt = [], nc.ET.fromstring
        self.addCleanup(setattr, nc.ET, "fromstring", echt)
        nc.ET.fromstring = lambda roh: (gelesen.append(1), echt(roh))[1]
        kern = ('<d:multistatus xmlns:d="DAV:"><d:response><d:href>/wolke/remote.php/dav/photos/erika%2B1/albums/&x;</d:href>'
                '<d:propstat><d:prop/><d:status>HTTP/1.1 200 OK</d:status></d:propstat></d:response></d:multistatus>')
        lachen = "".join(f'<!ENTITY a{i} "{("&a%d;" % (i - 1)) * 10}">' for i in range(1, 10))
        for name, text, kodierung in (
                ("eigene Entity", '<?xml version="1.0"?><!DOCTYPE m [<!ENTITY x "Wien">]>' + kern, "utf-8"),
                ("Billion Laughs", f'<!DOCTYPE m [<!ENTITY a0 "ha">{lachen}<!ENTITY x "&a9;">]>' + kern, "utf-8"),
                ("fremde Datei", '<!DOCTYPE m [<!ENTITY x SYSTEM "file:///etc/passwd">]>' + kern, "utf-8"),
                ("DTD von außen", '<!DOCTYPE m SYSTEM "https://boese.example/x.dtd">' + kern.replace("&x;", "Wien"), "utf-8"),
                ("andere Kodierung", '<?xml version="1.0" encoding="UTF-16"?><!DOCTYPE m [<!ENTITY x "Wien">]>' + kern, "utf-16")):
            self.w.propfind_antwort = text.encode(kodierung)
            with self.subTest(name=name), self.assertRaises(nc.NcFehler) as f:
                c.alben()
            self.assertEqual((str(f.exception), gelesen), (nc.T("nc", "unlesbar"), []), name)
        for kaputt in (b"", b"kein XML", b"<a><b></a>"):                        # weiterhin: unlesbar statt Absturz
            self.w.propfind_antwort = kaputt
            with self.subTest(kaputt=kaputt), self.assertRaises(nc.NcFehler) as f:
                c.alben()
            self.assertEqual(str(f.exception), nc.T("nc", "unlesbar"))
        # ohne DTD wird wie immer gelesen - auch mit Kommentar und Erklärung vor dem ersten Element
        self.w.propfind_antwort = ('<?xml version="1.0" encoding="utf-8"?>\n<!-- Liste -->\n' + kern.replace("&x;", "Wien")).encode()
        gelesen.clear()
        self.assertEqual((c.alben(), gelesen), (["Wien"], [1]))


if __name__ == "__main__":
    unittest.main()
