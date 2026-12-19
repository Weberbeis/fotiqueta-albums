"""Gemeinsame Grundlage aller Fotodienste (Nextcloud, später Google Takeout, Immich, PhotoPrism, OneDrive, Synology).

Der Abgleich (uebertragung.py) spricht jeden Dienst über dieselben Methoden an:

    anmelden()                       -> (Kennung, Version)
    alben()                          -> [Namen]
    album_inhalt(album)              -> {ID: Dateiname}
    album_ids(album)                 -> {ID}
    finden(fotos, ...)               -> {Foto am PC: Fundstelle oder Grund}
    album_anlegen(album)             -> True = neu, False = gab es schon
    ins_album(ziel, album)           -> True = neu, False = war schon drin
    album_umbenennen(alt, neu)
    konto()                          -> Text, der Server und Konto eindeutig beschreibt (für die Sicherungen)

Ein Dienst, der nur lesen kann (z. B. ein Google-Takeout-Export), hat „nur_lesen“ in faehigkeiten; seine Methoden zum
Ändern lösen NurLesen aus. Nur Python-Standardbibliothek."""
from dataclasses import dataclass


class DienstFehler(Exception):
    """Fehler mit einer Meldung, die der Nutzer versteht. status = HTTP-Nummer oder None (keine Antwort)."""

    def __init__(self, meldung, status=None):
        super().__init__(meldung)
        self.status = status


class Verboten(Exception):
    """Programmfehler: Eine Anfrage hätte gegen die Sicherheitsregeln verstoßen und wurde nicht gesendet."""


class NurLesen(Verboten):
    """Programmfehler: Ein Dienst, der nur lesen kann, sollte etwas ändern."""


# Gründe, warum ein Foto am PC beim Dienst nicht gefunden wurde (Schlüssel im Bereich „grund“ der Sprachdateien)
NOCH_NICHT = "noch_nicht"


@dataclass(frozen=True)
class Fundstelle:
    """Ein Foto am PC, beim Dienst gefunden."""
    id: object                                       # Datei-ID, Asset-UUID, ... - dieselbe Art wie in album_inhalt()
    eigene: bool = True                              # gehört dem angemeldeten Konto
    ziel: object = None                              # was ins_album() braucht (Nextcloud: Pfadteile)


def nur_lesen(name):
    """Methode für Dienste, die nichts ändern können."""
    def methode(self, *_a, **_k):
        raise NurLesen(f"{type(self).__name__}.{name}: Dieser Dienst kann nur lesen")
    methode.__name__ = name
    return methode
