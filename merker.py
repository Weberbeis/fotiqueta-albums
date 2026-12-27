"""Nextcloud-Alben: kleine Einstellungen, die den Neustart überstehen (Verbindungen ohne Passwort, Pfade).

Liegt in %APPDATA%\\Nextcloud-Alben\\einstellungen.json. Hier kommt NIE ein Passwort hinein (dafür gibt es tresor.py)."""
import json
import os
import threading
import time

DATEI = os.path.join(os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".config"), "Nextcloud-Alben",
                     "einstellungen.json")


_SPERRE = threading.Lock()                           # lesen - ändern - schreiben nie zugleich aus zwei Threads


def lesen_streng():
    """-> dict; {} nur, wenn es die Datei nicht gibt. OSError = gerade gesperrt, ValueError = beschädigt"""
    for versuch in range(4):
        try:
            with open(DATEI, encoding="utf-8") as f:
                werte = json.load(f)
            if not isinstance(werte, dict):
                raise ValueError("kein Verzeichnis")
            return werte
        except FileNotFoundError:
            return {}
        except PermissionError:                      # Virenscanner, Abgleich
            if versuch == 3:
                raise
            time.sleep(0.1)


def lesen():
    """-> dict; fehlt die Datei oder ist sie unlesbar, einfach leer"""
    try:
        return lesen_streng()
    except (OSError, ValueError):
        return {}


def merken(schluessel, wert):
    """-> True, wenn der Wert jetzt gespeichert ist (auch wenn er es schon war). Ist die Datei nur gesperrt, wird nichts
    geschrieben - sonst gingen die übrigen Einstellungen verloren. Eine beschädigte bleibt als „.defekt“ liegen."""
    with _SPERRE:
        return _merken(schluessel, wert)


def _merken(schluessel, wert):
    try:
        try:
            werte = lesen_streng()
        except ValueError:
            os.replace(DATEI, DATEI + ".defekt")
            werte = {}
        if schluessel in werte and werte[schluessel] == wert:
            return True
        werte[schluessel] = wert
        os.makedirs(os.path.dirname(DATEI), exist_ok=True)
        with open(DATEI + ".neu", "w", encoding="utf-8") as f:
            json.dump(werte, f, ensure_ascii=False, indent=1)
            f.flush()
            os.fsync(f.fileno())
        os.replace(DATEI + ".neu", DATEI)
    except OSError:
        return False
    return lesen().get(schluessel) == wert
