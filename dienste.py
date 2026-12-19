"""Welche Fotodienste es gibt und wie man sie verbindet. Der Abgleich (uebertragung.py) geht nur über diese Datei.

art = "nextcloud" (Vorgabe für alle gespeicherten Verbindungen ohne Angabe) oder "takeout"."""
import os

import dienst_basis as db
import nc_schnittstelle as nc

ARTEN = ("nextcloud", "takeout")
NUR_LESEN = {"takeout"}                         # Dienste, bei denen „Fotos → Dienst“ nicht geht


def _art(art):
    art = art or "nextcloud"
    if art not in ARTEN:
        raise db.Verboten(f"Unbekannter Dienst: {art!r}")
    return art


def ordner_pruefen(art, ordner, konten, server, benutzer):
    """Vor dem Anmelden: Passt der Bilderordner zu diesem Dienst? -> Angaben für verbinden(); None = passt nicht.
    Fehler (DienstFehler), wenn er erkennbar zu einem anderen Konto gehört."""
    if _art(art) == "nextcloud":
        return nc.ordner_pruefen(ordner, konten, server, benutzer)
    return ()                                        # Takeout: jeder Ordner am PC passt


def verbinden(art, server, benutzer, passwort, angaben=()):
    """Dienst anlegen (noch ohne Anmeldung). server = Adresse, bei Takeout der Ordner bzw. die ZIP-Datei des Exports."""
    if _art(art) == "nextcloud":
        return nc.Nextcloud(server, benutzer, passwort, konten=angaben)
    import takeout                                   # nur laden, wenn gebraucht
    return takeout.Takeout(os.path.expanduser(server or ""))


def nur_lesen(art):
    return _art(art) in NUR_LESEN
