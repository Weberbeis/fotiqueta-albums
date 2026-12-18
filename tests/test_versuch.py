"""Tests ohne echten Server:  python -m unittest discover -s tests   (braucht openssl)"""
import os
import sys
import tempfile
import unittest

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HIER, os.path.dirname(HIER)]
import nc_schnittstelle as nc                      # noqa: E402
import Versuch as v                                # noqa: E402
from nachgestellter_server import PASSWORT, Wolke  # noqa: E402


class Basis(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = os.path.realpath(self._tmp.name)
        self.w = Wolke(self.tmp)
        self.addCleanup(self.w.schliessen)
        os.environ["SSL_CERT_FILE"] = self.w.cert
        os.environ["no_proxy"] = "localhost"
        self.wurzel = os.path.join(self.tmp, "NextCloud")
        self.ordner = os.path.join(self.wurzel, "Fotos+Videos", "Fotos", "Año & 100% #1")
        os.makedirs(self.ordner)
        open(os.path.join(self.wurzel, ".sync_abc123.db"), "w").close()
        self.fotos = []
        for i, name in enumerate(("Müller+Söhne.jpg", "a b.jpg", "50% #x?.jpg", "ñandú.JPG", "5.jpg")):
            name = name.replace("?", "") if os.name == "nt" else name
            self.foto(name, 100 + i)

    def foto(self, name, nr, besitzer=None, in_wolke=True, groesse=7):
        p = os.path.join(self.ordner, name)
        with open(p, "wb") as f:
            f.write(b"x" * 7)
        if in_wolke:
            self.w.dateien[("Fotos+Videos", "Fotos", "Año & 100% #1", name)] = (nr, groesse, besitzer or self.w.uid)
        self.fotos.append(p)
        return p

    def pruefen(self, pw=PASSWORT, adresse=None):
        return v.pruefen(adresse or self.w.adresse, self.w.login, pw, self.fotos, [])

    def staende(self, s):
        return [z["stand"] for z in s["zeilen"]]


class Ablauf(Basis):
    def test_ganzer_ablauf_und_wiederholung(self):
        s = self.pruefen()
        self.assertEqual((s["uid"], s["version"], s["album_da"]), ("erika+1", "34.0.7", False))
        self.assertEqual(self.staende(s), ["neu"] * 5)
        self.assertEqual({p[0] for p in self.w.protokoll}, {"GET", "PROPFIND"})      # Prüfen liest nur
        self.assertEqual(self.w.alben, {})
        v.uebertragen(s)
        self.assertEqual(self.staende(s), ["fertig"] * 5)
        self.assertEqual(set(self.w.alben), {"Test Fotiqueta"})
        self.assertEqual(set(self.w.alben["Test Fotiqueta"]), {100, 101, 102, 103, 104})
        s = self.pruefen()
        self.assertEqual(self.staende(s), ["drin"] * 5)
        vorher = len(self.w.protokoll)
        v.uebertragen(s)
        self.assertEqual(len(self.w.protokoll), vorher)                              # nichts Neues -> nichts gesendet
        self.assertLessEqual({p[0] for p in self.w.protokoll}, {"GET", "PROPFIND", "MKCOL", "COPY"})

    def test_fehlt_fremd_groesse_ausserhalb(self):
        self.fotos.clear()
        self.foto("neu am PC.jpg", 1, in_wolke=False)
        self.foto("geteilt.jpg", 2, besitzer="paula")
        self.foto("anders.jpg", 3, groesse=99)
        aussen = os.path.join(self.tmp, "aussen.jpg")
        open(aussen, "w").close()
        self.fotos.append(aussen)
        s = self.pruefen()
        self.assertEqual(self.staende(s), ["fehlt", "fehlt", "neu", "fehlt"])
        self.assertIn("andere Dateigröße", s["zeilen"][2]["text"])
        v.uebertragen(s)
        self.assertEqual(set(self.w.alben["Test Fotiqueta"]), {3})

    def test_inzwischen_schon_da(self):
        s = self.pruefen()
        self.w.alben["Test Fotiqueta"] = {100: "x.jpg"}                              # zwischen Prüfen und Aufnehmen
        v.uebertragen(s)
        self.assertEqual(self.staende(s), ["fertig"] * 5)

    def test_erfolg_wird_nachgezaehlt(self):
        s = self.pruefen()
        self.w.luegen = True
        v.uebertragen(s)
        self.assertEqual(self.staende(s), ["fehler"] * 5)

    def test_stoerungen(self):
        with self.assertRaisesRegex(nc.NcFehler, "Anmeldung abgelehnt"):
            self.pruefen(pw="falsch")
        s = self.pruefen()
        self.w.stoerung = {"COPY": 503}
        with self.assertRaisesRegex(nc.NcFehler, "503"):
            v.uebertragen(s)
        self.assertEqual(sum(p[0] == "COPY" for p in self.w.protokoll), 1)           # hört nach dem ersten auf
        self.w.stoerung = {"COPY": 403}
        s = self.pruefen()
        v.uebertragen(s)
        self.assertEqual(self.staende(s), ["fehler"] * 5)

    def test_umleitung_wird_nicht_befolgt(self):
        for code in (301, 302, 307, 308):
            self.w.stoerung = {"GET": code}
            with self.assertRaisesRegex(nc.NcFehler, "umleiten"):
                self.pruefen()

    def test_falsches_zertifikat(self):
        del os.environ["SSL_CERT_FILE"]
        with self.assertRaisesRegex(nc.NcFehler, "zertifikat"):
            self.pruefen()
        self.assertEqual(self.w.protokoll, [])

    def test_bericht_ohne_geheimnisse(self):
        s = self.pruefen()
        b = v.bericht(s, "ok")
        for geheim in (PASSWORT, self.w.login, self.w.uid, "localhost"):
            self.assertNotIn(geheim, b)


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
