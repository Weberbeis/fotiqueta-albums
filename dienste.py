"""Welche Fotodienste es gibt und wie man sie verbindet. Der Abgleich (uebertragung.py) geht nur über diese Datei.

art = "nextcloud" (Vorgabe für alle gespeicherten Verbindungen ohne Angabe), "zipalben" oder "takeout".
Album-ZIPs und Takeout lesen nur Dateien am PC (Alben als ZIP oder Ordner bzw. den Google-Export), ohne Anmeldung."""
import os

import dienst_basis as db
import nc_schnittstelle as nc

ARTEN = ("nextcloud", "zipalben", "takeout")
NUR_LESEN = {"zipalben", "takeout"}                        # Dienste, bei denen „Fotos → Dienst“ nicht geht


def _art(art):
    art = art or "nextcloud"
    if art not in ARTEN:
        raise db.Verboten(f"Unbekannter Dienst: {art!r}")
    return art


def ordner_pruefen(art, ordner, konten, server, benutzer):
    """Vor dem Anmelden: Passt der Bilderordner zu diesem Dienst? -> Angaben für verbinden(); None = passt nicht.
    Fehler (DienstFehler), wenn er erkennbar zu einem anderen Konto gehört."""
    art = _art(art)
    if art == "nextcloud":
        return nc.ordner_pruefen(ordner, konten, server, benutzer)
    if art == "zipalben":
        import zipalben                              # nur laden, wenn gebraucht
        if zipalben.ueberschneidung(os.path.expanduser(server or ""), ordner):
            raise db.DienstFehler(zipalben.T("zipalben", "im_bilderordner"))
    return ()                                        # sonst passt jeder Ordner am PC


def verbinden(art, server, benutzer, passwort, angaben=()):
    """Dienst anlegen (noch ohne Anmeldung). server = Adresse; bei Album-ZIPs der Ordner mit den Alben (oder eine ZIP),
    bei Takeout der Ordner bzw. die ZIP-Datei des Exports."""
    art = _art(art)
    if art == "nextcloud":
        return nc.Nextcloud(server, benutzer, passwort, konten=angaben)
    if art == "zipalben":
        import zipalben                              # nur laden, wenn gebraucht
        return zipalben.ZipAlben(os.path.expanduser(server or ""))
    import takeout                                   # nur laden, wenn gebraucht
    return takeout.Takeout(os.path.expanduser(server or ""))



def nur_lesen(art):
    return _art(art) in NUR_LESEN
