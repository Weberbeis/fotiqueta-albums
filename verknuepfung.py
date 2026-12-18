"""Nextcloud-Alben: Verknüpfung auf dem Desktop und im Startmenü - übernommen von Fotiqueta (ft_verknuepfung.py).

Nur Windows-Schnittstellen per ctypes (IShellLinkW/IPersistFile), kein PowerShell, kein Zusatzpaket. Die Ordner kommen von
SHGetKnownFolderPath, damit es auch mit einem umgeleiteten Desktop (OneDrive) stimmt. Es braucht keine Administratorrechte:
Beides gilt nur für den angemeldeten Benutzer."""
import ctypes
import os
import uuid

import sprache

NAME = "Fotiqueta Albums.lnk"
ALT = "Fotiqueta Alben.lnk"                          # Name bis 18.12.2026 (Nutzer: überall „Fotiqueta Albums“)
ORDNER = {"Desktop": "B4BFCC3A-DB2C-424C-B029-7FE99A87C641", "Startmenü": "A77F5D77-2E2B-44C3-A6A2-ABA601054A51"}
_CLSID_SHELLLINK = "00021401-0000-0000-C000-000000000046"
_IID_ISHELLLINKW = "000214F9-0000-0000-C000-000000000046"
_IID_IPERSISTFILE = "0000010B-0000-0000-C000-000000000046"


class _GUID(ctypes.Structure):
    _fields_ = [("Data1", ctypes.c_uint32), ("Data2", ctypes.c_uint16), ("Data3", ctypes.c_uint16),
                ("Data4", ctypes.c_ubyte * 8)]


def _guid(text):
    u, g = uuid.UUID(text), _GUID()
    g.Data1, g.Data2, g.Data3 = u.fields[0], u.fields[1], u.fields[2]
    g.Data4[:] = u.bytes[8:]
    return g


def _tabelle(zeiger):
    return ctypes.cast(zeiger, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents


def _methode(zeiger, index, *argtypes):
    fn = ctypes.WINFUNCTYPE(ctypes.HRESULT, ctypes.c_void_p, *argtypes)(_tabelle(zeiger)[index])
    return lambda *a: fn(zeiger, *a)


def _freigeben(zeiger):
    if zeiger:
        ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(_tabelle(zeiger)[2])(zeiger)


def ordner(name):
    """Ordner „Desktop“ oder „Startmenü“ (Programme) des Benutzers, oder None."""
    pfad = ctypes.c_wchar_p()
    hr = ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(_guid(ORDNER[name])), 0, None, ctypes.byref(pfad))
    try:
        return pfad.value if hr == 0 and pfad.value and os.path.isdir(pfad.value) else None
    finally:
        ctypes.windll.ole32.CoTaskMemFree(pfad)


def _shell_link():
    ole32 = ctypes.windll.ole32
    ole32.CoInitializeEx(None, 2)                     # wie tkinter; schon initialisiert ist auch recht
    link, datei = ctypes.c_void_p(), ctypes.c_void_p()
    hr = ole32.CoCreateInstance(ctypes.byref(_guid(_CLSID_SHELLLINK)), None, 1, ctypes.byref(_guid(_IID_ISHELLLINKW)),
                                ctypes.byref(link))
    if hr != 0 or not link:
        raise OSError("ShellLink")
    try:
        _methode(link, 0, ctypes.POINTER(_GUID), ctypes.POINTER(ctypes.c_void_p))(
            ctypes.byref(_guid(_IID_IPERSISTFILE)), ctypes.byref(datei))
    except OSError:
        _freigeben(link)
        raise
    return link, datei


def anlegen(ziel, lnk):
    """Verknüpfung lnk -> ziel anlegen; eine vorhandene gleichen Namens wird ersetzt. OSError bei Fehlern."""
    link, datei = _shell_link()
    try:
        _methode(link, 20, ctypes.c_wchar_p)(ziel)                                    # SetPath
        _methode(link, 9, ctypes.c_wchar_p)(os.path.dirname(ziel))                    # SetWorkingDirectory
        _methode(link, 7, ctypes.c_wchar_p)(sprache.text("technik", "verknuepfung"))                             # SetDescription
        _methode(link, 17, ctypes.c_wchar_p, ctypes.c_int)(ziel, 0)                   # SetIconLocation
        _methode(datei, 6, ctypes.c_wchar_p, ctypes.c_int)(lnk, 1)                    # IPersistFile.Save
    finally:
        _freigeben(datei)
        _freigeben(link)


def ziel_von(lnk):
    """Wohin zeigt die Verknüpfung? None, wenn es sie nicht gibt."""
    if not os.path.isfile(lnk):
        return None
    link, datei = _shell_link()
    try:
        _methode(datei, 5, ctypes.c_wchar_p, ctypes.c_uint32)(lnk, 0)                 # IPersistFile.Load
        puffer = ctypes.create_unicode_buffer(1024)
        _methode(link, 3, ctypes.c_wchar_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_uint32)(puffer, 1024, None, 0x4)
        return puffer.value or None
    finally:
        _freigeben(datei)
        _freigeben(link)


def _gleich(a, b):
    return bool(a and b) and os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


def vorhanden(name, ziel):
    """Gibt es die Verknüpfung, und zeigt sie auf dieses Programm? (Zeigt sie woanders hin, gilt sie als fehlend.)"""
    try:
        o = ordner(name)
        return bool(o) and _gleich(ziel_von(os.path.join(o, NAME)), ziel)
    except (OSError, AttributeError):
        return False


def umschalten(name, ziel):
    """Anlegen, wenn sie fehlt, sonst entfernen. -> True, wenn sie jetzt da ist. OSError, wenn es nicht geht."""
    o = ordner(name)
    if not o:
        raise OSError("Ordner nicht gefunden")
    lnk = os.path.join(o, NAME)
    if vorhanden(name, ziel):
        os.remove(lnk)                               # nur die eigene: Sie zeigt nachweislich auf dieses Programm
    else:
        anlegen(ziel, lnk)
    return vorhanden(name, ziel)


def alte_ersetzen(ziel):
    """Verknüpfung mit dem alten Namen, die auf dieses Programm zeigt, durch eine mit dem neuen Namen ersetzen. Fremde bleiben."""
    for name in ORDNER:
        try:
            o = ordner(name)
            alt = os.path.join(o, ALT) if o else ""
            if o and _gleich(ziel_von(alt), ziel):
                if not os.path.isfile(os.path.join(o, NAME)):
                    anlegen(ziel, os.path.join(o, NAME))
                if vorhanden(name, ziel):
                    os.remove(alt)
        except (OSError, AttributeError):
            pass


def nach_dem_bau(ziel, zum_ersten_mal):
    """Beim ersten Bau beide anlegen. Später nur vorhandene auffrischen, damit eine entfernte nicht wiederkommt.
    -> True, wenn alles geklappt hat"""
    gut = True
    alte_ersetzen(ziel)
    for name in ORDNER:
        try:
            o = ordner(name)
            if o and (zum_ersten_mal or os.path.isfile(os.path.join(o, NAME))):
                anlegen(ziel, os.path.join(o, NAME))
                gut = gut and vorhanden(name, ziel)
            gut = gut and bool(o)
        except (OSError, AttributeError):
            gut = False
    return gut
