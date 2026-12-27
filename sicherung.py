"""Nextcloud-Alben: Fotos vor dem Schreiben sichern - übernommen von Fotiqueta (ft_sicherung.py, Stand 17.12.2026).

Gleiche Ablage und gleiches Format wie Fotiqueta, damit sich ein Lauf dort unter „Sicherungen“ zurücknehmen lässt:
  <Sicherung>\\Laeufe\\<JJJJ-MM-TT_hh-mm-ss>\\D\\Ordner\\foto.jpg    Stand VOR dem Schreiben
  <Sicherung>\\Laeufe\\<...>\\lauf.json / lauf.jsonl                Kopf / je Foto eine Zeile
Gelingt die Sicherung eines Fotos nicht, wird es nicht geschrieben."""
import ctypes
import errno
import json
import os
import re
import shutil
import time
from datetime import datetime

import merker
import sprache

T = sprache.bereich("sicherungen")
PLATZ_RESERVE = 2 * 1024 ** 3                        # so viel bleibt auf dem Laufwerk immer frei
ART = "Nextcloud-Alben"                              # Spalte „Art“ unter „Sicherungen“


class SicherungFehler(Exception):
    """Dieses Foto ließ sich nicht sichern."""


class PlatzFehlt(SicherungFehler):
    """Kein Platz mehr - der ganze Vorgang hört auf."""


def fotiqueta_ordner():
    """Sicherungsordner, der in Fotiqueta eingestellt ist (nur lesen: %APPDATA%\\Fotiqueta\\gui_einstellungen.json,
    „SICHERUNG_ORDNER“), sonst None"""
    basis = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".config")
    try:
        with open(os.path.join(basis, "Fotiqueta", "gui_einstellungen.json"), encoding="utf-8-sig") as f:
            wert = json.load(f).get("SICHERUNG_ORDNER")
    except (OSError, ValueError, AttributeError, RecursionError):
        return None
    if not isinstance(wert, str) or not wert.strip():
        return None
    return os.path.normpath(os.path.expandvars(os.path.expanduser(wert.strip())))


def ordner_finden(standard=False):
    """Der hier gewählte Ordner, sonst der von Fotiqueta (eingestellt oder üblich), sonst ein eigener. Beide Programme sollen
    denselben nehmen: Nur dann sehen sie die Läufe des anderen, und das Zurücknehmen überschreibt keine späteren Änderungen."""
    gewaehlt = merker.lesen().get("sicherungsordner")
    if not standard and isinstance(gewaehlt, str) and gewaehlt:
        return gewaehlt
    eingestellt = fotiqueta_ordner()
    if eingestellt:
        return eingestellt
    heim = os.path.expanduser("~")
    fotiqueta = os.path.join(heim, "Fotiqueta_Sicherung")
    return fotiqueta if os.path.isdir(fotiqueta) else os.path.join(heim, "Nextcloud-Alben_Sicherung")


def anderer_als_fotiqueta():
    """Ordner von Fotiqueta, wenn hier ein anderer gewählt ist (dann sieht keines die Läufe des anderen), sonst None"""
    f = fotiqueta_ordner() or os.path.join(os.path.expanduser("~"), "Fotiqueta_Sicherung")
    if not (fotiqueta_ordner() or os.path.isdir(f)):
        return None                                  # Fotiqueta ist hier nicht im Spiel
    return f if os.path.normcase(os.path.abspath(ordner_finden())) != os.path.normcase(os.path.abspath(f)) else None


def ueberschneidet(sicherung_ordner, bild_ordner):
    """Liegt der Sicherungsordner im Bilderordner, der Bilderordner im Sicherungsordner, oder sind beide derselbe? Dann
    gälten die Sicherungskopien selbst als Fotos: Der nächste Lauf schriebe Tags in die Kopien statt in die Fotos, und das
    Zurücknehmen stellte nicht mehr den Stand davor her (Durchsicht 23.12.2026). Fotiqueta bricht in diesem Fall ab
    (Fotiqueta_kern.liegt_in, „ueberschneidung“); hier ebenso."""
    if not sicherung_ordner or not bild_ordner:
        return False
    s = os.path.normcase(os.path.abspath(sicherung_ordner)).rstrip("\\/") + os.sep
    b = os.path.normcase(os.path.abspath(bild_ordner)).rstrip("\\/") + os.sep
    return s.startswith(b) or b.startswith(s)


def freier_platz(ordner):
    """Freie Bytes auf dem Laufwerk des Ordners (auch wenn es den Ordner noch nicht gibt), None = nicht feststellbar"""
    o = os.path.abspath(ordner)
    while not os.path.isdir(o) and os.path.dirname(o) != o:
        o = os.path.dirname(o)
    try:
        return shutil.disk_usage(o).free
    except OSError:
        return None


def groesse_text(n):
    for einheit in ("Bytes", "KB", "MB", "GB"):
        if n < 1024 or einheit == "GB":
            return sprache.text("allgemein", "groesse", einheit, zahl=sprache.zahl(int(n)) if einheit == "Bytes" else sprache.dezimal(n))
        n /= 1024


UNLESBAR = "gerade nicht lesbar"                     # Kennung in „spaeter“ (wird nie gespeichert)


def art_text(art):
    """Art eines Laufs zum Anzeigen: dieses Programm, „gerade nicht lesbar“ oder der Name des anderen Programms"""
    return T("art", "eigen") if art == ART else T("art", "unlesbar") if art == UNLESBAR else art


def platz_satz(fotos, ordner):
    """(reicht, Satz für die Rückfrage): wie viel die Sicherung dieser Fotos braucht und wie viel frei ist"""
    braucht, frei = 0, freier_platz(ordner)
    for f in fotos:
        try:
            braucht += os.path.getsize(lang_pfad(f))
        except OSError:
            pass
    if frei is None:
        return True, T("platz", "braucht", groesse=groesse_text(braucht))
    satz = T("platz", "braucht_frei", groesse=groesse_text(braucht), frei=groesse_text(frei))
    if frei - braucht < PLATZ_RESERVE:
        return False, satz + " " + T("platz", "reicht_nicht", reserve=groesse_text(PLATZ_RESERVE))
    return True, satz


def lang_pfad(pfad):
    """Windows: Schreibweise für Pfade über 260 Zeichen."""
    if os.name != "nt" or not pfad:
        return pfad
    p = os.path.abspath(pfad)
    if p.startswith("\\\\?\\"):
        return p
    return "\\\\?\\UNC\\" + p[2:] if p.startswith("\\\\") else "\\\\?\\" + p


def ziel(pfad, ordner, pm=os.path):
    """Platz der Sicherung aus dem vollen Pfad: D:\\Fotos\\a.jpg -> <ordner>\\D\\Fotos\\a.jpg"""
    ordner, voll = pm.abspath(ordner), pm.abspath(pfad)
    laufwerk, rest = pm.splitdrive(voll)
    teile = [t for t in re.split(r"[\\/:]+", laufwerk) if t]
    if laufwerk.startswith(("\\\\", "//")):
        teile = ["UNC"] + teile
    teile += [t for t in re.split(r"[\\/]+", rest) if t and t != ".."]
    z, norm = pm.join(ordner, *teile), pm.normcase
    if not teile or norm(z) == norm(voll) or not norm(z).startswith(norm(ordner).rstrip("\\/") + pm.sep):
        raise SicherungFehler(T("fehler", "kein_platz"))
    return z


def _weg(pfad):
    try:
        if os.path.exists(pfad):
            os.remove(pfad)
    except OSError:
        pass


def _ersetzen(tmp, z, versuche=6):
    for i in range(versuche):
        try:
            return os.replace(tmp, z)
        except PermissionError:                      # kurz gesperrt (Virenscanner, Abgleich)
            if i == versuche - 1:
                raise
            time.sleep(0.5 * (i + 1))


def _auf_platte(pfad, versuche=6):
    """Inhalt der Datei fest auf die Platte bringen, BEVOR sie an ihren Platz kommt. Sonst könnte nach einem Stromausfall
    der Name schon stimmen, der Inhalt aber fehlen (externe Prüfung 23.12.2026). OSError, wenn das Laufwerk es nicht kann.
    Kurz gesperrt (Virenscanner, Abgleich): mehrmals versuchen wie _ersetzen - sonst gälte das Foto gleich als nicht gesichert."""
    for i in range(versuche):
        try:
            with open(pfad, "r+b") as f:
                os.fsync(f.fileno())
            return
        except PermissionError:
            if i == versuche - 1:
                raise
            time.sleep(0.5 * (i + 1))


def _json_speichern(pfad, daten):
    """Erst vollständig daneben schreiben (bis auf die Platte), dann ersetzen"""
    with open(pfad + ".tmp", "w", encoding="utf-8") as f:
        json.dump(daten, f, ensure_ascii=False, indent=1)
        f.flush()
        os.fsync(f.fileno())
    _ersetzen(pfad + ".tmp", pfad)


def _kopiere_geprueft(quelle, tmp, versuche=3):
    """Größe und Datum müssen vor und nach dem Kopieren gleich sein, sonst noch einmal."""
    def stand(p):
        s = os.stat(p)
        return s.st_size, s.st_mtime_ns
    for i in range(versuche):
        vorher = stand(quelle)
        shutil.copy2(quelle, tmp)
        if vorher == stand(quelle):
            if os.path.getsize(tmp) != vorher[0]:
                raise OSError("Kopie unvollständig")
            return
        time.sleep(0.5 if i < versuche - 1 else 0)
    raise OSError("Foto änderte sich beim Sichern")


class Lauf:
    """Sicherung eines Schreib-Vorgangs. Der Ordner entsteht erst beim ersten Foto."""

    def __init__(self, basis, bild_ordner, version, vorgang="", zusatz=None):
        self.basis, self.anzahl, self.angelegt = os.path.abspath(basis), 0, False
        self._gesichert = set()                      # Fotos mit gültiger Sicherung in diesem Lauf (normierte Pfade)
        jetzt = datetime.now()
        kennung, n = jetzt.strftime("%Y-%m-%d_%H-%M-%S"), 1
        self._kennung, self._eigener_ordner = kennung, False
        self.ordner = os.path.join(self.basis, "Laeufe", kennung)
        while os.path.exists(self.ordner):
            n += 1
            self.ordner = os.path.join(self.basis, "Laeufe", f"{kennung}_{n}")
        self.kopf = {"id": os.path.basename(self.ordner), "start": jetzt.strftime("%Y-%m-%d %H:%M:%S"), "ende": None,
                     "bild_ordner": bild_ordner, "modell": ART, "art": ART, "version": version, "vorgang": vorgang, "zurueckgenommen": None}
        # was beim Umbenennen sonst noch geändert wurde: "angaben" {alt, neu, dateien}, "nextcloud" {alt, neu, konto}
        self.kopf.update(zusatz or {})

    def anlegen(self):
        """Lauf-Ordner mit Kopf anlegen (einmal). Nie einen vorhandenen Ordner mitbenutzen: Hat Fotiqueta in derselben Sekunde
        seinen Lauf angelegt, bekommt dieser hier „_2“, „_3“ … (wie Fotiqueta). OSError, wenn es nicht geht."""
        if self.angelegt:
            return
        n = 1
        while not self._eigener_ordner:              # schon angelegt, nur der Kopf scheiterte: denselben nehmen
            try:
                os.makedirs(self.ordner)
                self._eigener_ordner = True
            except FileExistsError:
                n += 1
                if n > 999:
                    raise
                self.ordner = os.path.join(self.basis, "Laeufe", f"{self._kennung}_{n}")
        self.kopf["id"] = os.path.basename(self.ordner)
        self._kopf_speichern()
        self.angelegt = True

    def _kopf_speichern(self):
        _json_speichern(os.path.join(self.ordner, "lauf.json"), self.kopf)

    def _zeile(self, daten):
        with open(os.path.join(self.ordner, "lauf.jsonl"), "a", encoding="utf-8") as f:
            f.write("\n" + json.dumps(daten, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())

    def sichern(self, foto):
        if _norm(foto) in self._gesichert:           # schon gesichert: Die erste Sicherung ist der Stand VOR dem Lauf -
            return                                   # ein zweites Sichern überschriebe sie mit dem geänderten Foto
        lp, frei = lang_pfad(foto), freier_platz(self.basis)
        try:
            if frei is not None and frei - os.path.getsize(lp) < PLATZ_RESERVE:
                raise PlatzFehlt(T("fehler", "zu_wenig"))
            self.anlegen()
            z = ziel(foto, self.ordner)
            lz = lang_pfad(z)
            os.makedirs(os.path.dirname(lz), exist_ok=True)
            tmp = lz + ".fotiqueta_tmp"
            try:
                _kopiere_geprueft(lp, tmp)
                os.chmod(tmp, 0o600)                 # Schreibschutz des Fotos nicht mitnehmen
                _auf_platte(tmp)                     # erst wenn die Kopie sicher liegt, darf das Foto geändert werden
                _ersetzen(tmp, lz)
            finally:
                _weg(tmp)
            # „ohne_protokoll“: Das KI-Protokoll von Fotiqueta wird hier nicht angefasst. Ohne diese Angabe nähme
            # Fotiqueta beim Zurücknehmen an, es sei eine alte Einmal-Sicherung, und löschte den Eintrag des Fotos.
            self._zeile({"original": os.path.abspath(foto), "sicherung": os.path.relpath(z, self.ordner), "protokoll": None,
                         "schluessel": None, "ki_vorher": None, "ohne_protokoll": True})
            self._gesichert.add(_norm(foto))
            self.anzahl += 1
        except OSError as e:
            if e.errno == errno.ENOSPC or getattr(e, "winerror", None) in (112, 39):
                raise PlatzFehlt(T("fehler", "zu_wenig")) from None
            raise SicherungFehler(T("fehler", "nicht_moeglich", art=type(e).__name__)) from None

    def verwerfen(self, foto):
        """Das Foto wurde doch nicht verändert - seine Sicherung wird nicht gebraucht.
        Erst der Vermerk, dann das Löschen (externe Prüfung 23.12.2026): Scheitert der Vermerk (Platte voll), bleibt die
        Sicherung vollständig und das Zurücknehmen stellt denselben Inhalt wieder her. Umgekehrt stünde das Foto im Lauf,
        seine Sicherung aber fehlte - der Lauf ließe sich nie ganz zurücknehmen. Nur einmal und nur für gesicherte Fotos."""
        if _norm(foto) not in self._gesichert:
            return
        try:
            self._zeile({"original": os.path.abspath(foto), "verworfen": True})
        except OSError:
            return
        self._gesichert.discard(_norm(foto))
        self.anzahl -= 1
        try:
            _weg(lang_pfad(ziel(foto, self.ordner)))
        except SicherungFehler:
            pass

    def beenden(self):
        if self.angelegt:
            self.kopf["ende"], self.kopf["anzahl"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S"), self.anzahl
            try:
                self._kopf_speichern()
            except OSError:
                pass                                 # die Sicherung selbst ist vollständig


# ---- Läufe ansehen und zurücknehmen (nach foto_backups.py von Fotiqueta) --------------------------------------------------
ENDUNGEN = (".jpg", ".jpeg", ".png", ".webp")


def _norm(pfad):
    return os.path.normcase(os.path.abspath(pfad))


def _eintrag_gueltig(d, lauf_ordner):
    """Nur Fotos, und nur Sicherungen, die genau an ihrem Platz IM Lauf-Ordner liegen. Der Sicherungsordner kann auf einem
    Netzlaufwerk liegen - sonst ließe sich mit einer fremden Zeile jede Datei überschreiben."""
    o, s = d.get("original"), d.get("sicherung")
    if not (isinstance(o, str) and isinstance(s, str) and "\0" not in o + s and os.path.isabs(o) and o.lower().endswith(ENDUNGEN)
            and ":" not in os.path.splitdrive(o)[1]):
        return False
    try:
        return _norm(ziel(o, lauf_ordner)) == _norm(os.path.join(lauf_ordner, s))
    except (SicherungFehler, ValueError):
        return False


def _text_lesen(pfad, **wie):
    """Inhalt; \"\" nur, wenn es die Datei nicht gibt. Kurz gesperrt (Virenscanner, Abgleich): mehrmals versuchen, dann OSError"""
    for versuch in range(4):
        try:
            with open(pfad, errors="replace", **wie) as f:
                return f.read()
        except FileNotFoundError:
            return ""
        except OSError:
            if versuch == 3:
                raise
            time.sleep(0.15)


def _lauf_lesen(ordner):
    """-> (Kopf, {normierter Pfad: Eintrag}). Ist eine Datei da, aber nicht lesbar, steht der Grund in Kopf["_unlesbar"]
    (wie in Fotiqueta) - sonst überschriebe ein leerer Kopf später alle Angaben."""
    kopf, fotos, unlesbar = {}, {}, None
    try:
        kopf = json.loads(_text_lesen(os.path.join(ordner, "lauf.json"), encoding="utf-8-sig") or "{}")
    except OSError as e:
        unlesbar = e
    except (ValueError, RecursionError):
        pass
    kopf = kopf if isinstance(kopf, dict) else {}
    try:
        zeilen = _text_lesen(os.path.join(ordner, "lauf.jsonl"), encoding="utf-8").split("\n")
    except OSError as e:
        zeilen, unlesbar = [], e
    for zeile in zeilen:
        try:
            d = json.loads(zeile) if zeile.strip() else None
        except (ValueError, RecursionError):
            continue                                 # abgebrochene letzte Zeile
        if not isinstance(d, dict) or not isinstance(d.get("original"), str):
            continue
        if d.get("verworfen"):
            fotos.pop(os.path.normcase(d["original"]), None)
        elif _eintrag_gueltig(d, ordner):
            fotos[os.path.normcase(d["original"])] = d
    if unlesbar:
        kopf["_unlesbar"] = type(unlesbar).__name__
    return kopf, fotos


def laeufe(basis):
    """Läufe DIESES Programms, neuester zuerst: [{id, ordner, bild_ordner, fotos, groesse, zurueckgenommen, spaeter, vorgang}].
    „spaeter“ = {Kennung: Art} neuerer Läufe (auch von Fotiqueta), die dieselben Fotos geändert haben und zuerst
    zurückgenommen werden müssen."""
    ordner = os.path.join(basis, "Laeufe")
    try:
        namen = sorted(n for n in os.listdir(ordner) if os.path.isdir(os.path.join(ordner, n)))
    except OSError:
        return []
    alle = [(n, *_lauf_lesen(os.path.join(ordner, n))) for n in namen]
    erg = []
    for nr, (n, kopf, fotos) in enumerate(alle):
        # Ein Umbenennen ohne Fotos (nur Nextcloud und Ordner-Angaben) zählt auch - es lässt sich ebenso zurücknehmen.
        # Fotiqueta zeigt solche Läufe nicht an (lauf.jsonl fehlt), das stört dort nicht.
        if kopf.get("art") != ART or kopf.get("_unlesbar") or not (fotos or kopf.get("angaben") or kopf.get("nextcloud")):
            continue
        groesse = 0
        for d in fotos.values():
            try:
                groesse += os.path.getsize(lang_pfad(os.path.join(ordner, n, d["sicherung"])))
            except OSError:
                pass
        spaeter = {m: str(k.get("art") or "Fotiqueta") for m, k, f in alle[nr + 1:] if not k.get("zurueckgenommen") and fotos.keys() & f.keys()}
        spaeter |= {m: UNLESBAR for m, k, _f in alle[nr + 1:] if k.get("_unlesbar")}      # könnte dieselben Fotos haben
        erg.append({"id": n, "ordner": os.path.join(ordner, n), "fotos": list(fotos.values()), "groesse": groesse,
                    "bild_ordner": str(kopf.get("bild_ordner") or ""), "zurueckgenommen": str(kopf.get("zurueckgenommen") or ""), "spaeter": spaeter, "kopf": kopf,
                    "vorgang": str(kopf.get("vorgang") or "Nextcloud → Fotos")})
    return erg[::-1]


def zuruecknehmen(basis, kennung, melden=lambda text, i=0, n=0: None, danach=lambda kopf: ""):
    """Alle Fotos eines Laufs auf den Stand davor bringen. -> (Anzahl, [(Foto, Grund)]). Nur wenn alles geklappt hat, gilt
    der Lauf als zurückgenommen; sonst lässt sich der Vorgang gefahrlos wiederholen.
    danach(Kopf) -> Fehlertext oder \"\": weitere Schritte, bevor der Lauf als zurückgenommen gilt (Album in Nextcloud)"""
    lauf = next((x for x in laeufe(basis) if x["id"] == kennung), None)
    if lauf is None:
        if os.path.isdir(os.path.join(basis, "Laeufe", os.path.basename(kennung))):
            raise SicherungFehler(T("fehler", "unlesbar"))
        raise SicherungFehler(T("fehler", "weg"))
    if lauf["zurueckgenommen"]:
        raise SicherungFehler(T("fehler", "schon"))
    if lauf["spaeter"]:
        raise SicherungFehler(T("fehler", "spaeter", arten=", ".join(sorted({art_text(a) for a in lauf["spaeter"].values()}))))
    fertig, fehler = 0, []
    for i, d in enumerate(lauf["fotos"], 1):
        foto, quelle = d["original"], lang_pfad(os.path.join(lauf["ordner"], d["sicherung"]))
        tmp = lang_pfad(foto) + ".fotiqueta_tmp"
        try:
            if not os.path.isfile(lang_pfad(foto)):
                raise SicherungFehler(T("fehler", "nicht_am_platz"))
            shutil.copy2(quelle, tmp)
            if os.path.getsize(tmp) != os.path.getsize(quelle):
                raise OSError("Kopie unvollständig")
            try:
                _auf_platte(tmp, versuche=2)         # wie beim Sichern: erst fest auf der Platte, dann an den Platz
            except OSError:
                pass                                 # manche Netzlaufwerke können das nicht - das Zurücknehmen geht vor
            _ersetzen(tmp, lang_pfad(foto))
            fertig += 1
        except SicherungFehler as e:
            fehler.append((foto, str(e)))
        except OSError as e:
            fehler.append((foto, T("fehler", "gesperrt", art=type(e).__name__)))
        finally:
            _weg(tmp)
        melden(T("melden_zuruecksetzen"), i, len(lauf["fotos"]))
    kopf = dict(lauf["kopf"])                        # nicht noch einmal lesen: Die Datei könnte gerade gesperrt sein
    a = kopf.get("angaben")
    if not fehler and isinstance(a, dict):
        import ordner_angaben as oa                  # erst hier: ordner_angaben braucht dieses Modul
        dateien = [p for p in a.get("dateien", []) if isinstance(p, str) and os.path.basename(p) == oa.DATEI and os.path.isfile(p)]
        try:
            oa.umbenennen(dateien, str(a.get("neu")), str(a.get("alt")))
        except oa.AngabenFehler as e:
            fehler.append(("Ordner-Angaben", str(e).rstrip(".")))
    grund = "" if fehler else danach(kopf)
    if grund:
        fehler.append(("Nextcloud", grund.rstrip(".")))
    if not fehler:
        p = os.path.join(lauf["ordner"], "lauf.json")
        kopf["zurueckgenommen"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            _json_speichern(p, kopf)
        except OSError as e:
            _weg(p + ".tmp")
            fehler.append((p, T("fehler", "vermerk", art=type(e).__name__)))
    return fertig, fehler


def mehrere_zuruecknehmen(basis, kennungen, melden=lambda text, i=0, n=0: None, danach=lambda kopf: ""):
    """Neuester zuerst. -> (zurückgenommene Läufe, {Fotos}, [(Foto, Grund)]). Nach einem Fehler geht es nicht weiter, denn
    ältere Läufe können dieselben Fotos betreffen."""
    laeufe_, fotos = 0, set()
    je_lauf = {x["id"]: x for x in laeufe(basis)}
    for k in sorted(kennungen, reverse=True):
        try:
            _n, fehler = zuruecknehmen(basis, k, melden, danach)
        except SicherungFehler as e:
            if not laeufe_:
                raise                                # noch nichts geändert
            return laeufe_, fotos, [("Lauf", str(e))]
        fotos |= {os.path.normcase(d["original"]) for d in je_lauf[k]["fotos"]} - {os.path.normcase(f) for f, _g in fehler}
        if fehler:
            return laeufe_, fotos, fehler
        laeufe_ += 1
    return laeufe_, fotos, []


# ---- Löschen (nur eigene Läufe, nur in den Papierkorb) ----------------------------------------------------------------------
def in_papierkorb(pfade):
    """Wie in Fotiqueta: True, wenn alles im Papierkorb ist. Auf Laufwerken ohne Papierkorb fragt Windows vorher nach."""
    if os.name != "nt" or not pfade:
        return False

    class SHFILEOPSTRUCTW(ctypes.Structure):
        _fields_ = [("hwnd", ctypes.c_void_p), ("wFunc", ctypes.c_uint), ("pFrom", ctypes.c_wchar_p), ("pTo", ctypes.c_wchar_p),
                    ("fFlags", ctypes.c_ushort), ("fAnyOperationsAborted", ctypes.c_int), ("hNameMappings", ctypes.c_void_p),
                    ("lpszProgressTitle", ctypes.c_wchar_p)]
    # FO_DELETE; SILENT | NOCONFIRMATION | ALLOWUNDO | NOERRORUI | WANTNUKEWARNING
    op = SHFILEOPSTRUCTW(None, 3, "\0".join(os.path.abspath(p) for p in pfade) + "\0\0", None, 0x4 | 0x10 | 0x40 | 0x400 | 0x4000, 0, None, None)
    ergebnis = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op))
    return ergebnis == 0 and not op.fAnyOperationsAborted and not any(os.path.exists(lang_pfad(p)) for p in pfade)


def loeschen(basis, kennungen):
    """Läufe in den Papierkorb legen. -> Anzahl. Die Ordner kommen aus laeufe(), nie direkt aus der Kennung."""
    ordner = [x["ordner"] for x in laeufe(basis) if x["id"] in set(kennungen)]
    in_papierkorb(ordner)
    return sum(not os.path.exists(lang_pfad(o)) for o in ordner)
