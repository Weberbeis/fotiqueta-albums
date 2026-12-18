"""Alte Verknüpfung „Fotiqueta Alben“ wird durch „Fotiqueta Albums“ ersetzt, fremde bleiben (Windows-Teile nachgestellt)."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import verknuepfung as v                             # noqa: E402


class AlteErsetzen(unittest.TestCase):
    def setUp(self):
        self.ordner = {n: tempfile.mkdtemp() for n in v.ORDNER}
        self.ziele = {}
        for name, wert in (("ordner", lambda n: self.ordner[n]), ("ziel_von", lambda p: self.ziele.get(p)),
                           ("anlegen", self._anlegen)):
            self.addCleanup(setattr, v, name, getattr(v, name))
            setattr(v, name, wert)

    def _anlegen(self, ziel, lnk):
        open(lnk, "w").close()
        self.ziele[lnk] = ziel

    def test_eigene_wird_ersetzt_fremde_bleibt(self):
        exe = os.path.abspath("Fotiqueta-Albums.exe")
        d, s = self.ordner["Desktop"], self.ordner["Startmenü"]
        self._anlegen(exe, os.path.join(d, v.ALT))
        self._anlegen(os.path.abspath("anderes.exe"), os.path.join(s, v.ALT))
        v.alte_ersetzen(exe)
        self.assertFalse(os.path.exists(os.path.join(d, v.ALT)))
        self.assertTrue(v.vorhanden("Desktop", exe))
        self.assertTrue(os.path.exists(os.path.join(s, v.ALT)))
        self.assertFalse(os.path.exists(os.path.join(s, v.NAME)))


if __name__ == "__main__":
    unittest.main()
