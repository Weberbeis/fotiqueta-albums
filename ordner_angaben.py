"""Nextcloud-Alben: Alben in den Ordner-Angaben von Fotiqueta umbenennen (`_Fotiqueta_Ordner.json` in den Fotoordnern).

Fotiqueta trägt dort Alben für ganze Ordner ein und schreibt sie bei jedem Lauf in die Fotos. Bliebe der alte Name stehen, käme
das alte Album zurück. Geändert wird nur der Albumname, alles andere in der Datei bleibt (Vorlage: ft_ordnerangaben.py)."""
import json
import os
import unicodedata

import album_schreiben as asch
import sicherung
import sprache

T = sprache.bereich("technik")

DATEI = "_Fotiqueta_Ordner.json"


class AngabenFehler(Exception):
    pass


def _klein(album):
    """Schreibweise zum Vergleichen, „Venezuela/2019“ = „Venezuela/Venezuela 2019“"""
    teile = [" ".join(t.split()) for t in unicodedata.normalize("NFC", str(album)).replace("|", "/").replace("›", "/").split("/")]
    teile = [t for t in teile if t]
    return asch.schluessel_normal(teile[:-1], teile[-1]).lower() if teile else ""


def _lesen(pfad):
    """(Rohinhalt, Angaben). Beschädigte Dateien beachtet auch Fotiqueta nicht -> (roh, {})."""
    with open(sicherung.lang_pfad(pfad), "rb") as f:
        roh = f.read()
    try:
        d = json.loads(roh.decode("utf-8-sig"))
    except (ValueError, RecursionError):
        d = {}
    return roh, d if isinstance(d, dict) else {}


def _alben(d, feld="alben"):
    return d[feld] if isinstance(d.get(feld), list) else []


def betroffen(wurzel, album):
    """Dateien mit diesem Album: in den Ordnern über wurzel, in wurzel selbst und darunter. Angaben über wurzel gelten auch
    für Nachbarordner; dort nimmt Fotiqueta beim nächsten Lauf den alten Namen heraus („alben_entfernt“, siehe umbenennen)."""
    pfade, o = [], os.path.dirname(os.path.abspath(wurzel))
    while True:
        pfade.append(os.path.join(o, DATEI))
        if os.path.dirname(o) == o:
            break
        o = os.path.dirname(o)
    lang = sicherung.lang_pfad(wurzel)               # auch Ordner über 260 Zeichen (Prüfung 31.12.2026)
    for w, unter, dateien in os.walk(lang):
        unter[:] = sorted(u for u in unter if not os.path.islink(os.path.join(w, u)) and not os.path.isjunction(os.path.join(w, u)))
        if DATEI in dateien:
            pfade.append(os.path.join(wurzel, w[len(lang):].lstrip("\\/"), DATEI))
    erg = []
    for p in pfade:
        if os.path.isfile(sicherung.lang_pfad(p)):
            try:
                d = _lesen(p)[1]
            except OSError as e:
                raise AngabenFehler(T("angaben", "unlesbar", ordner=os.path.dirname(p), art=type(e).__name__)) from None
            if _klein(album) in map(_klein, _alben(d)):
                erg.append(p)
    return erg


def _schreiben(pfad, roh):
    pfad = sicherung.lang_pfad(pfad)
    tmp = pfad + ".tmp"
    try:
        with open(tmp, "wb") as f:
            f.write(roh)
            f.flush()
            os.fsync(f.fileno())
        sicherung._ersetzen(tmp, pfad)
    finally:
        sicherung._weg(tmp)


def umbenennen(pfade, alt, neu):
    """Alle oder keine. -> Funktion, die den Stand davor wiederherstellt"""
    vorher = []

    def zurueck():
        for p, roh in vorher:
            try:
                _schreiben(p, roh)
            except OSError:
                pass
    for p in pfade:
        try:
            roh, d = _lesen(p)
            liste = []
            for a in _alben(d):
                a = neu if _klein(a) == _klein(alt) else a
                if _klein(a) not in map(_klein, liste):
                    liste.append(a)
            if liste == _alben(d):
                continue
            # Wie Fotiqueta (ordner_angaben_speichern): Der alte Name kommt nach „alben_entfernt“, damit Fotiqueta ihn beim
            # nächsten Lauf auch aus den Fotos anderer Ordner nimmt, für die diese Angaben gelten. Der neue Name darf dort nicht
            # stehen, sonst nähme Fotiqueta ihn wieder heraus. Das Zurücknehmen (neu -> alt) stimmt damit von selbst.
            neu_klein = set(map(_klein, liste))
            weg = _alben(d, "alben_entfernt") + [a for a in _alben(d) if _klein(a) not in neu_klein]
            entfernt = []
            for a in weg:
                if _klein(a) not in neu_klein and _klein(a) not in map(_klein, entfernt):
                    entfernt.append(a)
            d["alben"] = liste
            if entfernt:
                d["alben_entfernt"] = entfernt
            else:
                d.pop("alben_entfernt", None)
            _schreiben(p, json.dumps(d, ensure_ascii=False, indent=1).encode("utf-8"))
            vorher.append((p, roh))
        except OSError as e:
            zurueck()
            raise AngabenFehler(T("angaben", "nicht_geaendert", ordner=os.path.dirname(p), art=type(e).__name__)) from None
    return zurueck
