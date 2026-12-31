"""Nextcloud-Alben: Prüfen (nur lesen) und Übertragen (nur hinzufügen). Keine Oberfläche."""
import hashlib
import os
import re
import sys
import time
import unicodedata

import aktualisierung
import album_schreiben as asch
import album_tags as at
import dienst_basis as db
import dienste
import nc_schnittstelle as nc
import ordner_angaben as oa
import sicherung as si
import sprache
import uebergabe

T = sprache.bereich("abgleich")

WARTEN = (2, 5, 15)                                  # Sekunden vor dem nächsten Versuch bei Verbindungsfehlern
NOCHMAL = (None, 502, 503, 504)
NAME_HOECHSTENS = 100                                # wie Fotiqueta


def tausend(n):
    return sprache.zahl(n)


class Programmfehler(str):
    """Meldung zu einem unerwarteten Fehler im Programm; die Seiten hängen dann keine Beruhigung wie „nichts geändert“ an"""


def zweig():
    return asch.zweig_neu()


def _geduldig(aufruf, stopp):
    """Bei kurzer Störung einige Male wiederholen. Das ist gefahrlos: Ein zweites Hinzufügen ändert nichts."""
    for pause in (*WARTEN, None):
        try:
            return aufruf()
        except db.DienstFehler as e:
            if e.status not in NOCHMAL or pause is None:
                raise
        ende = time.monotonic() + pause
        while time.monotonic() < ende:
            if stopp():
                raise at.Gestoppt
            time.sleep(0.1)


def _klein(name):
    """Zum Vergleichen: gleiche Schreibweise der Umlaute, ohne Groß/klein. Nicht casefold, das machte aus „ß“ ein „ss“."""
    return unicodedata.normalize("NFC", name).lower()


def _albuminhalt(wolke, name, stopp):
    """{ID: Dateiname}, oder None, wenn das Album seit dem Auflisten gelöscht wurde"""
    try:
        return _geduldig(lambda: wolke.album_inhalt(name), stopp)
    except db.DienstFehler as e:
        if e.status == 404:
            return None
        raise


def verbinden(server, benutzer, passwort, art="nextcloud", angaben=(), melden=None, stopp=lambda: False):
    """Nur anmelden und die Alben ansprechen. -> (Verbindung, Version des Dienstes, Namen der vorhandenen Alben)"""
    wolke = dienste.verbinden(art, server, benutzer, passwort, angaben)
    if melden is not None and hasattr(wolke, "beobachten"):        # z. B. Takeout: Einlesen dauert, „Stoppen“ zählt
        wolke.beobachten(_weiter(T("melden", "export_lesen"), melden, stopp), stopp)
    _uid, version = wolke.anmelden()
    return wolke, version, wolke.alben()


VERSION = "Nextcloud-Alben " + aktualisierung.VERSION
# Name des Laufs in den Sicherungen (seite_sicherungen übersetzt „Nextcloud → Fotos“)
VORGANG_ZURUECK = {"nextcloud": "Nextcloud → Fotos", "zipalben": "Album-ZIPs → Fotos", "takeout": "Google Fotos → Fotos"}


def _ordner_pruefen(ordner, konten, server, benutzer, art="nextcloud"):
    """-> (voller Pfad, Angaben für dienste.verbinden, z. B. das passende Konto des Nextcloud-Clients)"""
    ordner = os.path.abspath(ordner)
    if not os.path.isdir(ordner):
        raise at.TagFehler(T("ordner_fehlt"))
    _sicherung_pruefen(si.ordner_finden(), ordner, at.TagFehler)
    angaben = dienste.ordner_pruefen(art, ordner, konten, server, benutzer)
    if angaben is None:
        raise at.TagFehler(T("nicht_in_nextcloud"))
    return ordner, angaben


def _sicherung_pruefen(sicherung_ordner, bild_ordner, fehler):
    """Sicherungsordner und Bilderordner ineinander: Die Sicherungskopien gälten als Fotos und bekämen selbst die Tags
    (si.ueberschneidet). Schon der Plan wäre falsch - deshalb beim Prüfen UND vor jedem Schreiben."""
    if si.ueberschneidet(sicherung_ordner, bild_ordner):
        raise fehler(T("sicherung_ueberschneidet", sicherung=sicherung_ordner))


def dienst_name(art):
    """Name des Dienstes in der gewählten Sprache (Nextcloud, Google Fotos)"""
    return sprache.text("haupt", "dienste", art or "nextcloud")


def _weiter(text, melden, stopp):
    """Für finden(): vor jedem Schritt melden und auf „Stoppen“ achten."""
    def weiter(i, n):
        if stopp():
            raise at.Gestoppt
        melden(text, i, n)
    return weiter


def pruefen(server, benutzer, passwort, ordner, konten, melden=lambda text, i=0, n=0: None, stopp=lambda: False,
            verbunden=lambda version: None, art="nextcloud"):
    """Nur lesen. -> dict: wolke, version, Zähler und „alben“, je Album: name, schluessel, fotos, ids, gibt_es, gesamt (Fotos
    im Album in Nextcloud), da, neu [(Foto, Teile, ID)], fehlt [(Foto, Grund)]"""
    if dienste.nur_lesen(art):                       # vor jedem Lesen: hier kann nichts verknüpft werden
        raise db.NurLesen(f"Fotos -> {art}: Dieser Dienst kann nur lesen")
    ordner, angaben = _ordner_pruefen(ordner, konten, server, benutzer, art)
    melden(T("melden", "anmeldung"))
    wolke, version, vorhandene = verbinden(server, benutzer, passwort, art, angaben, melden, stopp)
    verbunden(version)
    melden(T("melden", "suchen"))
    fotos, online = at.fotos_suchen(ordner, stopp)
    je_foto, unlesbar = at.alben_lesen(fotos, lambda i, n: melden(T("melden", "lesen"), i, n), stopp)
    alben = at.nach_alben(je_foto)

    gesucht = sorted({f for a in alben for f in a["fotos"]})
    gefunden = {}                                    # Foto -> (Ziel für ins_album, ID) oder (None, Grund)
    for f, x in wolke.finden(gesucht, weiter=_weiter(T("melden", "ordner"), melden, stopp),
                             aufrufen=lambda aufruf: _geduldig(aufruf, stopp)).items():
        if not isinstance(x, db.Fundstelle):
            gefunden[f] = (None, T("grund", x))
        elif not x.eigene:
            gefunden[f] = (None, T("grund", "fremd"))
        else:
            gefunden[f] = (x.ziel, x.id)

    exakt = set(vorhandene)
    klein = {_klein(n): n for n in vorhandene}
    belegt = {_klein(a["name"]) for a in alben}
    for i, a in enumerate(alben, 1):
        if stopp():
            raise at.Gestoppt
        melden(T("melden", "alben"), i, len(alben))
        lang = _klein(" - ".join(a["schluessel"].split("/")))
        if a["name"] not in exakt and _klein(a["name"]) in klein:
            a["name"] = klein[_klein(a["name"])]     # vorhandene Schreibweise nehmen, kein zweites Album
        elif a["name"] not in exakt and lang in klein and lang not in belegt:
            a["name"] = klein[lang]                  # früher mit langem Namen angelegt („Karin - Urlaub“): dabei bleiben
        drin = _albuminhalt(wolke, a["name"], stopp) if a["name"] in exakt else None
        a["gibt_es"], drin = drin is not None, set(drin or ())
        a.update(gesamt=len(drin), da=0, neu=[], fehlt=[], fehler=[], dazu=0, fertig=False)
        gesehen = set()
        for f in a["fotos"]:
            teile, wert = gefunden[f]
            if teile is None:
                a["fehlt"].append((f, wert))
            elif wert in drin or wert in gesehen:
                a["da"] += 1
            else:
                a["neu"].append((f, teile, wert))
                gesehen.add(wert)
        a["gewaehlt"] = bool(a["neu"]) and not a["unklar"]
    nur_dort = {}
    for name in sorted(exakt - {a["name"] for a in alben}, key=str.lower):
        drin = _albuminhalt(wolke, name, stopp)
        if drin is not None:
            nur_dort[name] = len(drin)
    return {"nur_dort": nur_dort, "wolke": wolke, "version": version, "ordner": ordner, "alben": alben, "fotos": len(fotos), "online": online,
            "unlesbar": unlesbar, "ohne": sum(not k for k in je_foto.values()), "mit": sum(bool(k) for k in je_foto.values())}


def uebertragen(stand, melden=lambda text, i=0, n=0: None, stopp=lambda: False):
    """Gewählte Alben anlegen bzw. ergänzen. Nach jedem Album wird am Server nachgezählt, auch nach „Stoppen“."""
    wolke = stand["wolke"]
    arbeit = [a for a in stand["alben"] if a["gewaehlt"] and a["neu"] and not a["unklar"]]
    n, i = sum(len(a["neu"]) for a in arbeit), 0
    for a in arbeit:
        if stopp():
            raise at.Gestoppt
        gestoppt, versucht, a["fehler"] = False, [], []
        if not a["gibt_es"]:
            _geduldig(lambda: wolke.album_anlegen(a["name"]), stopp)
            a["gibt_es"] = True
        for foto, teile, nr in a["neu"]:
            if stopp():
                gestoppt = True
                break
            try:
                _geduldig(lambda: wolke.ins_album(teile, a["name"]), stopp)
                versucht.append((foto, nr, T("grund", "nicht_im_album")))
            except at.Gestoppt:
                gestoppt = True
                break
            except db.DienstFehler as e:
                if e.status in (None, 401, 429, 502, 503, 504):
                    raise
                versucht.append((foto, nr, T("grund", "weg") if e.status == 404 else str(e)))
            i += 1
            melden(a["name"], i, n)
        melden(T("melden", "nachzaehlen", album=a["name"]), i, n)
        try:                                         # nicht den Antworten glauben, sondern nachsehen
            drin = _geduldig(lambda: wolke.album_ids(a["name"]), lambda: False)
        except db.DienstFehler as e:
            if e.status != 404:
                raise
            drin, a["gibt_es"] = set(), False         # Album wurde inzwischen gelöscht
        a["fehler"] = [(f, text) for f, nr, text in versucht if nr not in drin]
        a["dazu"] += sum(nr in drin for _f, _t, nr in a["neu"])
        a["da"] += sum(nr in drin for _f, _t, nr in a["neu"])
        a["neu"] = [x for x in a["neu"] if x[2] not in drin]
        a["gesamt"], a["fertig"] = len(drin), not a["neu"]
        if gestoppt:
            raise at.Gestoppt


# ---- Nextcloud -> Fotos ------------------------------------------------------------------------------------------------
# Fotos, die das Programm liest, aber nicht taggen kann (Fotiqueta kann nur JPG, PNG, WebP zurücknehmen): beim Namen nennen
FOTO_OHNE_TAG = (".heic", ".heif", ".gif", ".tif", ".tiff", ".bmp", ".dng", ".raw", ".cr2", ".cr3", ".nef", ".arw", ".avif")
GERAETENAMEN = {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(1, 10)), *(f"lpt{i}" for i in range(1, 10))}


def _ordnername(name):
    """Albumname als Ordnername. Mit Punkt am Anfang („... am Meer“) gälte der Ordner als versteckt, und die Fotos darin
    würden nie mehr gefunden (album_tags.kein_fotoordner, Prüfung 31.12.2026)"""
    n = _windows_name(name)
    return "_" + n if at.kein_fotoordner(n) else n


def _windows_name(name):
    """Unter Windows erlaubter Name: verbotene Zeichen durch „_“, ohne Punkte/Leerzeichen am Ende, kein Gerätename
    („CON“, „NUL“ …)"""
    n = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name).strip().rstrip(". ")
    if n.split(".")[0].lower() in GERAETENAMEN:
        n = "_" + n
    return n or "_"


def _dateiname(name):
    """Dateiname eines Fotos aus der Quelle für Windows: ohne Ordner davor, verbotene Zeichen durch „_“ (ZIP-Dateien vom
    Mac dürfen „:“ und „?“ enthalten), die Endung bleibt"""
    n = name.replace("\\", "/").rsplit("/", 1)[-1]
    stamm, endung = os.path.splitext(n)
    return _windows_name(stamm) + re.sub(r'[<>:"/\\|?*\x00-\x1f ]', "", endung)


def _frei(pfad, belegt):
    """Freier Dateiname: „IMG_1.jpg“, sonst „IMG_1 (2).jpg“ … (weder vorhanden noch schon verplant)"""
    stamm, endung = os.path.splitext(pfad)
    nr, p = 1, pfad
    while os.path.exists(si.lang_pfad(p)) or os.path.normcase(p) in belegt:
        nr += 1
        p = f"{stamm} ({nr}){endung}"
    return p


def _namen_mit_nummer(pfad):
    """Vorhandene Dateien „IMG_1.jpg“, „IMG_1 (2).jpg“, „IMG_1 (3).jpg“ … bis zur ersten Lücke"""
    stamm, endung = os.path.splitext(pfad)
    nr, p = 1, pfad
    while os.path.exists(si.lang_pfad(p)):
        yield p
        nr += 1
        p = f"{stamm} ({nr}){endung}"


def pruefen_zurueck(server, benutzer, passwort, ordner, konten, melden=lambda text, i=0, n=0: None, stopp=lambda: False,
                    verbunden=lambda version: None, art="nextcloud", auspacken=None):
    """Nur lesen: Welche Fotos liegen in Nextcloud in einem Album, haben am PC aber noch keinen Album-Tag dafür?
    -> wie pruefen(); „neu“ sind die Fotos, in die der Tag käme. Es ist noch kein Album ausgewählt.
    auspacken = Zielordner (nur bei Dateien am PC: Album-ZIPs, Takeout): Fotos, die nicht im Bilderordner liegen, kommen
    beim Schreiben nach <Ziel>\\<Album>\\<Name> und bekommen dort den Tag (Nutzer 22.12.2026). Im Plan stehen sie schon
    unter „neu“ mit diesem Pfad; stand["auspacken"] = {Pfad: ID}."""
    ordner, angaben = _ordner_pruefen(ordner, konten, server, benutzer, art)
    melden(T("melden", "anmeldung"))
    wolke, version, namen = verbinden(server, benutzer, passwort, art, angaben, melden, stopp)
    verbunden(version)
    if hasattr(wolke, "liegt_in") and wolke.liegt_in(ordner):
        raise at.TagFehler(T("export_im_bilderordner"))
    inhalt = {}
    for i, name in enumerate(sorted(namen, key=str.lower), 1):
        if stopp():
            raise at.Gestoppt
        melden(T("melden", "alben_lesen", dienst=dienst_name(wolke.art)), i, len(namen))
        drin = _albuminhalt(wolke, name, stopp)
        if drin is not None:
            inhalt[name] = {i: n for i, n in drin.items() if not at.ist_video(n)}     # Videos: ignoriert
    melden(T("melden", "suchen"))
    da, online = at.fotos_suchen(ordner, stopp)
    online = set(online)
    gesucht = {i for alb in inhalt.values() for i in alb}
    namen = {_klein(n) for alb in inhalt.values() for n in alb.values()}
    je_id = {}                                       # Datei-ID -> Foto am PC (gleicher Name allein genügt nicht)
    for f, x in wolke.finden([*da, *sorted(online)], online=online, auswahl=lambda n: _klein(n) in namen,
                             weiter=_weiter(T("melden", "zuordnen"), melden, stopp),
                             aufrufen=lambda aufruf: _geduldig(aufruf, stopp)).items():
        if isinstance(x, db.Fundstelle) and x.id in gesucht:
            je_id[x.id] = f
    ziel_fuer, vorhanden = {}, {}                    # ID -> geplanter Pfad im Zielordner / dort schon ausgepackt
    mehrdeutig = set(getattr(wolke, "nicht_auspacken", ()))      # am PC vorhanden, aber nicht eindeutig welches Foto
    if auspacken and hasattr(wolke, "auspacken"):
        belegt = set()
        for name, eintraege in sorted(inhalt.items(), key=lambda e: e[0].lower()):
            for i, n in sorted(eintraege.items(), key=lambda e: _klein(e[1])):
                if i in je_id or i in ziel_fuer or i in vorhanden or i in mehrdeutig or not n.lower().endswith(asch.ENDUNGEN):
                    continue
                p = os.path.join(auspacken, _ordnername(name), _dateiname(n))
                frueher = next((q for q in _namen_mit_nummer(p) if wolke.gehoert(q, i)), None)
                if frueher:                          # schon einmal ausgepackt (auch als „IMG_1 (2).jpg“)
                    vorhanden[i] = frueher
                    continue
                p = _frei(p, belegt)
                belegt.add(os.path.normcase(p))
                ziel_fuer[i] = p
        je_id.update(vorhanden)
    lesbar = [f for f in dict.fromkeys(je_id.values()) if f not in online and f.lower().endswith(asch.ENDUNGEN)]
    tags, unlesbar = at.alben_lesen(lesbar, lambda i, n: melden(T("melden", "lesen"), i, n), stopp)
    unlesbar = set(unlesbar)

    alben = []
    for name, eintraege in inhalt.items():
        # Gibt es den Album-Tag schon in anderen Fotos, gilt dessen Schreibweise samt Oberalbum
        treffer = [k for i in eintraege if i in je_id for k in tags.get(je_id[i], ()) if asch.passt(k, name)]
        sauber = asch.name_sauber(name)
        a = {"name": name, "schluessel": max(treffer, key=treffer.count) if treffer else sauber, "lang": False,
             "unklar": sauber != unicodedata.normalize("NFC", name) or name in (".", ".."), "gibt_es": True, "gesamt": len(eintraege), "da": 0, "neu": [],
             "fehlt": [], "fehler": [], "dazu": 0, "fertig": False, "gewaehlt": False}
        for i, n in sorted(eintraege.items(), key=lambda e: _klein(e[1])):
            f = je_id.get(i)
            if f is None and i in ziel_fuer:
                a["neu"].append((ziel_fuer[i], None, i))
            elif f is None:
                if i in mehrdeutig:
                    grund = T("grund", "mehrdeutig")
                elif n.lower().endswith(asch.ENDUNGEN):
                    grund = T("grund", "nicht_im_ordner")
                elif n.lower().endswith(FOTO_OHNE_TAG):      # iPhone-Originale sind oft HEIC: kein „Video“
                    grund = T("grund", "format", endung=os.path.splitext(n)[1][1:].upper())
                else:
                    grund = T("grund", "video")
                a["fehlt"].append((os.path.join(ordner, n), grund))
            elif f in online:
                a["fehlt"].append((f, T("grund", "online")))
            elif f in unlesbar or not f.lower().endswith(asch.ENDUNGEN):
                a["fehlt"].append((f, T("grund", "dateiart")))
            elif any(asch.passt(k, name) for k in tags[f]):
                a["da"] += 1
            else:
                a["neu"].append((f, None, i))
        a["fotos"] = list(eintraege)
        alben.append(a)
    return {"zurueck": True, "wolke": wolke, "version": version, "ordner": ordner, "alben": alben, "fotos": len(da) + len(online),
            "online": [], "unlesbar": [], "ohne": 0, "mit": len(lesbar), "auspacken": {p: i for i, p in ziel_fuer.items()},
            "ziel": auspacken if ziel_fuer else None, "ausgepackt": {p: i for i, p in vorhanden.items()},
            "groessen": {p: wolke.groesse(i) for i, p in ziel_fuer.items()},
            "hinweise": [*getattr(wolke, "hinweise", ()), *getattr(wolke, "hinweise_finden", ())]}


def platz_auspacken(stand, fotos, sicherung_ordner, vorhandene=()):
    """(reicht, Satz): Platz für die Fotos, die erst ausgepackt werden - am Ziel und, weil auch sie vor dem Schreiben
    gesichert werden, im Sicherungsordner. vorhandene = Fotos am PC, die im selben Lauf gesichert werden: Ihr Platz
    zählt im Sicherungsordner mit (liegt alles auf demselben Laufwerk, wird zusammengerechnet)."""
    braucht = sum((stand.get("groessen") or {}).get(f, 0) for f in fotos)
    ziel = stand.get("ziel")
    if not braucht or not ziel:
        return True, ""
    dazu = 0
    for f in vorhandene:
        try:
            dazu += os.path.getsize(si.lang_pfad(f))
        except OSError:
            pass
    frei_ziel, frei_sicherung = si.freier_platz(ziel), si.freier_platz(sicherung_ordner)

    def laufwerk(ordner):
        o = os.path.abspath(ordner)
        while not os.path.isdir(o) and os.path.dirname(o) != o:
            o = os.path.dirname(o)
        try:
            return os.stat(o).st_dev
        except OSError:
            return o
    zusammen = laufwerk(ziel) == laufwerk(sicherung_ordner)
    am_ziel = braucht * 2 + dazu if zusammen else braucht
    ziel_reicht = frei_ziel is None or frei_ziel - am_ziel >= si.PLATZ_RESERVE
    sicherung_reicht = zusammen or frei_sicherung is None or frei_sicherung - braucht - dazu >= si.PLATZ_RESERVE
    reicht = ziel_reicht and sicherung_reicht
    nicht = " " + T("platz_auspacken", "reicht_nicht", reserve=si.groesse_text(si.PLATZ_RESERVE))
    if ziel_reicht and not sicherung_reicht:         # zwei Laufwerke, es fehlt im Sicherungsordner: dessen Zahlen nennen
        return False, T("platz_auspacken", "braucht", groesse=si.groesse_text(braucht + dazu),
                        frei=si.groesse_text(frei_sicherung)) + nicht
    satz = T("platz_auspacken", "braucht", groesse=si.groesse_text(am_ziel),
             frei=si.groesse_text(frei_ziel) if frei_ziel is not None else "?")
    return reicht, satz if reicht else satz + nicht


def _inhalt_gleich(foto, sicherung):
    """Ist das Foto Byte für Byte gleich seiner Sicherung? Datum und Größe reichen nicht: Das Datum bleibt beim Schreiben (-P)
    immer gleich, und ein gleich langer neuer Name ändert die Größe nicht. Im Zweifel False - dann bleibt die Sicherung."""
    # Nicht filecmp.cmp: Es merkt sich Ergebnisse nach Größe und Datum - bei gleichem Datum (-P) käme ein altes "gleich" zurück.
    try:
        with open(si.lang_pfad(foto), "rb") as x, open(si.lang_pfad(sicherung), "rb") as y:
            if os.fstat(x.fileno()).st_size != os.fstat(y.fileno()).st_size:
                return False
            while True:
                tx, ty = x.read(1 << 20), y.read(1 << 20)
                if tx != ty:
                    return False
                if not tx:
                    return True
    except (OSError, si.SicherungFehler):
        return False


class Schreibsperre(uebergabe.Schreibsperre):
    """Gemeinsame Schreibsperre mit Fotiqueta, strenger: uebergabe.py (in beiden Programmen gleich) schreibt ohne Sperre
    weiter, wenn Windows sie nicht hergibt. Das kommt aber gerade dann vor, wenn Fotiqueta als Administrator läuft und
    schreibt. Hier deshalb mit einer Meldung abbrechen; geändert ist zu diesem Zeitpunkt noch nichts (Prüfung 31.12.2026)."""

    def __enter__(self):
        super().__enter__()
        if uebergabe.os.name == "nt" and not self.griff:
            raise at.TagFehler(T("sperre_fehler"))
        return self


def _sperre(melden, stopp=lambda: False):
    """Nie beide Programme zugleich in dieselben Fotos"""
    return Schreibsperre(warten=lambda: melden(T("melden", "warten_fotiqueta")), stopp=stopp, abbruch=at.Gestoppt)


def _tags_schreiben(auftraege, sicherung_ordner, bild_ordner, vorgang, melden, stopp, zusatz=None, lauf=None):
    with _sperre(melden, stopp):
        return _tags_schreiben_gesperrt(auftraege, sicherung_ordner, bild_ordner, vorgang, melden, stopp, zusatz, lauf)


def _tags_schreiben_gesperrt(auftraege, sicherung_ordner, bild_ordner, vorgang, melden, stopp, zusatz=None, lauf=None):
    """auftraege = [(Foto, Alben dazu, Alben weg, Gewicht für den Fortschritt)]. Je Foto: frisch lesen, sichern, schreiben. Am
    Ende werden alle geschriebenen Fotos noch einmal gelesen und mit dem Plan verglichen.
    -> (Ordner der Sicherung oder None, {erledigte Fotos}, {Foto: Fehler}, gestoppt, Abbruch-Fehler oder None)"""
    n, i, gestoppt, abbruch = sum(x[3] for x in auftraege), 0, False, None
    lauf = lauf or si.Lauf(sicherung_ordner, bild_ordner, VERSION, vorgang, zusatz)
    soll, fehler = {}, {}
    try:
        for f, dazu, weg, gewicht in sorted(auftraege, key=lambda x: x[0].lower()):
            if stopp():
                gestoppt = True
                break
            gesichert = False
            try:
                meta = asch.lesen([f]).get(f)
                if meta is None:
                    raise asch.SchreibFehler(T("grund", "weg" if not os.path.exists(si.lang_pfad(f)) else "nicht_lesbar"))
                felder = asch.plan(meta, dazu, f, weg)
                if felder:
                    lauf.sichern(f)
                    gesichert = True
                    try:
                        asch.schreiben(f, felder, meta["iptc_alt"])
                    except asch.SchreibFehler:
                        if _inhalt_gleich(f, si.ziel(f, lauf.ordner)):
                            lauf.verwerfen(f)        # Inhalt unverändert, die Sicherung wird nicht gebraucht
                        raise
                soll[f] = felder
            except si.PlatzFehlt as e:
                abbruch = e
                break
            except (asch.SchreibFehler, si.SicherungFehler, at.TagFehler) as e:
                fehler[f] = str(e)
            except OSError as e:
                fehler[f] = T("grund", "gesperrt", art=type(e).__name__) + (T("grund", "gesichert") if gesichert else "")
            i += gewicht
            melden(T("melden", "schreiben"), i, n)
    finally:
        lauf.beenden()
    if soll:
        melden(T("melden", "kontrolle"))
        try:
            ist, warum = asch.lesen(list(soll)), T("grund", "kontrolle")
        except at.TagFehler as e:                    # geschrieben ist trotzdem, das darf nicht untergehen
            ist, warum = {}, T("grund", "keine_kontrolle", grund=str(e).rstrip("."))
        namen = {"XMP:Subject": "Subject", "IPTC:Keywords": "Keywords", **{x[0]: x[1] for x in asch.PFAD_FELDER}}
        for f, felder in soll.items():
            if f not in ist or any(ist[f][namen[k]] != [asch.eine_zeile(w) for w in werte] for k, werte in felder.items()):
                fehler[f] = warum
    return lauf.ordner if lauf.anzahl else None, soll.keys() - fehler.keys(), fehler, gestoppt, abbruch


def schreiben_zurueck(stand, sicherung_ordner, melden=lambda text, i=0, n=0: None, stopp=lambda: False):
    """Album-Tags der gewählten Alben in die Fotos schreiben. -> Ordner der Sicherung oder None"""
    stand["sicherung"], stand["ausgepackt_jetzt"] = None, 0      # Angaben eines früheren Durchgangs gelten nicht mehr
    _sicherung_pruefen(sicherung_ordner, stand["ordner"], si.SicherungFehler)
    arbeit = [a for a in stand["alben"] if a["gewaehlt"] and a["neu"] and not a["unklar"]]
    je_foto = {}
    for a in arbeit:
        for f, _t, _i in a["neu"]:
            je_foto.setdefault(f, []).append(a["schluessel"])
    aus, ausgepackt, nicht = stand.get("auspacken") or {}, {}, {}
    noetig = [f for f in je_foto if f in aus and not os.path.exists(si.lang_pfad(f))]
    # Beim Plan war der Platz frei. Liegt dort inzwischen eine Datei, bekommt sie den Tag nur, wenn sie wirklich dieses
    # Album-Foto ist (gleiche Bytes) - nie ein fremdes Foto, das zufällig so heißt (Durchsicht 23.12.2026).
    fehlt = set(noetig)
    for f in [f for f in je_foto if f in aus and f not in fehlt]:
        if not stand["wolke"].gehoert(f, aus[f]):
            nicht[f] = T("grund", "platz_belegt")
            del je_foto[f]
    reicht, satz = platz_auspacken(stand, noetig, sicherung_ordner, [f for f in je_foto if f not in aus])
    if not reicht:                                   # vorher abbrechen statt je Foto ein Fehler bei voller Platte
        raise si.PlatzFehlt(satz)
    for nr, f in enumerate(noetig, 1):               # fehlende Fotos erst auspacken, dann wie alle anderen taggen
        if stopp():
            break
        melden(T("melden", "auspacken"), nr, len(noetig))
        try:
            stand["wolke"].auspacken(aus[f], si.lang_pfad(f))    # auch über 260 Zeichen (langer Albumname)
            ausgepackt[f] = aus[f]
        except db.DienstFehler as e:                 # einzelnes Foto: im Bericht, die anderen gehen weiter
            nicht[f] = str(e)
            del je_foto[f]
        except Exception as e:                       # beschädigte ZIP, Platz belegt …: kein Rohtext von Python in der Liste
            nicht[f] = T("grund", "nicht_ausgepackt", art=type(e).__name__)
            del je_foto[f]
    if noetig and hasattr(stand["wolke"], "schliessen"):
        stand["wolke"].schliessen()
    # Schon jetzt: Endet der Lauf hier oder beim Warten auf Fotiqueta, nennt die Meldung, was schon ausgepackt ist
    stand["ausgepackt_jetzt"] = len(ausgepackt)
    if stopp() and noetig:
        raise at.Gestoppt
    stand["sicherung"], erledigt, fehler, gestoppt, abbruch = _tags_schreiben(
        [(f, k, (), len(k)) for f, k in je_foto.items()], sicherung_ordner, stand["ordner"],
        VORGANG_ZURUECK.get(getattr(stand.get("wolke"), "art", "nextcloud"), "Nextcloud → Fotos"), melden, stopp)
    fehler = {**fehler, **nicht}
    merken = {f: aus.get(f) or (stand.get("ausgepackt") or {}).get(f) for f in erledigt}
    merken = {f: i for f, i in merken.items() if i}
    if merken and hasattr(stand["wolke"], "zuordnungen_merken"):      # mit Tag stimmen die Bytes nicht mehr
        stand["wolke"].zuordnungen_merken(merken)
    for a in arbeit:
        fertig = [x for x in a["neu"] if x[0] in erledigt]
        a["fehler"] = [(x[0], fehler[x[0]]) for x in a["neu"] if x[0] in fehler]
        a["neu"] = [x for x in a["neu"] if x not in fertig]
        a["da"] += len(fertig)
        a["dazu"] = len(fertig)
        a["fertig"] = not a["neu"]
    if abbruch:
        raise abbruch
    if gestoppt:
        raise at.Gestoppt
    return stand["sicherung"]


# ---- Alben auflisten und umbenennen --------------------------------------------------------------------------------------
def albenliste(stand):
    """Aus dem Ergebnis von pruefen(): alle Alben, auch die nur in Nextcloud. -> [{name, schluessel (None = kein Tag), fotos,
    gesamt (None = nicht in Nextcloud), unteralben}]"""
    schluessel = [a["schluessel"].lower() for a in stand["alben"]]
    erg = [{"name": a["name"], "schluessel": a["schluessel"], "fotos": a["fotos"], "gesamt": a["gesamt"] if a["gibt_es"] else None,
            "unklar": a["unklar"], "unteralben": any(k.startswith(a["schluessel"].lower() + "/") for k in schluessel)} for a in stand["alben"]]
    erg += [{"name": n, "schluessel": None, "fotos": [], "gesamt": z, "unklar": False, "unteralben": False} for n, z in stand["nur_dort"].items()]
    return sorted(erg, key=lambda a: a["name"].lower())


def neuer_name(stand, album, eingabe):
    """Prüft einen neuen Albumnamen. -> (Name, Schlüssel oder None, Hinweis). TagFehler mit Grund, wenn es nicht geht."""
    name = " ".join(unicodedata.normalize("NFC", eingabe).split())
    if not name:
        raise at.TagFehler(T("name", "leer"))
    if asch.name_sauber(name) != name or name in (".", "..") or any(ord(z) < 32 for z in name):
        raise at.TagFehler(T("name", "zeichen"))
    if len(name) > NAME_HOECHSTENS:
        raise at.TagFehler(T("name", "zu_lang", zeichen=len(name), grenze=NAME_HOECHSTENS))
    if album["unklar"]:
        raise at.TagFehler(T("name", "unklar"))
    if album["unteralben"]:
        raise at.TagFehler(T("name", "unteralben"))
    schluessel = None
    if album["schluessel"]:
        schluessel = asch.schluessel_normal(album["schluessel"].split("/")[:-1], name)
        name = schluessel.split("/")[-1]
    if name == album["name"]:
        raise at.TagFehler(T("name", "gleich"))
    if _klein(name) == _klein(album["name"]) or schluessel and schluessel.lower() == album["schluessel"].lower():
        raise at.TagFehler(T("name", "gross_klein"))
    anderes = next((a for a in albenliste(stand) if a["name"] != album["name"] and name.lower() in (
        _klein(a["name"]), (a["schluessel"] or "").split("/")[-1].lower())), None)
    if anderes and (album["gesamt"] is not None or not album["fotos"]):
        raise at.TagFehler(T("name", "gibt_es", name=anderes["name"]))
    if anderes:                                      # Rest eines unterbrochenen Umbenennens: Album gibt es nur noch in den Tags
        return anderes["name"], anderes["schluessel"] or schluessel, T("name", "kommen_dazu", name=anderes["name"])
    return name, schluessel, ""


def umbenennen(stand, album, name, schluessel, sicherung_ordner, melden=lambda text, i=0, n=0: None, stopp=lambda: False):
    """Album umbenennen: zuerst die Ordner-Angaben von Fotiqueta und Nextcloud (zusammen ganz oder gar nicht), dann die Tags in
    den Fotos. -> {nextcloud, fotos, angaben, fehler: [(Foto, Grund)], rest, abbruch}. NcFehler, AngabenFehler: nichts geändert.
    Der Lauf (mit „angaben“ und „nextcloud“ im Kopf) entsteht VOR jeder Änderung - auch ohne Fotos lässt sich unter
    „Sicherungen“ alles zurücknehmen. Steht „nextcloud“ im Kopf, das Umbenennen dort aber nicht geklappt hat, wird es wieder
    entfernt; bricht das Programm dazwischen ab, merkt das Zurücknehmen, dass es den neuen Namen in Nextcloud nicht gibt.
    Die Schreibsperre mit Fotiqueta gilt für den ganzen Vorgang und wird VOR der ersten Änderung geholt (Durchsicht
    23.12.2026): „Stoppen“ beim Warten auf Fotiqueta ändert dann nichts - vorher war Nextcloud schon umbenannt, die Fotos
    aber nicht. Nur wenn es weder Fotos noch einen Album-Tag gibt (Album nur in Nextcloud), braucht es keine Sperre."""
    _sicherung_pruefen(sicherung_ordner, stand["ordner"], si.SicherungFehler)
    if not (album["fotos"] or schluessel):
        return _umbenennen(stand, album, name, schluessel, sicherung_ordner, melden, stopp)
    with _sperre(melden, stopp):
        return _umbenennen(stand, album, name, schluessel, sicherung_ordner, melden, stopp)


def _umbenennen(stand, album, name, schluessel, sicherung_ordner, melden, stopp):
    dateien = oa.betroffen(stand["ordner"], album["schluessel"]) if schluessel else []
    angaben = {"alt": album["schluessel"], "neu": schluessel, "dateien": dateien} if dateien else None
    erg = {"nextcloud": False, "fotos": 0, "angaben": len(dateien), "fehler": [], "rest": 0, "abbruch": ""}
    zusatz = {"angaben": angaben} if angaben else {}
    if album["gesamt"] is not None:
        zusatz["nextcloud"] = {"alt": album["name"], "neu": name, "konto": _konto(stand["wolke"])}
    lauf = si.Lauf(sicherung_ordner, stand["ordner"], VERSION, f"„{album['name']}“ in „{name}“ umbenannt", zusatz)  # bleibt deutsch (Format der Läufe)
    if zusatz:
        try:
            lauf.anlegen()
        except OSError as e:
            raise si.SicherungFehler(si.T("fehler", "nicht_moeglich", art=type(e).__name__)) from None
    try:
        zurueck = oa.umbenennen(dateien, album["schluessel"], schluessel) if dateien else lambda: None
    except Exception:
        _leeren_lauf_weg(lauf)
        raise
    try:
        erg["nextcloud"] = _in_nextcloud_umbenennen(stand["wolke"], album, name, melden)
    except Exception:
        zurueck()
        _leeren_lauf_weg(lauf)
        raise
    if not erg["nextcloud"] and "nextcloud" in lauf.kopf:
        del lauf.kopf["nextcloud"]
        lauf.beenden()
    if album["fotos"]:
        _ordner, erledigt, fehler, gestoppt, abbruch = _tags_schreiben_gesperrt(
            [(f, (schluessel,), (album["schluessel"],), 1) for f in album["fotos"]], sicherung_ordner, stand["ordner"],
            lauf.kopf["vorgang"], melden, stopp, lauf=lauf)
        erg.update(fotos=len(erledigt), fehler=sorted(fehler.items()), rest=len(album["fotos"]) - len(erledigt),
                   abbruch=str(abbruch) if abbruch else "gestoppt" if gestoppt else "")
    else:
        lauf.beenden()
    return erg


def _leeren_lauf_weg(lauf):
    """Den eben angelegten Lauf wieder entfernen, solange er noch keine Fotos hat - es wurde ja nichts geändert"""
    if lauf.angelegt and not lauf.anzahl:
        for n in ("lauf.json", "lauf.json.tmp"):
            si._weg(os.path.join(lauf.ordner, n))
        try:
            os.rmdir(lauf.ordner)
        except OSError:
            pass
        lauf.angelegt = False


def _konto(wolke):
    """Erkennt dieselbe Nextcloud wieder, ohne Adresse und Benutzer in die Sicherung zu schreiben"""
    return hashlib.sha256(wolke.konto().encode("utf-8")).hexdigest()[:16]


def umbenannte_alben(laeufe):
    """[(jetziger Name, früherer Name)] der Alben, die das Zurücknehmen dieser Läufe in Nextcloud zurückbenennt"""
    w = [x["kopf"].get("nextcloud") for x in laeufe]
    return [(str(n["neu"]), str(n["alt"])) for n in w if isinstance(n, dict) and n.get("neu") and n.get("alt")]


def zuruecknehmen(basis, kennungen, zugang, melden=lambda text, i=0, n=0: None, bericht=None, stopp=lambda: False):
    """Läufe zurücknehmen: Fotos, Ordner-Angaben und den Albumnamen in Nextcloud. Ist die richtige Nextcloud nicht erreichbar,
    wird gar nichts geändert. stopp gilt nur, solange auf Fotiqueta gewartet wird (Gestoppt = nichts geändert). -> (Läufe, {Fotos}, [(Foto, Grund)], [Hinweise]). bericht (dict) bekommt fürs Abschlussfenster
    „alben“ [(jetziger Name, alter Name)] - in Nextcloud zurückbenannt - und „angaben“ (Zahl der Dateien)."""
    hinweise, wolke = [], None
    bericht = {} if bericht is None else bericht
    bericht.update(alben=[], angaben=0)
    laeufe = [x for x in si.laeufe(basis) if x["id"] in kennungen]
    if umbenannte_alben(laeufe):
        if not zugang:
            raise at.TagFehler(T("zurueck", "pw_fehlt"))
        melden(T("melden", "anmeldung"))
        wolke = verbinden(*zugang)[0]
        if any(x["kopf"]["nextcloud"].get("konto") != _konto(wolke) for x in laeufe if umbenannte_alben([x])):
            raise at.TagFehler(T("zurueck", "andere"))

    def danach(kopf):
        a = kopf.get("angaben")
        if isinstance(a, dict):                      # sind hier schon zurückgesetzt (si.zuruecknehmen)
            bericht["angaben"] += sum(isinstance(p, str) and os.path.isfile(si.lang_pfad(p)) for p in a.get("dateien", []))
        for neu, alt in umbenannte_alben([{"kopf": kopf}]):
            try:
                namen = _geduldig(wolke.alben, lambda: False)
                if neu not in namen:                 # inzwischen gelöscht oder anders umbenannt: so lassen
                    hinweise.append(T("zurueck", "weg", name=neu))
                elif _klein(alt) in (_klein(n) for n in namen if n != neu):
                    hinweise.append(T("zurueck", "wieder_da", alt=alt, neu=neu))
                else:
                    _in_nextcloud_umbenennen(wolke, {"name": neu, "gesamt": 0}, alt, melden)
                    bericht["alben"].append((neu, alt))
            except db.DienstFehler as e:
                return T("zurueck", "nicht_zurueck", name=neu, fehler=e)
        return ""
    with _sperre(melden, stopp):
        return (*si.mehrere_zuruecknehmen(basis, kennungen, melden, danach), hinweise)


def _in_nextcloud_umbenennen(wolke, album, name, melden):
    """-> True, wenn es das Album dort gibt und es jetzt so heißt"""
    if album["gesamt"] is None:
        return False
    melden(T("melden", "umbenennen"))
    namen = wolke.alben()
    if album["name"] not in namen:
        raise nc.NcFehler(T("nc", "weg"))
    if _klein(name) in (_klein(n) for n in namen if n != album["name"]):
        raise nc.NcFehler(T("nc", "schon_da"))
    abgebrochen = None
    try:
        wolke.album_umbenennen(album["name"], name)
    except db.DienstFehler as e:
        if e.status not in NOCHMAL:
            raise
        abgebrochen = e                              # vielleicht ging nur die Antwort verloren: nachsehen
    try:
        namen = _geduldig(wolke.alben, lambda: False)
    except db.DienstFehler:
        if abgebrochen:
            raise
        return True                                  # umbenannt ist es, nur das Nachsehen ging nicht: Ein Fehler nähme jetzt
    if name not in namen or album["name"] in namen:  # die Ordner-Angaben zurück, der Lauf wäre weg (Prüfung 31.12.2026)
        raise abgebrochen or nc.NcFehler(T("nc", "nicht_umbenannt"))
    return True


def umbenannt(stand, album, name, schluessel):
    """Kopie des Stands mit dem neuen Namen, damit die Liste ohne neues Einlesen stimmt"""
    alben = [dict(a, name=name, schluessel=schluessel) if a["schluessel"] == album["schluessel"] else a for a in stand["alben"]]
    dort = {name if n == album["name"] else n: z for n, z in stand["nur_dort"].items()}
    return dict(stand, alben=alben, nur_dort=dort)


def bericht(stand, meldung, hoechstens=20):
    """Zum Weitergeben: ohne Server, Benutzer und Passwort."""
    z = ["Fotiqueta Albums", f"Python {sys.version.split()[0]}"]
    if stand:
        z += ["Richtung: Nextcloud -> Fotos"] if stand.get("zurueck") else []
        z += [f"Nextcloud-Version: {stand['version']}", f"Ordner: {os.path.basename(stand['ordner'])}",
              f"Fotos: {tausend(stand['fotos'])}, mit Album-Tag: {tausend(stand['mit'])}, ohne Album-Tag: {tausend(stand['ohne'])}, nur online: "
              f"{tausend(len(stand['online']))}, nicht lesbar: {tausend(len(stand['unlesbar']))}"]
        for a in stand["alben"]:
            z.append(f"- {a['name']} | am PC {tausend(len(a['fotos']))} | schon drin {tausend(a['da'])} | neu {tausend(len(a['neu']))}"
                     f" | nicht gefunden {tausend(len(a['fehlt']))} | eben dazu {tausend(a['dazu'])} | Fehler {tausend(len(a['fehler']))}"
                     f" | in Nextcloud gesamt {tausend(a['gesamt'])}" + (" | Name nicht eindeutig" if a["unklar"] else ""))
        liste = auffaellig(stand)
        z += [f"  {os.path.basename(f)}: {grund}" for f, _a, grund in liste[:hoechstens]]
        if len(liste) > hoechstens:
            z.append(f"  … und {tausend(len(liste) - hoechstens)} weitere")
    return "\n".join(z + ["Meldung: " + meldung])


def summen(stand):
    """Zahlen über alle Alben. Es gilt immer: gesamt = da + neu + aus. Ein Foto in zwei Alben zählt zweimal."""
    a = stand["alben"]
    da, neu = sum(x["da"] for x in a), sum(len(x["neu"]) for x in a)
    aus = sum(len(x["fehlt"]) for x in a)
    return {"gesamt": da + neu + aus, "da": da, "neu": neu, "aus": aus}


def auffaellig(stand):
    """Alle Fotos, die nicht übertragen werden (konnten): [(Foto, Album, Grund)]"""
    erg = [(f, a["name"], g) for a in stand["alben"] for f, g in a["fehlt"] + a["fehler"]]
    erg += [(f, "", T("grund", "online_ungelesen")) for f in stand["online"]]
    return erg + [(f, "", T("grund", "nicht_lesbar")) for f in stand["unlesbar"]]
