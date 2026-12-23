"""Fotiqueta Albums: Version, Anleitung und Neuigkeiten öffnen, nach Updates suchen (Muster: gui_system.py von Fotiqueta)."""
import json
import os
import re
import sys
import urllib.error
import urllib.request

import sprache

VERSION = "26.12.23"
PROJEKT = "https://github.com/Weberbeis/fotiqueta-albums"
ORDNER = "Anleitung"                                 # Anleitung\<Sprache>\00_Uebersicht.pdf und Teile, wie in Fotiqueta
# Teil der Anleitung je Quelle des Import-Assistenten (Nutzer 23.12.2026: Doku in Teilen, zu jedem Anbieter ein eigener)
TEILE = {"nextcloud": "04_Nextcloud", "takeout": "05_Google_Fotos", "onedrive": "06_OneDrive", "icloud": "07_iCloud",
         "eigene": "08_Eigene_Alben", "import": "03_Import-Assistent", "export": "09_Export-Assistent"}


def anleitung(teil=None):
    """Datei der Anleitung: die Übersicht aller Teile oder der Teil zu einer Quelle bzw. einem Assistenten"""
    return TEILE.get(teil, "00_Uebersicht") + ".pdf"


def neuigkeiten():
    return "Release_Notes.txt"


def sprachen():
    """Zuerst die Programmsprache, dann Deutsch"""
    return list(dict.fromkeys((sprache.SPRACHE, "de")))


def programm_ordner():
    return os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))


def dokument(name):
    """Anleitung/<Sprache>/name neben dem Programm (oder eine Ebene darüber, EXE in „dist“), sonst die Fassung auf GitHub"""
    for o in (programm_ordner(), os.path.dirname(programm_ordner())):
        for s in sprachen():
            if os.path.isfile(os.path.join(o, ORDNER, s, name)):
                return os.path.join(o, ORDNER, s, name)
    md = name.rsplit(".", 1)[0] + ".md"                  # auf GitHub als Markdown lesbar
    return f"{PROJEKT}/blob/main/{ORDNER}/{sprachen()[0]}/{md}"


def oeffnen(ziel):
    if ziel.startswith("https://") or os.name != "nt":
        import webbrowser
        webbrowser.open(ziel)
    else:
        os.startfile(ziel)


def versions_tupel(text):
    """„v26.12.17“ -> (26, 12, 17); None, wenn keine Version erkennbar ist"""
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", text or "")
    return tuple(int(x) for x in m.groups()) if m else None


def neueste_version(zeitlimit=10):
    """Neueste Freigabe auf GitHub: (Version, Adresse), oder (None, Projektseite), wenn es noch keine gibt. Gesendet wird nur die
    Programmkennung. OSError/ValueError: nicht erreichbar"""
    api = PROJEKT.replace("https://github.com/", "https://api.github.com/repos/") + "/releases/latest"
    anfrage = urllib.request.Request(api, headers={"User-Agent": "Fotiqueta-Alben/" + VERSION, "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(anfrage, timeout=zeitlimit) as a:
            daten = json.loads(a.read(5_000_000).decode("utf-8"))
    except urllib.error.HTTPError as e:
        e.close()
        if e.code == 404:
            return None, PROJEKT
        raise
    if not isinstance(daten, dict):
        raise ValueError("unerwartete Antwort")
    adresse = str(daten.get("html_url") or "")
    if not adresse.startswith(PROJEKT + "/"):        # nur die eigene Seite öffnen
        adresse = PROJEKT + "/releases"
    return str(daten.get("tag_name") or daten.get("name") or ""), adresse


def update_meldung(online):
    """-> (gibt es eine neuere?, Überschrift, Text)"""
    T = sprache.bereich("haupt")
    if online is None:
        return False, T("updates", "keine"), T("updates", "keine_text", version=VERSION)
    o = versions_tupel(online)
    if o is None:
        return False, T("updates", "unlesbar"), T("updates", "unlesbar_text", version=VERSION)
    if o > versions_tupel(VERSION):
        return True, T("updates", "neu", neu=".".join(f"{x:02d}" for x in o)), T("updates", "neu_text", version=VERSION)
    return False, T("updates", "aktuell"), T("updates", "aktuell_text", version=VERSION)
