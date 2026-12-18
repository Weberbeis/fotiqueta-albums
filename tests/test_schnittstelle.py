"""Regeln der Nextcloud-Schnittstelle: was nie gesendet wird, Serveradresse, Einstellungen des Clients."""
import os
import tempfile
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
