"""Regeln der Nextcloud-Schnittstelle: was nie gesendet wird, Serveradresse, Einstellungen des Clients."""
import os
import tempfile
import time
import unittest

from basis import Basis
from nachgestellter_server import PASSWORT
import nc_schnittstelle as nc


class Regeln(Basis):
    def test_verbotenes_wird_nicht_gesendet(self):
        c = nc.Nextcloud(self.w.adresse, self.w.login, PASSWORT)
        c.anmelden()
        self.w.protokoll.clear()
        u = "/remote.php/dav/photos/erika%2B1/albums/"
        d = "/remote.php/dav/files/erika%2B1/"
        for m, p, z in (("DELETE", u + "A", None), ("PUT", u + "A/x.jpg", None), ("MOVE", d + "a", u + "A/a"),
                        ("MOVE", d + "a", u + "A"), ("MOVE", u + "A", d + "a"), ("MOVE", u + "A/1-a.jpg", u + "B/a"), ("MOVE", u + "A", u + "A"),
                        ("MOVE", u + "A", None), ("MOVE", u + "A", "/remote.php/dav/photos/paula/albums/B"), ("MOVE", u, u + "B"),
                        ("PROPPATCH", u + "A", None), ("MKCOL", d + "neu", None), ("MKCOL", u, None),
                        ("MKCOL", u + "..", None), ("MKCOL", u + "A/B", None), ("COPY", d + "a", d + "b"),
                        ("COPY", d + "a", None), ("COPY", d + "a", u + "A"), ("COPY", d + "a", u + "../x"),
                        ("COPY", d + "a", u + "A/.."), ("COPY", d + "a", u + "A/b/c"),
                        ("COPY", "/remote.php/dav/files/paula/a", u + "A/a"),
                        ("COPY", d + "a", "/remote.php/dav/photos/paula/albums/A/a"), ("GET", d + "a", u + "A/a")):
            with self.subTest(m=m, p=p, z=z), self.assertRaises(nc.Verboten):
                c._anfrage(m, p, ziel=z)
        for name in ("..", ".", "", "a/b", "a\\b", "a\nb"):
            with self.subTest(name=name), self.assertRaises(nc.Verboten):
                c.album_anlegen(name)
        self.assertEqual(self.w.protokoll, [])


class BrowserAnmeldung(Basis):
    """Anmeldung im Browser (Login Flow v2, Nutzer 23.12.2026): Das Programm sieht nie das Nextcloud-Passwort, es bekommt
    ein eigenes App-Passwort - und spricht dafür nur mit dem eingetragenen Server."""

    def test_ablauf(self):
        geoeffnet = []
        self.assertIsNone(nc.anmeldung_abfragen(nc.anmeldung_beginnen(self.w.adresse)), "noch nicht bestätigt")

        def oeffnen(adresse):
            geoeffnet.append(adresse)
            self.w.im_browser_bestaetigen()
        server, benutzer, passwort = nc.im_browser_anmelden(self.w.adresse, oeffnen, pause=0.05)
        self.assertEqual((server, benutzer, passwort), (self.w.adresse, self.w.login, PASSWORT))
        self.assertEqual(geoeffnet, [self.w.adresse + "/login/v2/flow/" + "f" * 64])
        self.assertTrue(self.w.geraet.startswith("Fotiqueta Albums"), self.w.geraet)
        self.assertEqual({m for m, _p, _z in self.w.protokoll}, {"POST"})
        self.assertEqual({p for _m, p, _z in self.w.protokoll}, {"/wolke/index.php/login/v2", "/wolke/login/v2/poll"})
        c = nc.Nextcloud(server, benutzer, passwort)                           # das erhaltene App-Passwort gilt
        self.assertEqual(c.anmelden()[0], self.w.uid)

    def test_stoppen_und_zeit(self):
        self.assertIsNone(nc.im_browser_anmelden(self.w.adresse, lambda a: None, stopp=lambda: True, pause=0.05))
        with self.assertRaises(nc.NcFehler) as f:
            nc.im_browser_anmelden(self.w.adresse, lambda a: None, pause=0.05, dauer=0.2)
        self.assertEqual(str(f.exception), nc.T("nc", "anmeldung_zeit", minuten=0))

    def test_aussetzer_beim_warten(self):
        """Fällt die Verbindung beim Warten kurz aus, geht die Anmeldung nicht verloren - erst bei dauerndem Ausfall"""
        echt, n = nc.anmeldung_abfragen, []
        self.addCleanup(setattr, nc, "anmeldung_abfragen", echt)

        def wackelt(anmeldung, zeitlimit=None):
            n.append(zeitlimit)
            if len(n) <= 6:                                                         # sechs Fehler in Folge, dann geht es wieder
                raise nc.NcFehler(nc.T("nc", "zeit"), None if len(n) % 2 else 503)
            return echt(anmeldung)
        nc.anmeldung_abfragen = wackelt
        erg = nc.im_browser_anmelden(self.w.adresse, lambda a: self.w.im_browser_bestaetigen(), pause=0.01, aussetzer=30)
        self.assertEqual((erg[1], len(n)), (self.w.login, 7))
        # jede Abfrage mit kurzem Zeitlimit: „Stoppen“ und Schließen warten nie eine ganze Minute auf einen stummen Server
        self.assertEqual(set(n), {nc.ANMELDE_ZEITLIMIT})
        self.assertLessEqual(nc.ANMELDE_ZEITLIMIT, 10)
        self.assertGreaterEqual(nc.ANMELDE_AUSSETZER, 60)                           # Durchsicht 23.12.2026: vorher nach 13 s aufgegeben
        zeiten = []

        def aus(anmeldung, zeitlimit=None):
            zeiten.append(time.monotonic())
            raise nc.NcFehler(nc.T("nc", "zeit"))
        nc.anmeldung_abfragen = aus
        start = time.monotonic()
        with self.assertRaises(nc.NcFehler) as f:                                   # dauernder Ausfall: nach der Frist ist Schluss
            nc.im_browser_anmelden(self.w.adresse, lambda a: None, pause=0.02, aussetzer=0.4)
        self.assertEqual(str(f.exception), nc.T("nc", "zeit"))
        self.assertGreaterEqual(zeiten[-1] - zeiten[0], 0.4)
        self.assertLess(time.monotonic() - start, 5)
        abstaende = [b - a for a, b in zip(zeiten, zeiten[1:])]
        self.assertGreater(abstaende[-1], abstaende[0] * 2, abstaende)              # nach Fehlern wird seltener gefragt
        nc.anmeldung_abfragen = lambda anmeldung, zeitlimit=None: (_ for _ in ()).throw(nc.NcFehler("x", 500))
        n.clear()
        with self.assertRaises(nc.NcFehler):                                        # echter Fehler des Servers: sofort melden
            nc.im_browser_anmelden(self.w.adresse, n.append, pause=0.05)
        self.assertEqual(len(n), 1)

    def test_nur_am_eingetragenen_server(self):
        """Nennt der Server eine fremde Adresse (falsch eingestellt oder umgelenkt), wird nichts geöffnet und nichts gefragt"""
        gut = {"poll": {"token": "t", "endpoint": self.w.adresse + "/login/v2/poll"}, "login": self.w.adresse + "/login/v2/flow/x"}
        fremd = "https://boese.example/login/v2/"
        for antwort in ({**gut, "login": fremd + "flow/x"}, {**gut, "poll": {"token": "t", "endpoint": fremd + "poll"}},
                        {**gut, "login": self.w.adresse.replace("https://", "http://") + "/login/v2/flow/x"},
                        {**gut, "login": self.w.adresse.replace("127.0.0.1", "127.0.0.1.boese.example") + "/login/v2/flow/x"},
                        {**gut, "login": self.w.adresse + "/apps/files"},
                        {**gut, "poll": {"token": "t", "endpoint": self.w.adresse + "/remote.php/dav/files"}},
                        # Durchsicht 23.12.2026: nur genau die erwartete Form kommt zum Browser
                        {**gut, "login": self.w.adresse.replace("https://", "HTTPS://") + "/login/v2/flow/x"},
                        {**gut, "login": " " + self.w.adresse + "/login/v2/flow/x"},
                        {**gut, "login": self.w.adresse.replace("https://", "h\nttps://") + "/login/v2/flow/x"},
                        {**gut, "login": self.w.adresse.replace("https://", "https://:pw@") + "/login/v2/flow/x"},
                        {**gut, "login": self.w.adresse.replace("https://", "https://boese.example\\@") + "/login/v2/flow/x"},
                        {**gut, "login": self.w.adresse + "/login/v2/../../apps/x"},
                        {**gut, "login": self.w.adresse + "/login/v2/flow/%2e%2e/x"},
                        {**gut, "login": self.w.adresse + "/login/v2/flow/x?weiter=https://boese.example"},
                        {**gut, "login": self.w.adresse + "/login/v2/flow/x#anker"},
                        {**gut, "login": self.w.adresse + "/login/v2/flow/"},
                        {**gut, "login": self.w.adresse + "/a/login/v2/flow/x"},
                        {**gut, "login": self.w.adresse.replace("/wolke", "") + "/login/v2/flow/x"},      # anderer Unterordner
                        {**gut, "login": self.w.adresse + "/login/v2/flow/x\u202e"},
                        {**gut, "poll": {"token": "t", "endpoint": self.w.adresse + "/login/v2/poll?x=1"}},
                        {**gut, "poll": {"token": "t", "endpoint": self.w.adresse + "/x/login/v2/poll"}}):
            self.w.anmelde_antwort = antwort
            geoeffnet = []
            with self.subTest(antwort=antwort), self.assertRaises(nc.NcFehler) as f:
                nc.im_browser_anmelden(self.w.adresse, geoeffnet.append, pause=0.05)
            self.assertEqual((str(f.exception), geoeffnet), (nc.T("nc", "anmeldung_adresse"), []))
        self.assertNotIn("/wolke/login/v2/poll", [p for _m, p, _z in self.w.protokoll])
        for adresse, daten in (("https://boese.example/login/v2/poll", b"token=t"), (self.w.adresse + "/remote.php/dav/x", b"token=t"),
                               (self.w.adresse + "/index.php/login/v2", b"token=t"), (self.w.adresse + "/login/v2/poll", None)):
            with self.subTest(adresse=adresse), self.assertRaises(nc.Verboten):
                nc._anmelde_post(self.w.adresse, adresse, daten)
        # was durchgeht, wird aus dem eingetragenen Server neu zusammengesetzt (Schreibweise des Rechners, Port 443)
        b = "https://nx.example/cloud"
        for adresse, soll in (("https://nx.example/cloud/login/v2/flow/aB3_-", b + "/login/v2/flow/aB3_-"),
                              ("https://NX.Example:443/cloud/index.php/login/v2/flow/abc", b + "/index.php/login/v2/flow/abc"),
                              ("https://nx.example/login/v2/flow/abc", None), ("https://nx.example/cloud/login/v2/flow/a b", None),
                              (None, None), (5, None), ("", None)):
            with self.subTest(adresse=adresse):
                self.assertEqual(nc._anmelde_adresse(adresse, b, "flow/[A-Za-z0-9_-]+"), soll)
        self.assertEqual(nc._anmelde_adresse("https://nx.example/cloud/index.php/login/v2/poll", b, "poll"),
                         b + "/index.php/login/v2/poll")

    def test_server_ist_immer_der_eingetragene(self):
        """Nennt Nextcloud in der Antwort eine Adresse mit anderem Pfad (falsch eingestellt), gilt trotzdem die eingetragene:
        Über sie lief die Anmeldung nachweislich."""
        echt = nc._anmelde_post
        self.addCleanup(setattr, nc, "_anmelde_post", echt)
        a = nc.anmeldung_beginnen(self.w.adresse)
        nc._anmelde_post = lambda *x, **y: {"server": self.w.adresse.replace("/wolke", "/anderswo"), "loginName": " erika ",
                                            "appPassword": "geheim"}
        self.assertEqual(nc.anmeldung_abfragen(a), (self.w.adresse, "erika", "geheim"))

    def test_server_ohne_browser_anmeldung(self):
        for antwort in ({}, {"poll": {}, "login": 5}, {"poll": {"token": "", "endpoint": "x"}, "login": "y"}):
            self.w.anmelde_antwort = antwort
            with self.subTest(antwort=antwort), self.assertRaises(nc.NcFehler) as f:
                nc.anmeldung_beginnen(self.w.adresse)
            self.assertEqual(str(f.exception), nc.T("nc", "anmeldung_nicht"))
        self.w.anmelde_antwort = None
        self.w.stoerung["POST"] = 404
        with self.assertRaises(nc.NcFehler) as f:
            nc.anmeldung_beginnen(self.w.adresse)
        self.assertEqual(str(f.exception), nc.T("nc", "anmeldung_nicht"))
        self.w.stoerung["POST"] = 302                                          # Umleitung: wird nicht befolgt
        with self.assertRaises(nc.NcFehler) as f:
            nc.anmeldung_beginnen(self.w.adresse)
        self.assertEqual(f.exception.status, 302)

    def test_app_passwort_nur_einmal(self):
        a = nc.anmeldung_beginnen(self.w.adresse)
        self.w.im_browser_bestaetigen()
        self.assertEqual(nc.anmeldung_abfragen(a)[2], PASSWORT)
        self.assertIsNone(nc.anmeldung_abfragen(a))


class Kleines(unittest.TestCase):
    def test_server_adresse(self):
        for ein, aus in (("cloud.example.com", "https://cloud.example.com"), (" https://c.de/ ", "https://c.de"),
                         ("https://c.de/index.php/apps/photos/albums", "https://c.de"), ("https://c.de/nc/login", "https://c.de/nc"),
                         ("https://c.de/apps/files/?dir=/", "https://c.de"), ("HTTPS://c.de:443", "https://c.de"),
                         ("https://c.de/nextcloud", "https://c.de/nextcloud")):
            self.assertEqual(nc.server_adresse(ein), aus)
        for schlecht in ("", "http://c.de", "ftp://c.de", "https://", "https://a:b@c.de", "https://c.de:abc", "a b"):
            with self.subTest(schlecht), self.assertRaises(nc.NcFehler):
                nc.server_adresse(schlecht)

    def test_client_einstellungen(self):
        with tempfile.TemporaryDirectory() as t:
            t = os.path.realpath(t)
            am_pc = os.path.join(t, "NextCloud")
            cfg = os.path.join(t, "nextcloud.cfg")
            with open(cfg, "w", encoding="utf-8") as f:
                f.write("[General]\nclientVersion=4\n[Accounts]\nversion=13\n0\\url=https://c.de\n0\\dav_user=erika\n"
                        "0\\webflow_user=fr\\xe4nz\n" f"0\\Folders\\1\\localPath={am_pc.replace(os.sep, '/')}/\n"
                        "0\\Folders\\1\\targetPath=/Alles/PC\n0\\Folders\\1\\paused=false\n")
            k = nc.client_konten(cfg)
            self.assertEqual((k[0]["url"], k[0]["benutzer"]), ("https://c.de", "fränz"))
            self.assertEqual(nc.pfad_in_nextcloud(os.path.join(am_pc, "A", "b.jpg"), k), ["Alles", "PC", "A", "b.jpg"])
            self.assertIsNone(nc.pfad_in_nextcloud(os.path.join(t, "NextCloud2", "b.jpg"), k))
            self.assertEqual(nc.client_konten(os.path.join(t, "gibtsnicht")), [])


if __name__ == "__main__":
    unittest.main()
