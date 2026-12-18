"""Nextcloud-Alben: Anmeldung in der Windows-Anmeldeinformationsverwaltung merken (nur auf Wunsch des Nutzers).

Windows verschlüsselt den Eintrag und bindet ihn an das Windows-Konto. Das Passwort steht in keiner Datei des Programms.
Je Verbindung ein Eintrag „Nextcloud-Alben/<Kennung>“ (verbindungen.py): Passwort, Benutzername und (als Kommentar) die
Server-Adresse gehören zusammen. Der Eintrag „Nextcloud-Alben“ ohne Kennung stammt aus der ersten Fassung."""
import ctypes
import os

ZIEL = "Nextcloud-Alben"
_ART_ALLGEMEIN, _NUR_DIESER_PC, _NICHT_GEFUNDEN = 1, 2, 1168
_U32, _TEXT = ctypes.c_uint32, ctypes.c_wchar_p


class TresorFehler(Exception):
    """Windows hat das Speichern, Lesen oder Löschen abgelehnt."""


class _Eintrag(ctypes.Structure):                    # CREDENTIALW aus wincred.h
    _fields_ = [("Flags", _U32), ("Type", _U32), ("TargetName", _TEXT), ("Comment", _TEXT), ("LastWritten", _U32 * 2),
                ("CredentialBlobSize", _U32), ("CredentialBlob", ctypes.POINTER(ctypes.c_ubyte)), ("Persist", _U32),
                ("AttributeCount", _U32), ("Attributes", ctypes.c_void_p), ("TargetAlias", _TEXT), ("UserName", _TEXT)]


def verfuegbar():
    return os.name == "nt"


def _windows():
    a = ctypes.WinDLL("advapi32", use_last_error=True)
    a.CredWriteW.argtypes = [ctypes.POINTER(_Eintrag), _U32]
    a.CredReadW.argtypes = [_TEXT, _U32, _U32, ctypes.POINTER(ctypes.POINTER(_Eintrag))]
    a.CredDeleteW.argtypes = [_TEXT, _U32, _U32]
    for f in (a.CredWriteW, a.CredReadW, a.CredDeleteW):
        f.restype = ctypes.c_int
    a.CredFree.argtypes, a.CredFree.restype = [ctypes.c_void_p], None
    return a


def merken(server, benutzer, passwort, ziel=ZIEL):
    roh = passwort.encode("utf-16-le")
    puffer = (ctypes.c_ubyte * max(1, len(roh))).from_buffer_copy(roh or b"\0")
    e = _Eintrag(Type=_ART_ALLGEMEIN, TargetName=ziel, Comment=server, CredentialBlobSize=len(roh),
                 CredentialBlob=ctypes.cast(puffer, ctypes.POINTER(ctypes.c_ubyte)), Persist=_NUR_DIESER_PC, UserName=benutzer)
    if not _windows().CredWriteW(ctypes.byref(e), 0):
        raise TresorFehler(f"Windows-Fehler {ctypes.get_last_error()}")


def lesen(ziel=ZIEL):
    """-> (Server, Benutzer, Passwort) oder None, wenn nichts gemerkt ist"""
    a, p = _windows(), ctypes.POINTER(_Eintrag)()
    if not a.CredReadW(ziel, _ART_ALLGEMEIN, 0, ctypes.byref(p)):
        nr = ctypes.get_last_error()
        if nr == _NICHT_GEFUNDEN:
            return None
        raise TresorFehler(f"Windows-Fehler {nr}")
    try:
        e = p.contents
        roh = ctypes.string_at(e.CredentialBlob, e.CredentialBlobSize) if e.CredentialBlobSize else b""
        return e.Comment or "", e.UserName or "", roh.decode("utf-16-le", "replace")
    finally:
        a.CredFree(p)


def vergessen(ziel=ZIEL):
    """Eintrag löschen; gibt es keinen, ist das auch recht."""
    if not _windows().CredDeleteW(ziel, _ART_ALLGEMEIN, 0) and ctypes.get_last_error() != _NICHT_GEFUNDEN:
        raise TresorFehler(f"Windows-Fehler {ctypes.get_last_error()}")
