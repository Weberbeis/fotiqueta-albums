"""Gemeinsame Grundlage der Tests: nachgestellter Server und ein kleiner Nextcloud-Ordner (Testzertifikat aus tests\\daten).
Alle Tests:  python -m unittest discover -s tests"""
import os
import sys
import tempfile
import unittest

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HIER, os.path.dirname(HIER)]
from nachgestellter_server import Wolke  # noqa: E402


class Basis(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = os.path.realpath(self._tmp.name)
        self.w = Wolke(self.tmp)
        self.addCleanup(self.w.schliessen)
        os.environ["SSL_CERT_FILE"] = self.w.cert
        os.environ["no_proxy"] = "127.0.0.1"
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
