"""Übergabe zwischen Fotiqueta und Fotiqueta Albums - nur lokal, nur ein Bilderordner.

Gleiche Datei in beiden Programmen (wie verknuepfung.py / ft_verknuepfung.py). Nur Python-Standardbibliothek.

GRENZE (Nutzer 19.12.2026): Nur Fotiqueta Albums spricht mit Diensten (Nextcloud, Google, …). Fotiqueta erhält nie
Zugangsdaten - keine Server-Adresse, keinen Benutzer, kein Passwort, keinen Export-Pfad, keinen Verbindungsnamen. Eine
Übergabe trägt deshalb NUR diese Felder (FELDER); jedes andere Feld wird beim Senden und beim Empfangen abgelehnt.

Ablauf: Der Absender legt die Übergabe in den Einstellungsordner des Empfängers (%APPDATA%\\<Ordner>\\uebergabe.json,
nur für das eigene Windows-Konto) und startet den Empfänger mit denselben Angaben (--ordner, --ziel, --album). War der
Empfänger zu, nimmt er die Angaben beim Start. War er offen, holt der zweite Start nur dessen Fenster nach vorn - das
offene Programm findet die Datei (abholen). Kein Netzwerk, kein Port.

Schreibsperre: Beide Programme schreiben Tags in dieselben Fotos. Wer schreibt, hält die Windows-Sperre SPERRE (benanntes
Mutex, nur auf diesem PC) - so schreiben nie beide zugleich."""
import json
import os
import subprocess
import time

VERSION = 1
FELDER = ("version", "von", "ordner", "ziel", "album", "zeit")       # sonst nichts - siehe GRENZE oben
PROGRAMME = {                                        # Einstellungsordner, Verknüpfung, erlaubte Ziele
    "fotiqueta": {"ordner": "Fotiqueta", "lnk": "Fotiqueta.lnk", "ziele": ("editor",)},
    "albums": {"ordner": "Nextcloud-Alben", "lnk": "Fotiqueta Albums.lnk", "ziele": ("hin", "zurueck", "google")},
}
DATEI = "uebergabe.json"
GUELTIG = 600                                        # Sekunden: ältere Übergaben gelten nicht mehr
ALBUM_HOECHSTENS = 200
SPERRE = "Local\\Fotiqueta-Tags-schreiben"


class UebergabeFehler(ValueError):
    """Übergabe unvollständig, zu alt oder mit Feldern, die nicht erlaubt sind."""


def _basis():
    return os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".config")


def eingang(programm):
    """Pfad der Übergabedatei im Einstellungsordner des Programms"""
    return os.path.join(_basis(), PROGRAMME[programm]["ordner"], DATEI)


def pruefen(daten, an, jetzt=None):
    """Übergabe prüfen -> bereinigte Übergabe. UebergabeFehler bei allem, was nicht genau passt."""
    if not isinstance(daten, dict):
        raise UebergabeFehler("keine Übergabe")
    fremd = sorted(set(daten) - set(FELDER))
    if fremd:
        raise UebergabeFehler(f"nicht erlaubte Felder: {', '.join(map(str, fremd))}")
    if daten.get("version") != VERSION:
        raise UebergabeFehler("unbekannte Version")
    if an not in PROGRAMME or daten.get("von") not in PROGRAMME or daten.get("von") == an:
        raise UebergabeFehler("falscher Absender")
    ordner = daten.get("ordner")
    if not isinstance(ordner, str) or not ordner.strip() or "\0" in ordner or not os.path.isabs(ordner):
        raise UebergabeFehler("kein Ordner")
    ordner = os.path.normpath(ordner)
    if not os.path.isdir(ordner):
        raise UebergabeFehler(f"Ordner fehlt: {ordner}")
    ziel = daten.get("ziel")
    if ziel is not None and ziel not in PROGRAMME[an]["ziele"]:
        raise UebergabeFehler(f"unbekanntes Ziel: {ziel}")
    album = daten.get("album")
    if album is not None and (not isinstance(album, str) or not album.strip() or len(album) > ALBUM_HOECHSTENS
                              or any(ord(z) < 32 for z in album)):
        raise UebergabeFehler("ungültiger Albumname")
    zeit = daten.get("zeit")
    jetzt = time.time() if jetzt is None else jetzt
    if not isinstance(zeit, (int, float)) or not jetzt - GUELTIG <= zeit <= jetzt + 60:
        raise UebergabeFehler("zu alt")
    erg = {"version": VERSION, "von": daten["von"], "ordner": ordner, "zeit": zeit}
    if ziel is not None:
        erg["ziel"] = ziel
    if album is not None:
        erg["album"] = album.strip()
    return erg


def bauen(von, an, ordner, ziel=None, album=None):
    """Neue Übergabe, schon geprüft"""
    daten = {"version": VERSION, "von": von, "ordner": os.path.abspath(ordner), "zeit": time.time()}
    if ziel is not None:
        daten["ziel"] = ziel
    if album is not None:
        daten["album"] = album
    return pruefen(daten, an)


def ablegen(daten, an):
    """Übergabe in den Eingang des Empfängers legen (ersetzt eine ältere)"""
    daten = pruefen(daten, an)
    ziel = eingang(an)
    os.makedirs(os.path.dirname(ziel), exist_ok=True)
    tmp = ziel + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(daten, f, ensure_ascii=False)
    os.replace(tmp, ziel)
    return ziel


def abholen(programm, jetzt=None):
    """Übergabe aus dem eigenen Eingang holen und löschen. -> Übergabe, oder None (keine, kaputt oder zu alt)"""
    p = eingang(programm)
    try:
        with open(p, encoding="utf-8") as f:
            roh = f.read()
    except OSError:
        return None
    try:
        os.remove(p)
    except OSError:
        pass
    try:
        return pruefen(json.loads(roh), programm, jetzt)
    except (ValueError, UebergabeFehler):
        return None


def argumente(argv, programm, von):
    """--ordner <Pfad> [--ziel <Ziel>] [--album <Name>] aus der Befehlszeile -> geprüfte Übergabe, oder None.
    von = Absender (das jeweils andere Programm)"""
    werte, i = {}, 0
    while i < len(argv):
        schl = {"--ordner": "ordner", "--ziel": "ziel", "--album": "album"}.get(argv[i])
        if schl is None or i + 1 >= len(argv):
            return None
        werte[schl] = argv[i + 1]
        i += 2
    if "ordner" not in werte:
        return None
    try:
        return pruefen({"version": VERSION, "von": von, "zeit": time.time(), **werte}, programm)
    except UebergabeFehler:
        return None


def als_argumente(daten):
    """Übergabe -> Befehlszeile für den Start des Empfängers"""
    aus = ["--ordner", daten["ordner"]]
    for schl in ("ziel", "album"):
        if daten.get(schl):
            aus += [f"--{schl}", daten[schl]]
    return aus


def programm_finden(an, verknuepfung):
    """Pfad zur EXE des Empfängers über seine Verknüpfung (Startmenü, sonst Desktop). verknuepfung = das Modul mit
    ordner(name) und ziel_von(lnk). -> Pfad oder None"""
    for ort in ("Startmenü", "Desktop"):
        try:
            o = verknuepfung.ordner(ort)
            ziel = verknuepfung.ziel_von(os.path.join(o, PROGRAMME[an]["lnk"])) if o else None
        except (OSError, AttributeError):
            ziel = None
        if ziel and os.path.isfile(ziel):
            return ziel
    return None


def senden(von, an, ordner, ziel=None, album=None, exe=None, starten=None):
    """Übergabe ablegen und den Empfänger starten (oder sein offenes Fenster nach vorn holen lassen).
    exe = Pfad des Empfängers (programm_finden). -> True, wenn gestartet; UebergabeFehler / OSError sonst"""
    daten = bauen(von, an, ordner, ziel, album)
    if not exe:
        raise OSError("Programm nicht gefunden")
    ablegen(daten, an)
    (starten or _starten)([exe, *als_argumente(daten)])
    return True


def _starten(befehl):
    art = 0x00000008 | 0x00000200 if os.name == "nt" else 0     # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
    subprocess.Popen(befehl, close_fds=True, creationflags=art, cwd=os.path.dirname(befehl[0]) or None)


class Schreibsperre:
    """Gemeinsame Sperre beim Schreiben von Tags (benanntes Mutex). Außerhalb von Windows ohne Wirkung.

        with Schreibsperre(warten=lambda: melden("wartet auf Fotiqueta"), stopp=stopp):
            ...schreiben...

    warten() wird einmal gerufen, wenn das andere Programm gerade schreibt; stopp() bricht das Warten ab (Gestoppt-Fehler
    des Aufrufers: abbruch)."""

    def __init__(self, warten=lambda: None, stopp=lambda: False, abbruch=RuntimeError, name=SPERRE):
        self.warten, self.stopp, self.abbruch, self.name, self.griff = warten, stopp, abbruch, name, None

    def __enter__(self):
        if os.name != "nt":
            return self
        import ctypes
        k = ctypes.windll.kernel32
        k.CreateMutexW.restype = ctypes.c_void_p
        self.griff = k.CreateMutexW(None, False, self.name)
        if not self.griff:
            return self                               # ohne Sperre weiter wie bisher (lieber schreiben als hängen)
        gemeldet = False
        while True:
            erg = k.WaitForSingleObject(ctypes.c_void_p(self.griff), 500)
            if erg in (0, 0x80):                     # WAIT_OBJECT_0, WAIT_ABANDONED (anderes Programm abgestürzt)
                return self
            if erg != 0x102:                         # kein WAIT_TIMEOUT, also ein Fehler von Windows: Er käme sofort wieder
                k.CloseHandle(ctypes.c_void_p(self.griff))
                self.griff = None
                return self                           # ohne Sperre weiter, wie bei CreateMutexW
            if not gemeldet:
                self.warten()
                gemeldet = True
            if self.stopp():
                k.CloseHandle(ctypes.c_void_p(self.griff))
                self.griff = None
                raise self.abbruch()

    def __exit__(self, *_):
        if self.griff:
            import ctypes
            k = ctypes.windll.kernel32
            k.ReleaseMutex(ctypes.c_void_p(self.griff))
            k.CloseHandle(ctypes.c_void_p(self.griff))
            self.griff = None
        return False
