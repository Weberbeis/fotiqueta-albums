"""Fotiqueta Albums: Texte aus Sprachdateien, nach dem Muster von ft_sprache.py aus Fotiqueta (Stand 17.12.2026).

Je Sprache ein Ordner, darin je Programmteil genau EINE Datei (der Dateiname ist der Bereich):
    sprachen\\de\\allgemein.json, sprachen\\de\\alben.json, sprachen\\en\\alben.json …
Fehlt ein Text oder eine Datei in der gewählten Sprache, gilt der deutsche; fehlt er auch dort, der letzte Schlüssel. Das
Programm bricht nie an einem Text ab. Regeln für Übersetzer: sprachen\\LIESMICH.txt.

    T = sprache.bereich("alben")
    T("plan", "fertig", anzahl=3)        # {"eins": "1 Foto …", "mehr": "{anzahl} Fotos …"}

Die Sprache gilt ab dem Start (wie in Fotiqueta: Wechsel nach einem Neustart). Gespeichert in den Einstellungen unter „sprache“.
Ohne Einstellung: die Sprache von Fotiqueta, sonst die von Windows."""
import json
import os
import sys

SPRACH_ORDNER = os.path.join(getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__))), "sprachen")
SPRACHE = "de"
RUECKFALL = "de"
EINSTELLUNG = "sprache"
_GELADEN = {}
_WINDOWS_SPRACHEN = {0x07: "de", 0x09: "en", 0x0A: "es"}


def fotiqueta_sprache():
    """Sprache, die in Fotiqueta eingestellt ist (nur lesen), sonst None"""
    basis = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".config")
    try:
        with open(os.path.join(basis, "Fotiqueta", "gui_einstellungen.json"), encoding="utf-8-sig") as f:
            wert = json.load(f).get("SPRACHE")
    except (OSError, ValueError, AttributeError, RecursionError):
        return None
    return wert if isinstance(wert, str) and wert in verfuegbar() else None


def windows_sprache():
    try:
        import ctypes
        code = _WINDOWS_SPRACHEN.get(ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF)
    except Exception:                                # kein Windows
        code = None
    return code if code in verfuegbar() else RUECKFALL


def beim_start(gespeichert):
    """Programmsprache festlegen, BEVOR die Oberfläche entsteht (die Seiten lesen ihre Texte beim Aufbau). -> Kürzel"""
    global SPRACHE
    code = gespeichert if isinstance(gespeichert, str) and gespeichert in verfuegbar() else (fotiqueta_sprache() or windows_sprache())
    if code != SPRACHE:
        SPRACHE = code
        neu_laden()
    return SPRACHE


def setzen(code):
    """Nur für Tests und die Bilder der Anleitung"""
    global SPRACHE
    SPRACHE = code
    neu_laden()


def verfuegbar():
    try:
        return sorted(n for n in os.listdir(SPRACH_ORDNER) if os.path.isfile(os.path.join(SPRACH_ORDNER, n, "allgemein.json")))
    except OSError:
        return []


def namen():
    """[(Kürzel, Name der Sprache in ihr selbst)]"""
    return [(k, (laden(k, "allgemein") or {}).get("sprache") or k) for k in verfuegbar()]


def bereiche(kuerzel=RUECKFALL):
    try:
        return sorted(n[:-5] for n in os.listdir(os.path.join(SPRACH_ORDNER, kuerzel)) if n.endswith(".json"))
    except OSError:
        return []


def laden(kuerzel, bereich_name):
    schluessel = (kuerzel, bereich_name)
    if schluessel not in _GELADEN:
        try:
            with open(os.path.join(SPRACH_ORDNER, kuerzel, bereich_name + ".json"), encoding="utf-8-sig") as f:
                _GELADEN[schluessel] = json.load(f)
        except (OSError, ValueError, RecursionError):
            _GELADEN[schluessel] = None
    return _GELADEN[schluessel]


def neu_laden():
    _GELADEN.clear()


def _suche(daten, pfad):
    for teil in pfad:
        if isinstance(daten, dict) and teil in daten:
            daten = daten[teil]
        else:
            return None
    return daten


def eintrag(*pfad, sprache=None):
    """Roher Eintrag; pfad[0] ist die Datei. Gewählte Sprache, sonst Deutsch, sonst None."""
    for kuerzel in dict.fromkeys((sprache or SPRACHE, RUECKFALL)):
        wert = _suche(laden(kuerzel, pfad[0]), pfad[1:]) if pfad else None
        if wert is not None:
            return wert
    return None


def fuellen(vorlage, **werte):
    """Ein fehlender oder falsch geschriebener Platzhalter (Übersetzung) lässt den Text stehen."""
    try:
        return vorlage.format(**werte) if werte else vorlage
    except (KeyError, IndexError, ValueError, AttributeError):
        return vorlage


def dienst_jetzt():
    """Name des gewählten Fotodienstes für {dienst}, wenn der Aufruf keinen nennt. Das Hauptfenster ersetzt das."""
    return "Nextcloud"


def text(*pfad, **werte):
    """Text unter pfad mit Platzhaltern {name}. {"eins", "mehr"}: anzahl=… wählt die Form; ganze Zahlen mit Tausenderzeichen.
    {dienst} ohne Angabe = der gewählte Dienst (Nextcloud, Google Fotos …)."""
    wert = eintrag(*pfad)
    anzahl = werte.get("anzahl")
    if isinstance(wert, dict) and isinstance(wert.get("eins"), str) and isinstance(wert.get("mehr"), str):
        wert = wert["eins"] if anzahl == 1 else wert["mehr"]
    if isinstance(wert, str) and "{dienst}" in wert and "dienst" not in werte:
        werte["dienst"] = dienst_jetzt()
    for name, w in list(werte.items()):
        if isinstance(w, int) and not isinstance(w, bool):
            werte[name] = zahl(w)
    if not isinstance(wert, str):
        wert = pfad[-1] if pfad else ""
    return fuellen(wert, **werte)


def bereich(name):
    """-> Funktion T(*pfad, **werte) für eine Sprachdatei"""
    return lambda *pfad, **werte: text(name, *pfad, **werte)


def zahl(n):
    """1352 -> „1.352“ (de, es) bzw. „1,352“ (en)"""
    if isinstance(n, float) and n.is_integer():
        n = int(n)
    if isinstance(n, bool) or not isinstance(n, int):
        return str(n)
    zeichen = eintrag("allgemein", "zahl_tausender")
    return f"{n:,}".replace(",", zeichen if isinstance(zeichen, str) else ".")


def dezimal(wert, stellen=1):
    """Kommazahl mit Tausender- und Dezimalzeichen der Sprache: 1234,5"""
    tausender, komma = eintrag("allgemein", "zahl_tausender"), eintrag("allgemein", "zahl_dezimal")
    return f"{wert:,.{stellen}f}".translate(str.maketrans({",": tausender if isinstance(tausender, str) else ".",
                                                           ".": komma if isinstance(komma, str) else ","}))


def anzahl(wort, n):
    """„3 Fotos“: Wort aus allgemein.json › woerter mit Einzahl und Mehrzahl"""
    return text("allgemein", "woerter", wort, anzahl=n)


def datum_zeit(jahr, monat, tag, stunde, minute):
    vorlage = eintrag("allgemein", "datum_zeit")
    return fuellen(vorlage if isinstance(vorlage, str) else "{tag}.{monat}.{jahr} {stunde}:{minute}",
                   jahr=jahr, monat=monat, tag=tag, stunde=stunde, minute=minute)
