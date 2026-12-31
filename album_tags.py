"""Nextcloud-Alben: Album-Tags aus den Fotos lesen (mit ExifTool) und nach Alben ordnen. Nur lesen, keine Oberfläche.

Format wie Fotiqueta: TagsList „Album/Venezuela/Venezuela 2019“, HierarchicalSubject mit „|“. Zweig „Album“ oder „Álbum“."""
import collections
import json
import os
import subprocess
import sys
import tempfile
import time
import unicodedata

import sprache

T = sprache.bereich("technik")
ENDUNGEN = (".jpg", ".jpeg", ".png", ".heic", ".heif", ".webp", ".tif", ".tiff")
# Videos werden in allen Diensten ignoriert (Nutzer 19.12.2026): nicht gezählt, nicht gemeldet, nicht gesucht
VIDEO = (".mp4", ".mov", ".m4v", ".3gp", ".3g2", ".avi", ".mkv", ".webm", ".mpg", ".mpeg", ".mts", ".m2ts", ".wmv",
         ".flv", ".vob")


def ist_video(name):
    return name.lower().endswith(VIDEO)
ZWEIGE = ("album", "álbum")
MAX_EBENEN = 3
FELDER = (("TagsList", "/"), ("HierarchicalSubject", "|"), ("LastKeywordXMP", "/"), ("CatalogSets", "|"))
PAKET = 200
NUR_ONLINE = 0x1000 | 0x40000 | 0x400000              # Windows: Datei liegt nicht am PC, Öffnen lädt sie herunter
EXIFTOOL = None                                       # Befehl als Liste; None = suchen (exiftool_finden)


class TagFehler(Exception):
    """Meldung für den Nutzer."""


class Gestoppt(Exception):
    """Der Nutzer hat „Stoppen“ gedrückt."""


def exiftool_finden():
    """Voller Pfad von ExifTool oder None: eigener Ordner, PATH (nur volle Pfade), dann der Ordner von Fotiqueta."""
    # in der EXE liegt __file__ in einem Entpackordner, ExifTool aber neben der EXE
    hier = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))
    name = "exiftool.exe" if os.name == "nt" else "exiftool"
    ordner = [os.path.join(hier, "exiftool"), hier]
    ordner += [o.strip().strip('"') for o in os.environ.get("PATH", "").split(os.pathsep)]
    ordner += [os.path.join(os.path.expanduser("~"), "Desktop", "Fotiqueta", *u) for u in (("dist", "exiftool"), ("exiftool",), ())]
    for o in ordner:
        p = os.path.join(o, name)
        if os.path.isabs(o) and os.path.isfile(p):
            return p
    return None


def version():
    """Versionsnummer von ExifTool oder None, wenn es fehlt oder nicht startet."""
    try:
        aus, _ = _exiftool(["-ver"], lambda: False, 30)
        return aus.strip() if aus.strip()[:1].isdigit() else None
    except TagFehler:
        return None


def kein_fotoordner(name):
    """Papierkorb, Systemordner und versteckte Ordner - dieselbe Regel wie in Fotiqueta (ft_gesichter.bilder_unter). Ist der
    Bilderordner ein ganzes Laufwerk oder eine digiKam-Sammlung, lägen sonst gelöschte Fotos („$RECYCLE.BIN“, „.dtrash“)
    mit im Plan (Code-Prüfung 30.12.2026)."""
    return name.lower().startswith((".", "$recycle", "system volume information"))


def fotos_suchen(ordner, stopp=lambda: False):
    """-> (Fotos am PC, Fotos „nur online“). Verknüpfte Ordner werden nicht verfolgt, nichts wird geöffnet."""
    da, online = [], []

    def fehler(e):
        if e.filename and os.path.normcase(e.filename) == os.path.normcase(lang):
            raise TagFehler(T("exiftool", "ordner"))
    import sicherung                                 # erst hier: lange Pfade (über 260 Zeichen) auch unter Windows finden
    lang = sicherung.lang_pfad(ordner)
    for wurzel, unter, dateien in os.walk(lang, onerror=fehler):
        echt = wurzel                                # mit der langen Schreibweise von Windows
        wurzel = ordner if wurzel == lang else os.path.join(ordner, wurzel[len(lang):].lstrip("\\/"))
        if stopp():
            raise Gestoppt
        unter[:] = sorted((u for u in unter if not kein_fotoordner(u)), key=str.lower)
        for n in sorted(dateien, key=str.lower):
            p = os.path.join(wurzel, n)
            klein = n.lower()
            if klein.endswith(".nextcloud") and klein[:-10].endswith(ENDUNGEN):      # Platzhalter des Clients
                online.append(p)
            elif klein.endswith(ENDUNGEN):
                try:
                    merkmale = getattr(os.stat(os.path.join(echt, n)), "st_file_attributes", 0)
                except OSError:
                    merkmale = 0
                (online if merkmale & NUR_ONLINE else da).append(p)
    return da, online


def _beenden(proc):
    """exiftool.exe startet unter Windows ein eigenes perl.exe - beide beenden."""
    if os.name == "nt":
        try:
            subprocess.run([os.path.join(os.environ.get("SystemRoot") or r"C:\Windows", "System32", "taskkill.exe"), "/F", "/T",
                            "/PID", str(proc.pid)], capture_output=True, stdin=subprocess.DEVNULL, timeout=30,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except (OSError, subprocess.SubprocessError):
            pass
    try:
        proc.kill()
        proc.communicate(timeout=30)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        pass


def _exiftool(args, stopp, zeitlimit=None):
    befehl = EXIFTOOL or [exiftool_finden()]
    if not befehl[0]:
        raise TagFehler(T("exiftool", "fehlt"))
    fd, argdatei = tempfile.mkstemp(suffix=".args")
    proc = None
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write("\n".join(args))
        try:
            proc = subprocess.Popen([*befehl, "-charset", "utf8", "-charset", "filename=utf8", "-@", argdatei],
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL,
                                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except OSError as e:
            raise TagFehler(T("exiftool", "start", art=type(e).__name__)) from None
        ende = time.monotonic() + zeitlimit if zeitlimit else None
        while True:
            try:
                aus, fehler = proc.communicate(timeout=0.3)
                return aus.decode("utf-8", "replace"), fehler.decode("utf-8", "replace")
            except subprocess.TimeoutExpired:
                if stopp():
                    raise Gestoppt from None
                if ende and time.monotonic() > ende:
                    raise TagFehler(T("exiftool", "zeit")) from None
    finally:
        if proc is not None and proc.poll() is None:
            _beenden(proc)
        try:
            os.remove(argdatei)
        except OSError:
            pass


def alben_von(meta):
    """Album-Schlüssel eines Fotos („Venezuela/Venezuela 2019“), ohne Doppelte."""
    erg, gesehen = [], set()
    for feld, trenner in FELDER:
        werte = meta.get(feld)
        for w in werte if isinstance(werte, list) else [werte] if werte not in (None, "") else []:
            teile = [" ".join(unicodedata.normalize("NFC", t).split()) for t in str(w).split(trenner)]
            if 2 <= len(teile) <= 1 + MAX_EBENEN and all(teile) and teile[0].lower() in ZWEIGE:
                k = "/".join(t.replace("/", "-").replace("\\", "-") for t in teile[1:])
                if k.lower() not in gesehen:
                    gesehen.add(k.lower())
                    erg.append(k)
    return erg


def _lesbar(foto):
    import sicherung
    try:
        with open(sicherung.lang_pfad(foto), "rb"):
            return True
    except OSError:
        return False


def alben_lesen(fotos, melden=lambda i, n: None, stopp=lambda: False):
    """-> ({Foto: [Album-Schlüssel]} für alle lesbaren Fotos, [nicht lesbare Fotos])"""
    erg, unlesbar, fertig = {}, [], 0
    jpg = [f for f in fotos if f.lower().endswith((".jpg", ".jpeg"))]
    rest = [f for f in fotos if not f.lower().endswith((".jpg", ".jpeg"))]
    for liste, schnell in ((jpg, ["-fast"]), (rest, [])):
        for i in range(0, len(liste), PAKET):
            if stopp():
                raise Gestoppt
            paket = liste[i:i + PAKET]
            aus, fehler = _exiftool(["-j", *schnell, "-XMP:TagsList", "-XMP-lr:HierarchicalSubject",
                                     "-XMP-microsoft:LastKeywordXMP", "-XMP-mediapro:CatalogSets", "-MIMEType", *paket], stopp)
            try:
                daten = json.loads(aus, parse_float=str, parse_int=str) if aus.strip() else []    # „24.10“ bleibt Text
            except ValueError:
                raise TagFehler(T("exiftool", "unvollstaendig")) from None
            # Gar keine Antwort: Entweder arbeitet ExifTool nicht, oder die Fotos dieses Pakets sind alle gerade gesperrt. Dann
            # sind nur sie nicht lesbar - vorher brach der ganze Plan ab (Prüfung 31.12.2026)
            if not daten and len(paket) > 1 and (not os.path.isdir(os.path.dirname(paket[0])) or any(map(_lesbar, paket))):
                raise TagFehler(T("exiftool", "lesen", zeile=(fehler.strip().splitlines() or [T("exiftool", "keine_ausgabe")])[0][:200]))
            je_pfad = {os.path.normcase(os.path.normpath(d.get("SourceFile", ""))): d for d in daten}
            for f in paket:
                d = je_pfad.get(os.path.normcase(os.path.normpath(f)))
                if d is None or not str(d.get("MIMEType", "")).startswith("image/"):
                    unlesbar.append(f)
                else:
                    erg[f] = alben_von(d)
            fertig += len(paket)
            melden(fertig, len(fotos))
    return erg, unlesbar


def nach_alben(je_foto):
    """-> [{schluessel, name, lang, fotos}] nach Name sortiert. Der Albumname ist die letzte Ebene; gibt es sie unter
    verschiedenen Oberalben, der ganze Weg („Karin - Urlaub“), dann ist lang=True. Schreibweise: die häufigste."""
    gruppen = {}
    for foto, schluessel in je_foto.items():
        for k in schluessel:
            g = gruppen.setdefault(k.lower(), {"fotos": [], "schreib": collections.Counter()})
            g["fotos"].append(foto)
            g["schreib"][k] += 1
    alben = [{"schluessel": g["schreib"].most_common(1)[0][0], "fotos": g["fotos"]} for g in gruppen.values()]
    letzte = collections.Counter(a["schluessel"].split("/")[-1].lower() for a in alben)
    for a in alben:
        ebenen = a["schluessel"].split("/")
        a["lang"] = letzte[ebenen[-1].lower()] > 1
        a["name"] = " - ".join(ebenen) if a["lang"] else ebenen[-1]
    # auch der lange Name kann zufällig wie ein anderes Album heißen („A/B“ und „A - B“) - dann nicht vermischen
    namen = collections.Counter(a["name"].lower() for a in alben)
    for a in alben:
        a["unklar"] = namen[a["name"].lower()] > 1 or a["name"] in (".", "..")
    return sorted(alben, key=lambda a: a["name"].lower())


def dauer(sekunden):
    m = int(sekunden // 60)
    return sprache.text("allgemein", "dauer", "kurz") if m < 1 else sprache.text("allgemein", "dauer", "min", m=str(m)) if m < 60 else \
        sprache.text("allgemein", "dauer", "h", h=str(m // 60), m=str(m % 60))


class Uhr:
    """Schätzt die Restzeit aus dem bisherigen Tempo."""

    def __init__(self, schon=0):
        self.start, self.schon = time.monotonic(), schon

    def rest(self, i, n):
        vorbei, getan = time.monotonic() - self.start, i - self.schon
        return dauer(vorbei / getan * (n - i)) if getan > 0 and vorbei > 3 else "…"
