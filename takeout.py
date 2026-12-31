"""Google Fotos über einen Takeout-Export: Alben nur LESEN, ohne Verbindung und ohne Anmeldung.

Google bietet keine Schnittstelle mehr, über die ein Programm die Alben eines Kontos lesen kann (seit 31.03.2025 liefert die
Library API nur noch Inhalte der eigenen App). Ein Takeout-Export enthält die Alben aber als Ordner:

    Takeout/Google Fotos/Photos from 2019/IMG_1234.jpg                                   Jahresordner (kein Album)
    Takeout/Google Fotos/Photos from 2019/IMG_1234.jpg.supplemental-metadata.json        Angaben zum Foto
    Takeout/Google Fotos/Wien 2019/IMG_1234.jpg                                          dasselbe Foto im Album (Kopie)
    Takeout/Google Fotos/Wien 2019/metadata.json                                         Angaben zum Album (Titel)

Was dieser Leser abfängt:
- Fotos in Alben liegen als volle Kopie auch im Jahresordner, bei mehreren Alben mehrfach -> Kopien zählen als ein Foto
  (ID aus Name, Größe und Aufnahmezeit). Manche Fotos liegen NUR im Albumordner.
- Angaben je Foto: neu „<Name>.supplemental-metadata.json“ (lange Namen gekürzt, z. B. „.supplemental-meta.json“), früher
  „<Name>.json“; Doppelte als „<Name>(1).jpg“ mit „<Name>.jpg.supplemental-metadata(1).json“ bzw. „<Name>.jpg(1).json“.
- Lange Dateinamen sind gekürzt, der volle Name steht im Feld „title“.
- Bearbeitete Fotos kommen zusätzlich als „<Name>-edited.jpg“ (je nach Sprache „-bearbeitet“, „-editado“, auch gekürzt)
  und zählen als dasselbe Foto wie das Original.
- Große Exporte kommen in mehreren ZIP-Dateien. Gelesen wird ein Ordner, der entpackte Exporte und/oder ZIP-Dateien
  enthält, oder eine einzelne ZIP-Datei. ZIP-Dateien werden nicht entpackt.

Der genaue Aufbau ist von Google nicht beschrieben und ändert sich gelegentlich: Die Namen unten (Jahresordner, Sonder-
ordner, Album-Angaben) sind deshalb an einer Stelle gesammelt. Nur Python-Standardbibliothek (und ExifTool für die
Aufnahmezeit am PC, nur wenn nötig)."""
import hashlib
import json
import os
import re
import unicodedata
import zipfile
import zlib

import dienst_basis as db
import sprache

T = sprache.bereich("technik")

# nur Fotos: Videos werden ignoriert (Nutzer 19.12.2026) - nicht in Alben, nicht gesucht, nicht gehasht
ENDUNGEN = (".jpg", ".jpeg", ".png", ".heic", ".heif", ".webp", ".gif", ".tif", ".tiff", ".bmp", ".dng", ".raw", ".cr2",
            ".nef", ".arw", ".avif")
# Jahresordner je Sprache des Kontos: keine Alben
JAHRESORDNER = re.compile(r"(?:Photos from|Fotos von|Fotos de|Photos de|Foto del|Foto's uit) \d{4}", re.I)
# Sonderordner: keine Alben (Archiv, Papierkorb, gesperrter Ordner, ...)
SONDERORDNER = {"archive", "archiv", "archivo", "trash", "bin", "papierkorb", "papelera", "locked folder",
                "gesperrter ordner", "carpeta bloqueada", "failed videos", "fehlgeschlagene videos"}
ALBUM_ANGABEN = {"metadata.json", "metadaten.json", "metadatos.json", "métadonnées.json"}
BEARBEITET = ("edited", "bearbeitet", "editado", "modifié", "modificato")
ZUSATZ = "supplemental-metadata"
NAMENSGRENZE = 47                                    # Takeout kürzt den Namen ohne Endung auf so viele Zeichen
PAKET = 1 << 20
MELDEN_ALLE = 200                                    # Fortschritt/Stopp beim Einlesen alle so viele Dateien


def _klein(name):
    return unicodedata.normalize("NFC", name).lower()


def _teile_name(name):
    """„IMG(1).jpg“ -> („IMG.jpg“, „(1)“)"""
    m = re.fullmatch(r"(.*?)(\(\d+\))?(\.[^.]*)?", name, re.S)
    stamm, nr, endung = m.group(1), m.group(2) or "", m.group(3) or ""
    return stamm + endung, nr


def _json_schluessel(name):
    """Dateiname einer Foto-Angabe -> (Name des Fotos, evtl. gekürzt; „(1)“). „a.jpg.supplemental-metadata(1).json“,
    „a.jpg(1).json“, „a.jpg.supplemental-meta.json“, „a.json“ -> („a.jpg“ bzw. „a“, …)"""
    rumpf = name[:-5]
    m = re.fullmatch(r"(.*?)(\(\d+\))?", rumpf, re.S)
    rumpf, nr = m.group(1), m.group(2) or ""
    if "." in rumpf:
        kopf, schwanz = rumpf.rsplit(".", 1)
        if schwanz and ZUSATZ.startswith(schwanz.lower()) and "." in kopf:
            rumpf = kopf
    return rumpf, nr


def _original_von(name, namen):
    """„a-edited.jpg“ -> „a.jpg“, wenn es das im selben Ordner gibt; sonst None. Eine gekürzte Endung („-edi“, „-bearb“)
    zählt nur, wenn der Name an der Längengrenze von Takeout endet - sonst wäre „Party-e.jpg“ eine Bearbeitung von
    „Party.jpg“."""
    stamm, endung = os.path.splitext(name)
    m = re.fullmatch(r"(.*?)(\(\d+\))?", stamm, re.S)
    stamm, nr = m.group(1), m.group(2) or ""
    if "-" not in stamm:
        return None
    vorn, hinten = stamm.rsplit("-", 1)
    h = hinten.lower()
    if h in BEARBEITET or (h and len(stamm) >= NAMENSGRENZE - 1 and any(w.startswith(h) for w in BEARBEITET)):
        for kandidat in (vorn + nr + endung, vorn + endung):
            if kandidat in namen:
                return kandidat
    return None


def _ab_takeout(teile):
    """Ordnerpfad ab „Takeout“: Entpackt Windows jeden Teil eines Exports in einen eigenen Ordner (takeout-…-001\\Takeout\\…,
    takeout-…-002\\Takeout\\…), gehören die gleichen Ordner darin trotzdem zusammen - Fotos und ihre Angaben können in
    verschiedenen Teilen liegen."""
    teile = [t for t in teile if t not in ("", ".")]
    for i in range(len(teile) - 1, -1, -1):
        if teile[i].lower() == "takeout":
            return tuple(["Takeout"] + teile[i + 1:])
    return tuple(teile)


class _Datei:
    __slots__ = ("pfad", "name", "groesse", "oeffnen", "angaben", "original", "_sha1", "in_zip")

    def __init__(self, pfad, name, groesse, oeffnen, in_zip=False):
        self.pfad, self.name, self.groesse, self.oeffnen, self.in_zip = pfad, name, groesse, oeffnen, in_zip
        self.angaben, self.original, self._sha1 = {}, None, None

    def sha1(self):
        if self._sha1 is None:
            h = hashlib.sha1()
            with self.oeffnen() as f:
                while block := f.read(PAKET):
                    h.update(block)
            self._sha1 = h.hexdigest()
        return self._sha1

    def sha1_oder_nichts(self):
        """Prüfsumme; None, wenn sich das Foto im Export nicht lesen lässt (LESEFEHLER) - dann passt es zu keiner Datei"""
        try:
            return self.sha1()
        except LESEFEHLER:
            return None

    @property
    def titel(self):
        t = self.angaben.get("title")
        return unicodedata.normalize("NFC", t) if isinstance(t, str) and t.strip() else unicodedata.normalize("NFC", self.name)

    @property
    def schluessel(self):
        """ID eines Fotos: Name, Größe, Aufnahmezeit. Die Kopien in Jahres- und Albumordnern stimmen darin überein, ohne
        dass jede Datei des Exports gelesen werden muss. Eine Bearbeitung („-edited“) hat die ID ihres Originals."""
        if self.original is not None:
            return self.original.schluessel
        return f"{_klein(self.titel)}|{self.groesse}|{self.zeit if self.zeit is not None else ''}"

    @property
    def anzeige(self):
        """Name im Album: bei einer Bearbeitung der des Originals"""
        return self.original.titel if self.original is not None else self.titel

    @property
    def zeit(self):
        try:
            return int(self.angaben["photoTakenTime"]["timestamp"])
        except (KeyError, TypeError, ValueError):
            return None


def _name_am_pc(foto, online):
    """Name eines Fotos am PC; bei Platzhaltern „nur online“ ohne die Endung des Clients (.nextcloud)"""
    n = os.path.basename(foto)
    return n[:-10] if foto in online and n.lower().endswith(".nextcloud") else n


# Was beim Lesen einer Datei aus einem Export schiefgehen kann, ohne dass das Programm einen Fehler hat: Platte oder Netz
# (OSError), beschädigte ZIP (BadZipFile, zlib.error, EOFError), ZIP mit Passwort (RuntimeError) und ein Packverfahren, das
# Python nicht auspacken kann (NotImplementedError). Vorher wurde daraus ein „Programmfehler“ (Durchsicht 23.12.2026).
LESEFEHLER = (OSError, zipfile.BadZipFile, zlib.error, EOFError, RuntimeError, NotImplementedError)
_VERFAHREN = {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED, zipfile.ZIP_BZIP2, zipfile.ZIP_LZMA,
              getattr(zipfile, "ZIP_ZSTANDARD", zipfile.ZIP_STORED)}       # Zstandard kennt Python ab 3.14


def zip_hindernis(info):
    """Warum sich ein ZIP-Eintrag nicht auspacken lässt: „passwort“, „verfahren“ oder None (geht)."""
    if info.flag_bits & 0x1:
        return "passwort"
    return None if info.compress_type in _VERFAHREN else "verfahren"


def zip_name(info):
    """Name eines ZIP-Eintrags. ZIP-Dateien vom Mac schreiben die Namen als UTF-8, setzen aber das Kennzeichen dafür nicht;
    zipfile liest sie dann als CP437 („Föhn.jpg“ -> „F├╢hn.jpg“). Ohne Kennzeichen gilt deshalb UTF-8, wenn die Bytes
    gültiges UTF-8 sind - echte CP437-Namen mit Umlauten sind das praktisch nie. Geöffnet wird der Eintrag weiter unter
    info.filename."""
    name = info.filename
    if not info.flag_bits & 0x800 and not name.isascii():
        try:
            name = name.encode("cp437").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            pass
    return name


def _lang_pfad(pfad):
    """Windows-Schreibweise für Pfade über 260 Zeichen (sicherung.lang_pfad; erst hier geladen)"""
    import sicherung
    return sicherung.lang_pfad(pfad)


def sha1_datei(pfad):
    h = hashlib.sha1()
    with open(pfad, "rb") as f:
        while block := f.read(PAKET):
            h.update(block)
    return h.hexdigest()


def aufnahmezeiten_exiftool(fotos, stopp=lambda: False):
    """{Foto: „JJJJ:MM:TT hh:mm:ss“} aus EXIF DateTimeOriginal (Ortszeit ohne Zeitzone)."""
    import album_tags as at
    erg = {}
    for i in range(0, len(fotos), at.PAKET):
        paket = fotos[i:i + at.PAKET]
        aus, _f = at._exiftool(["-j", "-fast", "-EXIF:DateTimeOriginal", *paket], stopp)
        try:
            daten = json.loads(aus) if aus.strip() else []
        except ValueError:
            continue
        je_pfad = {os.path.normcase(os.path.normpath(d.get("SourceFile", ""))): d for d in daten}
        for f in paket:
            d = je_pfad.get(os.path.normcase(os.path.normpath(f))) or {}
            if isinstance(d.get("DateTimeOriginal"), str):
                erg[f] = d["DateTimeOriginal"]
    return erg


def _als_utc(text):
    """„2019:05:11 14:03:22“ -> Sekunden, als wäre es UTC; None bei Unsinn"""
    import calendar
    m = re.match(r"(\d{4}):(\d\d):(\d\d) (\d\d):(\d\d):(\d\d)", text or "")
    if not m or m.group(1) == "0000":
        return None
    try:
        return calendar.timegm(tuple(int(x) for x in m.groups()) + (0, 0, 0))
    except (ValueError, OverflowError):
        return None


def zeit_passt(exif_text, zeitstempel):
    """Ortszeit am PC gegen die UTC-Zeit von Google: gleich bis auf eine Zeitzone (volle Viertelstunden, höchstens 14 h)."""
    ort = _als_utc(exif_text)
    if ort is None or zeitstempel is None:
        return False
    d = abs(ort - zeitstempel)
    rest = d % 900
    return d <= 14 * 3600 + 2 and min(rest, 900 - rest) <= 2


class Takeout:
    art, name = "takeout", "Google Fotos"
    faehigkeiten = frozenset({"nur_lesen"})

    def __init__(self, quelle, aufnahmezeiten=aufnahmezeiten_exiftool, speicher=None):
        self.quelle = os.path.abspath(quelle) if quelle else ""
        self._aufnahmezeiten = aufnahmezeiten
        self._speicher = speicher                    # Datei für gemerkte Zuordnungen; None = neben den Einstellungen
        self._alben = None                           # {Albumname: {ID (Datei.schluessel): Dateiname}}
        self._dateien = []                           # alle Fotos des Exports (auch Kopien)
        self._zips = {}                              # Pfad -> offene ZipFile, nur während gelesen wird (Windows sperrt sie)
        self._weiter = lambda i, n: None             # Fortschritt; darf at.Gestoppt auslösen (siehe beobachten)
        self._stopp = lambda: False
        self.hinweise = []                           # was beim Lesen auffiel (für den Bericht)

    def beobachten(self, weiter, stopp):
        """weiter(i, n) beim Einlesen des Exports (meldet Fortschritt, bricht bei „Stoppen“ ab); stopp() für ExifTool."""
        self._weiter, self._stopp = weiter, stopp

    def konto(self):
        return f"takeout\n{os.path.normcase(self.quelle)}"

    # ---- lesen ----------------------------------------------------------------------------------------------------
    def anmelden(self):
        if not self.quelle or not os.path.exists(_lang_pfad(self.quelle)):
            raise db.DienstFehler(T("takeout", "quelle_fehlt", pfad=self.quelle or "-"))
        self._einlesen()
        if not self._dateien:
            raise db.DienstFehler(T("takeout", "kein_export"))
        return "takeout", "Google Takeout"

    def alben(self):
        if self._alben is None:
            self._einlesen()
        return sorted(self._alben, key=str.lower)

    def album_inhalt(self, album):
        if self._alben is None:
            self._einlesen()
        if album not in self._alben:
            raise db.DienstFehler(T("takeout", "album_fehlt", name=album), 404)
        return dict(self._alben[album])

    def album_ids(self, album):
        return set(self.album_inhalt(album))

    album_anlegen = db.nur_lesen("album_anlegen")
    ins_album = db.nur_lesen("ins_album")
    album_umbenennen = db.nur_lesen("album_umbenennen")

    def schliessen(self):
        for z in self._zips.values():
            z.close()
        self._zips = {}

    def _zip(self, pfad):
        z = self._zips.get(pfad)
        if z is None:
            z = self._zips[pfad] = zipfile.ZipFile(_lang_pfad(pfad))
        return z

    # ---- Export lesen -------------------------------------------------------------------------------------------------
    def _quellen(self):
        """-> [(Ordnerpfad als Tupel, [_Datei], {Name: Inhalt der JSON-Dateien})] je Ordner des Exports"""
        ordner = {}

        def dazu(teile, name, groesse, oeffnen, pfad, in_zip=False):
            ordner.setdefault(_ab_takeout(teile), []).append((name, groesse, oeffnen, pfad, in_zip))

        def zip_lesen(pfad):
            try:
                z = self._zip(pfad)
            except LESEFEHLER:                       # auch eine ZIP-Datei neuerer Bauart (NotImplementedError)
                self.hinweise.append(T("takeout", "zip_unlesbar", name=os.path.basename(pfad)))
                return
            for info in z.infolist():
                if info.is_dir():
                    continue
                teile = zip_name(info).replace("\\", "/").split("/")
                dazu(teile[:-1], teile[-1], info.file_size,
                     lambda pfad=pfad, name=info.filename: self._zip(pfad).open(name), f"{pfad}!{info.filename}", True)

        if os.path.isfile(_lang_pfad(self.quelle)):
            zip_lesen(self.quelle)
        else:
            lang = _lang_pfad(self.quelle)           # auch Exporte finden, die tief in Ordnern liegen (über 260 Zeichen)
            for wurzel, dirs, files in os.walk(lang):
                dirs.sort()
                rel = os.path.relpath(wurzel, lang)
                teile = [] if rel == "." else rel.split(os.sep)
                for n in sorted(files):
                    p = os.path.join(self.quelle, *teile, n)
                    if n.lower().endswith(".zip"):
                        zip_lesen(p)
                    else:
                        try:
                            groesse = os.path.getsize(_lang_pfad(p))
                        except OSError:
                            continue
                        dazu(teile, n, groesse, lambda p=p: open(_lang_pfad(p), "rb"), p)
        return ordner

    def _einlesen(self):
        try:
            self._einlesen_offen()
        finally:
            self.schliessen()                        # ZIP-Dateien nicht gesperrt lassen; finden() öffnet bei Bedarf neu

    def _einlesen_offen(self):
        self.schliessen()
        self._dateien, alben_roh = [], {}
        ordner = self._quellen()
        n = sum(len(e) for e in ordner.values())
        i = 0
        self._weiter(0, n)
        for teile, eintraege in ordner.items():
            name_ordner = teile[-1] if teile else ""
            jsons, medien, album_titel = {}, [], None
            for name, groesse, oeffnen, pfad, in_zip in eintraege:
                i += 1
                if i % MELDEN_ALLE == 0:
                    self._weiter(i, n)
                klein = name.lower()
                if klein.endswith(".json"):
                    if groesse > 1 << 20:                # Angaben zu einem Foto sind klein; alles andere ist kein Takeout
                        continue
                    try:
                        with oeffnen() as f:
                            inhalt = json.loads(f.read().decode("utf-8-sig"))
                    except (ValueError, *LESEFEHLER):        # ValueError: auch UnicodeDecodeError und kaputtes JSON
                        continue
                    if not isinstance(inhalt, dict):
                        continue
                    if "photoTakenTime" in inhalt:
                        jsons[name] = inhalt
                    elif (klein in ALBUM_ANGABEN or re.fullmatch(r"meta(data|daten|datos)(\(\d+\))?\.json", klein)) \
                            and isinstance(inhalt.get("title"), str):
                        album_titel = inhalt["title"]
                elif klein.endswith(ENDUNGEN):
                    medien.append(_Datei(pfad, name, groesse, oeffnen, in_zip))
            if not medien:
                continue
            # Nur Ordner, die zum Export gehören: unter „Takeout“ oder mit Google-Angaben. Sonst würden Bilderordner neben
            # dem Export (z. B. in „Downloads“) zu Alben.
            if not (teile and teile[0].lower() == "takeout") and not jsons and album_titel is None:
                continue
            self._angaben_zuordnen(medien, jsons)
            namen = {d.name: d for d in medien}
            for d in medien:                         # Bearbeitung -> Original (gleiche ID), nur ohne eigene Angaben
                if not d.angaben:
                    orig = _original_von(d.name, namen)
                    if orig and namen[orig] is not d and namen[orig].original is None:
                        d.original = namen[orig]
            self._dateien.extend(medien)
            if self._ist_album(teile):
                titel = unicodedata.normalize("NFC", (album_titel or "").strip() or re.sub(r"\(\d+\)$", "", name_ordner).strip())
                alben_roh.setdefault(titel, []).extend(medien)
        self._weiter(n, n)
        self._alben = {}
        for titel, medien in alben_roh.items():
            inhalt = {}
            for d in medien:                         # Kopien desselben Fotos = ein Eintrag
                inhalt.setdefault(d.schluessel, d.anzeige)
            self._alben[titel] = inhalt

    @staticmethod
    def _ist_album(teile):
        if not teile:
            return False
        name = re.sub(r"\(\d+\)$", "", teile[-1]).strip()
        if JAHRESORDNER.fullmatch(name) or name.lower() in SONDERORDNER:
            return False
        # Ordner, die direkt den Export bilden („Takeout“, „Google Fotos“), sind keine Alben, wenn darin weitere Ordner liegen
        return name.lower() not in {"takeout", "google fotos", "google photos"}

    @staticmethod
    def _angaben_zuordnen(medien, jsons):
        """Angaben (JSON) den Fotos im selben Ordner zuordnen: erst über den Dateinamen, sonst über „title“."""
        frei = dict(jsons)
        alle = {d.name for d in medien}
        je_schluessel = {}
        for jn in jsons:
            je_schluessel.setdefault(_json_schluessel(jn), []).append(jn)
        for d in medien:
            basis, nr = _teile_name(d.name)
            treffer = je_schluessel.get((basis, nr)) or je_schluessel.get((os.path.splitext(basis)[0], nr))
            if not treffer and _original_von(d.name, alle) is None:   # gekürzter Name in der JSON-Datei; eine
                treffer = [jn for (b, n), liste in je_schluessel.items() for jn in liste   # Bearbeitung nimmt dem
                           if n == nr and len(b) >= 20 and basis.startswith(b)]           # Original nichts weg
            treffer = [jn for jn in treffer or [] if jn in frei]
            if len(treffer) == 1:
                d.angaben = frei.pop(treffer[0])
        for d in medien:                             # Rest über den Titel, nur wenn eindeutig
            if d.angaben:
                continue
            passend = [jn for jn, inhalt in frei.items() if isinstance(inhalt.get("title"), str)
                       and _klein(inhalt["title"]) == _klein(d.name)]
            if len(passend) == 1:
                d.angaben = frei.pop(passend[0])

    # ---- gemerkte Zuordnungen ---------------------------------------------------------------------------------------
    # Schreibt „Google Fotos → Fotos“ Album-Tags in ein Foto, ändern sich Bytes und Größe: Ohne EXIF-Aufnahmezeit (Screenshots,
    # viele PNG) fände der Leser es beim nächsten Lauf nicht wieder. Das Dateidatum bleibt beim Schreiben aber gleich (-P,
    # höchstens eine Sekunde Versatz, siehe album_schreiben.schreiben). Deshalb merkt sich der Leser je Foto: Pfad,
    # Änderungszeit -> ID. Gilt nur, solange es die ID im gelesenen Export gibt. Einträge gelöschter Fotos fallen beim Speichern weg.
    def _speicher_datei(self):
        if self._speicher:
            return self._speicher
        import merker
        return os.path.join(os.path.dirname(merker.DATEI), "takeout_zuordnungen.json")

    def _gemerkt_laden(self):
        try:
            with open(self._speicher_datei(), encoding="utf-8") as f:
                daten = json.load(f)
            return daten if isinstance(daten, dict) else {}
        except (OSError, ValueError):
            return {}

    def _gemerkt_sichern(self, daten):
        ziel = self._speicher_datei()
        try:
            os.makedirs(os.path.dirname(ziel), exist_ok=True)
            with open(ziel + ".tmp", "w", encoding="utf-8") as f:
                json.dump(daten, f, ensure_ascii=False)
            os.replace(ziel + ".tmp", ziel)
        except OSError:
            pass                                     # nur eine Abkürzung für später, kein Fehler für den Nutzer

    # ---- Fehlende Fotos auspacken (Import-Assistent, Nutzer 22.12.2026) ---------------------------------------------
    def _datei(self, kennung):
        """Foto zu einer ID; das Verzeichnis dazu wird einmal je Einlesen gebaut (nicht bei jedem Aufruf alles absuchen)"""
        if self._alben is None:
            self._einlesen()
        if getattr(self, "_index_von", None) is not self._dateien:
            self._index, self._index_von = {}, self._dateien
            for d in self._dateien:
                self._index.setdefault(d.schluessel, d)
        return self._index.get(kennung)

    def liegt_in(self, ordner):
        """Liegt ein ausgepacktes Foto des Exports im Bilderordner? Dann würde es mit sich selbst verglichen, und die Tags
        kämen in den Export statt in die eigenen Fotos. ZIP-Dateien stören dort nicht."""
        b = os.path.normcase(os.path.abspath(ordner)).rstrip("\\/") + os.sep
        return any(not d.in_zip and os.path.normcase(os.path.abspath(d.pfad)).startswith(b) for d in self._dateien)

    def groesse(self, kennung):
        """Bytes des Fotos mit dieser ID (0 = unbekannt), für die Platzprüfung vor dem Auspacken"""
        d = self._datei(kennung)
        return d.groesse if d is not None else 0

    def auspacken(self, kennung, ziel):
        """Foto mit dieser ID als Datei ablegen (Ordner werden angelegt). Erst unter einem Hilfsnamen, dann umbenannt:
        Ein Abbruch hinterlässt keine halbe Datei unter dem richtigen Namen. Eine vorhandene Datei wird nie überschrieben."""
        d = self._datei(kennung)
        if d is None:
            raise db.DienstFehler(T("takeout", "album_fehlt", name=kennung), 404)
        if os.path.exists(ziel):
            raise FileExistsError(ziel)
        os.makedirs(os.path.dirname(ziel), exist_ok=True)
        teil = ziel + ".teil"
        try:
            with d.oeffnen() as q, open(teil, "wb") as z:
                while block := q.read(PAKET):
                    z.write(block)
            os.rename(teil, ziel)
        finally:
            if os.path.exists(teil):
                os.remove(teil)
        zeit = getattr(d, "mtime", None) or d.zeit   # Dateidatum wie in der Quelle bzw. Aufnahmezeit laut Google
        if zeit:
            try:
                os.utime(ziel, (zeit, zeit))
            except (OSError, OverflowError, ValueError):
                pass

    def gehoert(self, pfad, kennung):
        """Ist die Datei am Ziel schon dieses Foto (früher ausgepackt)? Gemerkte Zuordnung oder gleiche Bytes."""
        e = self._gemerkt_laden().get(os.path.normcase(os.path.abspath(pfad)))
        lang = _lang_pfad(pfad)                      # ausgepackt wird auch über 260 Zeichen - dann auch so nachsehen
        try:
            if isinstance(e, dict) and e.get("id") == kennung and abs(os.stat(lang).st_mtime_ns - int(e["zeit"])) <= 15 * 10 ** 8:
                return True
        except (OSError, KeyError, TypeError, ValueError):
            pass
        d = self._datei(kennung)
        try:
            return d is not None and os.path.getsize(lang) == d.groesse and sha1_datei(lang) == d.sha1()
        except LESEFEHLER:
            return False
        finally:
            self.schliessen()

    def zuordnungen_merken(self, paare):
        """{Foto am PC: ID} - z. B. nach dem Auspacken, denn mit Album-Tag stimmen die Bytes nicht mehr"""
        gemerkt = self._gemerkt_laden()
        for f, kennung in paare.items():
            try:
                gemerkt[os.path.normcase(os.path.abspath(f))] = {"id": kennung, "zeit": os.stat(_lang_pfad(f)).st_mtime_ns}
            except OSError:
                continue
        self._gemerkt_sichern(gemerkt)

    # ---- Fotos am PC finden -----------------------------------------------------------------------------------------
    def finden(self, fotos, online=(), auswahl=None, weiter=lambda i, n: None, aufrufen=lambda f: f()):
        try:
            return self._finden(fotos, online, auswahl, weiter)
        finally:
            self.schliessen()

    def _finden(self, fotos, online, auswahl, weiter):
        """Fotos am PC im Export suchen, in dieser Reihenfolge:
        1. gleiche Bytes (SHA-1; gehasht wird nur, wenn es eine Datei gleicher Größe im Export gibt),
        2. gleicher Name (aus „title“, ohne Groß/klein) und gleiche Größe,
        3. gleicher Name und gleiche Aufnahmezeit (EXIF am PC gegen „photoTakenTime“, bis auf die Zeitzone).
        Bei 2. und 3. nur, wenn es genau ein passendes Foto gibt. Platzhalter „nur online“ nur über einen eindeutigen Namen.
        Davor: früher gefundene Fotos über Pfad und Änderungszeit (siehe „gemerkte Zuordnungen“).
        -> {Foto: Fundstelle oder db.NOCH_NICHT}"""
        if self._alben is None:
            self._einlesen()
        online = set(online)
        nach_groesse, nach_name = {}, {}
        for d in self._dateien:
            nach_groesse.setdefault(d.groesse, []).append(d)
            nach_name.setdefault(_klein(d.titel), []).append(d)

        def eindeutig(liste):
            s = {d.schluessel for d in liste}
            return next(iter(s)) if len(s) == 1 else None

        gemerkt = self._gemerkt_laden()
        alle_ids = {d.schluessel for d in self._dateien}

        def aus_speicher(f):
            e = gemerkt.get(os.path.normcase(os.path.abspath(f)))
            try:
                if isinstance(e, dict) and e.get("id") in alle_ids and abs(os.stat(_lang_pfad(f)).st_mtime_ns - int(e["zeit"])) <= 15 * 10 ** 8:
                    return e["id"]
            except (OSError, KeyError, TypeError, ValueError):
                pass
            return None

        fotos = [f for f in fotos if auswahl is None or auswahl(_name_am_pc(f, online)) or aus_speicher(f)
                 or self._gleich_gross_moeglich(f, nach_groesse, online)]
        erg, offen = {}, []
        for i, f in enumerate(fotos, 1):
            if i % 50 == 1:
                weiter(i, len(fotos))
            if f not in online and (gid := aus_speicher(f)):
                erg[f] = db.Fundstelle(gid)
                continue
            name = _klein(_name_am_pc(f, online))
            if f in online:
                sha = eindeutig(nach_name.get(name, []))
                erg[f] = db.Fundstelle(sha) if sha else db.NOCH_NICHT
                continue
            try:
                groesse = os.path.getsize(_lang_pfad(f))     # Pfade über 260 Zeichen gälten sonst als fehlend
            except OSError:
                erg[f] = db.NOCH_NICHT
                continue
            gleich_gross = nach_groesse.get(groesse, [])
            if gleich_gross:                         # 1. gleiche Bytes: nur Dateien gleicher Größe werden gelesen
                try:
                    sha = sha1_datei(_lang_pfad(f))
                except OSError:                      # gerade gesperrt: dann gelten Name und Größe (2.) - ein einzelnes
                    sha = None                       # Foto darf nicht den ganzen Plan abbrechen (Prüfung 30.12.2026)
                treffer = sha and eindeutig([d for d in gleich_gross if d.sha1_oder_nichts() == sha])
                if treffer:
                    erg[f] = db.Fundstelle(treffer)
                    continue
            gleich_benannt = nach_name.get(name, [])
            sha = eindeutig([d for d in gleich_benannt if d.groesse == groesse])
            if sha:
                erg[f] = db.Fundstelle(sha)
            elif gleich_benannt:
                offen.append(f)
            else:
                erg[f] = db.NOCH_NICHT
        if offen:                                    # 3. Aufnahmezeit, in einem Rutsch
            zeiten = self._aufnahmezeiten(offen, self._stopp)
            for f in offen:
                passend = [d for d in nach_name[_klein(os.path.basename(f))] if zeit_passt(zeiten.get(f), d.zeit)]
                sha = eindeutig(passend)
                erg[f] = db.Fundstelle(sha) if sha else db.NOCH_NICHT
        neu = False
        # Fotos, die es nicht mehr gibt. Fehlt auch der Ordner, ist vielleicht nur das Laufwerk gerade nicht da: Dann bleibt
        # die Zuordnung, sonst käme das Foto nach dem Anstecken ein zweites Mal (Prüfung 31.12.2026)
        for k in [k for k in gemerkt if not os.path.exists(_lang_pfad(k)) and os.path.isdir(_lang_pfad(os.path.dirname(k)))]:
            del gemerkt[k]
            neu = True
        for f, x in erg.items():
            if isinstance(x, db.Fundstelle) and f not in online:
                k = os.path.normcase(os.path.abspath(f))
                try:
                    zeit = os.stat(_lang_pfad(f)).st_mtime_ns
                except OSError:
                    continue
                if gemerkt.get(k) != {"id": x.id, "zeit": zeit}:
                    gemerkt[k], neu = {"id": x.id, "zeit": zeit}, True
        if neu:
            self._gemerkt_sichern(gemerkt)
        return {f: erg[f] for f in fotos}            # Reihenfolge wie übergeben

    @staticmethod
    def _gleich_gross_moeglich(f, nach_groesse, online):
        if f in online:
            return False
        try:
            return os.path.getsize(_lang_pfad(f)) in nach_groesse
        except OSError:
            return False
