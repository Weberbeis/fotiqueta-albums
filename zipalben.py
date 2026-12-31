"""Album-ZIPs: Alben aus heruntergeladenen oder selbst gepackten Alben LESEN, egal woher - ohne Verbindung, ohne Anmeldung.

Viele Dienste lassen ein Album als ZIP-Datei herunterladen (OneDrive, Google Fotos, Dropbox, Immich, Synology …), und man
kann ein Album auch selbst packen (Nutzer 22.12.2026). Gelesen wird ein Ordner:

    Album-ZIPs/Testalbum.zip              ein Album: Name der ZIP-Datei; die Fotos darin (auch in Unterordnern der ZIP)
    Album-ZIPs/Wien 2019/IMG_1.jpg        ein Album: entpackt, Name des Unterordners; nur Fotos direkt darin
    Album-ZIPs/OneDrive_1_22_12_2026.zip  noch nicht umbenannter Download: übergangen und gemeldet (sonst Datums-Alben)

oder eine bzw. mehrere ZIP-Dateien (Pfade durch Zeilenumbruch getrennt, so wählt sie der Import-Assistent). ZIP-Dateien
werden nicht entpackt. Nur Fotos, Videos werden ignoriert. Gefunden werden die Fotos am PC wie bei Takeout (takeout.py):
gleiche Bytes, sonst gleicher Name und gleiche Größe. Der Ordner mit den Alben darf nicht im Bilderordner liegen (und
umgekehrt), sonst würden die Fotos mit sich selbst abgeglichen.

Fotiqueta benennt Kamerafotos nach der Aufnahmezeit um („IMG_2186.JPG“ -> „IMG_20261104_114245.jpg“) und schreibt Tags
hinein: Dann stimmen weder Name noch Bytes. Darum zuletzt: gleiche EXIF-Aufnahmezeit (mit Sekundenbruchteilen, falls
vorhanden) und gleiches Kameramodell; am PC gelesen werden dafür nur Fotos, deren Name diese Zeit enthält
(„…20261104_114245…“), und nur für Album-Fotos, die sonst nicht gefunden wurden. Ein solcher Treffer gilt nur, wenn auch
der Bildinhalt gleich ist (ExifTool „ImageDataHash“: gleich, auch wenn Tags dazukamen) - Serienbilder haben dieselbe
Sekunde. Ohne Bildvergleich gilt er nur bei gleichen Sekundenbruchteilen. Bleibt es unklar, wird nichts zugeordnet und
nichts ausgepackt. Gelesen wird in Paketen (Temp-Ordner bleibt klein), der Fortschritt wird gemeldet. Doppelte Fotos in einer ZIP (iCloud: „IMG_2186.JPG“ und
„IMG_2186-1.JPG“, gleiche Bytes) zählen einmal; gleicher Name und gleiche Größe bei anderem Inhalt sind zwei Fotos."""
import json
import os
import re
import shutil
import tempfile
import time
import unicodedata

import dienst_basis as db
import sprache
import takeout as to

T = sprache.bereich("technik")

# so heißen Downloads, solange sie nicht umbenannt sind - nur eindeutige Muster, „Album 2019“ ist ein echter Name:
# OneDrive „OneDrive_1_22_12_2026.zip“, Google Fotos „Photos-001.zip“, jeweils auch mit „ (1)“ vom Browser
OHNE_NAMEN = re.compile(r"(?:OneDrive(?:_\d+)*(?:_\d{1,4}[._-]\d{1,2}[._-]\d{1,4})?|Photos-\d{3}|iCloud[ _](?:Fotos|Photos))"
                        r"(?: ?\(\d+\))?", re.I)
ZEIT_IM_NAMEN = re.compile(r"(\d{8})[_-]?(\d{6})")       # „IMG_20261104_114245“, „20261104-114245“
ANFANG = 512 * 1024                                  # so viel einer JPEG-Datei genügt ExifTool für die Aufnahmezeit
JPEG = (".jpg", ".jpeg")
PAKET_DATEIEN, PAKET_BYTES = 200, 256 * 1024 * 1024  # so viel liegt höchstens zugleich im Temp-Ordner


class _ZipDatei(to._Datei):
    """Foto in einem Album: mit Dateidatum der Quelle; „zusatz“ trennt Fotos gleichen Namens und gleicher Größe, deren
    Inhalt verschieden ist"""
    __slots__ = ("mtime", "zusatz", "crc")

    def __init__(self, pfad, name, groesse, oeffnen, mtime=None, crc=None, in_zip=False):
        super().__init__(pfad, name, groesse, oeffnen, in_zip)
        self.mtime, self.zusatz, self.crc = mtime, "", crc      # crc: Prüfsumme aus dem ZIP-Verzeichnis (kostet nichts)

    @property
    def schluessel(self):
        return super().schluessel + self.zusatz


def _zip_zeit(info):
    """Datum eines ZIP-Eintrags (Ortszeit) als Sekunden, None bei Unsinn"""
    try:
        return time.mktime((*info.date_time, 0, 0, -1)) if info.date_time[0] > 1980 else None
    except (OverflowError, ValueError, TypeError):
        return None


def _stempel(exif_zeit):
    """„2026:11:04 11:42:45“ -> „20261104114245“ (so steckt die Zeit in Fotiqueta-Namen); None bei Unsinn"""
    m = re.match(r"(\d{4}):(\d\d):(\d\d) (\d\d):(\d\d):(\d\d)", exif_zeit or "")
    return "".join(m.groups()) if m and m.group(1) != "0000" else None


def _exif(dateien, stopp):
    """{Pfad: (Aufnahmezeit, Sekundenbruchteil, Modell)} aus EXIF; ohne Aufnahmezeit kein Eintrag"""
    import album_tags as at
    erg = {}
    for i in range(0, len(dateien), at.PAKET):
        paket = dateien[i:i + at.PAKET]
        aus, _f = at._exiftool(["-j", "-fast", "-EXIF:DateTimeOriginal", "-EXIF:SubSecTimeOriginal", "-EXIF:Model", *paket], stopp)
        try:
            daten = json.loads(aus) if aus.strip() else []
        except ValueError:
            continue
        je_pfad = {os.path.normcase(os.path.normpath(d.get("SourceFile", ""))): d for d in daten}
        for f in paket:
            d = je_pfad.get(os.path.normcase(os.path.normpath(f))) or {}
            if _stempel(d.get("DateTimeOriginal")):
                erg[f] = (d["DateTimeOriginal"], str(d.get("SubSecTimeOriginal", "")), str(d.get("Model", "")).strip())
    return erg


def _bildhash(dateien, stopp):
    """{Pfad: Prüfsumme des Bildinhalts ohne Metadaten}; ohne Eintrag, wenn ExifTool sie für die Dateiart nicht bildet"""
    import album_tags as at
    erg = {}
    for i in range(0, len(dateien), at.PAKET):
        paket = dateien[i:i + at.PAKET]
        aus, _f = at._exiftool(["-j", "-ImageDataHash", *paket], stopp)
        try:
            daten = json.loads(aus) if aus.strip() else []
        except ValueError:
            continue
        je_pfad = {os.path.normcase(os.path.normpath(d.get("SourceFile", ""))): d for d in daten}
        for f in paket:
            h = (je_pfad.get(os.path.normcase(os.path.normpath(f))) or {}).get("ImageDataHash")
            if h:
                erg[f] = str(h)
    return erg


def albumname(pfad):
    """Name der ZIP-Datei bzw. des Ordners ohne „.zip“ - auch doppelt: Windows blendet Endungen aus, dann wird beim
    Umbenennen leicht „Testalbum.zip.zip“ daraus (Nutzer 22.12.2026)"""
    n = os.path.basename(pfad.rstrip("\\/"))
    while n.lower().endswith(".zip") and len(n) > 4:
        n = n[:-4]
    return unicodedata.normalize("NFC", n).strip()


def ohne_namen(pfad):
    """Noch nicht umbenannter Download? „OneDrive_1_22_12_2026.zip“, „Photos-001 (1).zip“"""
    return bool(OHNE_NAMEN.fullmatch(albumname(pfad)))


def _norm(pfad):
    return os.path.normcase(os.path.abspath(pfad)).rstrip("\\/") + os.sep


def pfade(quelle):
    """Quelle -> Liste der Pfade (mehrere ZIP-Dateien stehen durch Zeilenumbruch getrennt)"""
    return [p for p in (quelle or "").split("\n") if p.strip()]


def ueberschneidung(quelle, bilderordner):
    """Liegt der Ordner mit den Alben (oder eine der ZIP-Dateien) im Bilderordner, ist er es selbst oder liegt der
    Bilderordner darin?"""
    if not bilderordner:
        return False
    b = _norm(bilderordner)
    for p in pfade(quelle):
        if os.path.isdir(to._lang_pfad(p)):          # Ordner voller Alben: weder darin noch darüber
            q = _norm(p)
            if q.startswith(b) or b.startswith(q):
                return True
        elif _norm(os.path.dirname(p)).startswith(b):    # einzelne ZIP-Datei: nur nicht im Bilderordner
            return True
    return False


class ZipAlben(to.Takeout):
    art, name = "zipalben", "Album-ZIPs"
    faehigkeiten = frozenset({"nur_lesen"})

    def konto(self):
        return f"zipalben\n{os.path.normcase(self.quelle)}"

    def anmelden(self):
        fehlt = [p for p in pfade(self.quelle) if not os.path.exists(to._lang_pfad(p))] or ([] if pfade(self.quelle) else ["-"])
        if fehlt:
            raise db.DienstFehler(T("zipalben", "quelle_fehlt", pfad=fehlt[0]))
        self._einlesen()
        if not self._alben:
            raise db.DienstFehler(T("zipalben", "keine_alben") + "".join(" " + h for h in self.hinweise))
        return "zipalben", T("zipalben", "version")

    def album_inhalt(self, album):
        if self._alben is None:
            self._einlesen()
        if album not in self._alben:
            raise db.DienstFehler(T("zipalben", "album_fehlt", name=album), 404)
        return dict(self._alben[album])

    def _alben_quellen(self):
        """-> [(Pfad, ist_zip)]: gewählte ZIP-Dateien; bei einem Ordner seine ZIP-Dateien und Unterordner (nicht tiefer)"""
        erg = []
        for quelle in pfade(self.quelle):
            if os.path.isfile(to._lang_pfad(quelle)):
                if quelle.lower().endswith(".zip"):
                    erg.append((quelle, True))
                continue
            try:
                namen = sorted(os.listdir(to._lang_pfad(quelle)), key=str.lower)
            except OSError:
                continue
            for n in namen:
                p = os.path.join(quelle, n)
                if n.lower().endswith(".zip") and os.path.isfile(to._lang_pfad(p)):
                    erg.append((p, True))
                elif os.path.isdir(to._lang_pfad(p)) and not n.startswith("."):
                    erg.append((p, False))
        return erg

    def _einlesen_offen(self):
        self.schliessen()
        self._dateien, alben_roh, self.hinweise = [], {}, []
        eintraege, ohne = [], []
        for p, ist_zip in self._alben_quellen():
            titel = albumname(p)
            if ohne_namen(p) or not titel:           # auch „ .zip“: ein Album ohne Namen gibt es nicht
                ohne.append(os.path.basename(p))
                continue
            if ist_zip:
                try:
                    infos = [i for i in self._zip(p).infolist() if not i.is_dir()]
                except to.LESEFEHLER:                # auch eine ZIP-Datei neuerer Bauart (NotImplementedError)
                    self.hinweise.append(T("zipalben", "zip_unlesbar", name=os.path.basename(p)))
                    continue
                gesperrt = {}                        # Fotos, die sich nicht auspacken lassen: Grund -> Anzahl
                for info in infos:
                    name = to.zip_name(info).replace("\\", "/").rsplit("/", 1)[-1]
                    if name.lower().endswith(to.ENDUNGEN) and not name.startswith("._"):     # „._x.jpg“: Mac-Beiwerk
                        hindernis = to.zip_hindernis(info)
                        if hindernis:                # mit Passwort oder unbekanntem Packverfahren: nennen statt abbrechen
                            gesperrt[hindernis] = gesperrt.get(hindernis, 0) + 1
                            continue
                        eintraege.append((titel, _ZipDatei(f"{p}!{info.filename}", name, info.file_size,
                                                           lambda p=p, n=info.filename: self._zip(p).open(n), _zip_zeit(info),
                                                           info.CRC, True)))
                for grund, anzahl in sorted(gesperrt.items()):
                    self.hinweise.append(T("zipalben", "zip_" + grund, name=os.path.basename(p), anzahl=anzahl))
            else:
                try:
                    namen = sorted(os.listdir(to._lang_pfad(p)))
                except OSError:
                    continue
                for name in namen:
                    f = os.path.join(p, name)
                    if name.lower().endswith(to.ENDUNGEN) and not name.startswith("._") and os.path.isfile(to._lang_pfad(f)):
                        try:
                            st = os.stat(to._lang_pfad(f))
                        except OSError:
                            continue
                        eintraege.append((titel, _ZipDatei(f, name, st.st_size, lambda f=f: open(to._lang_pfad(f), "rb"), st.st_mtime)))
        if ohne:
            self.hinweise.append(T("zipalben", "umbenennen", namen=", ".join(ohne)))
        eintraege = self._ohne_doppelte(eintraege)
        self._gleiche_namen_trennen(eintraege)
        self._zeiten, self.hinweise_finden, self.nicht_auspacken = {}, [], set()     # erst beim Finden gefüllt
        n = len(eintraege)
        self._weiter(0, n)
        for i, (titel, d) in enumerate(eintraege, 1):
            if i % to.MELDEN_ALLE == 0:
                self._weiter(i, n)
            self._dateien.append(d)
            alben_roh.setdefault(titel, []).append(d)
        self._weiter(n, n)
        # dasselbe Foto in mehreren Alben = ein Foto (ID aus Name und Größe, siehe takeout._Datei.schluessel)
        self._alben = {titel: {d.schluessel: d.anzeige for d in medien} for titel, medien in alben_roh.items() if medien}

    @staticmethod
    def _ohne_doppelte(eintraege):
        """Gleiche Bytes zweimal im selben Album (iCloud „IMG_2186-1.JPG“) -> nur das erste; gelesen wird nur bei gleicher Größe"""
        je_groesse = {}
        for titel, d in eintraege:
            je_groesse.setdefault((titel, d.groesse), []).append(d)
        weg = set()
        for gruppe in je_groesse.values():
            if len(gruppe) > 1:
                gesehen = set()
                for d in gruppe:
                    try:
                        h = d.sha1()
                    except to.LESEFEHLER:
                        continue
                    if h in gesehen:
                        weg.add(id(d))
                    gesehen.add(h)
        return [(t, d) for t, d in eintraege if id(d) not in weg]

    @staticmethod
    def _gleiche_namen_trennen(eintraege):
        """Gleicher Name und gleiche Größe gelten als dasselbe Foto (dasselbe Foto in zwei Alben). Ist der Inhalt aber
        verschieden, sind es zwei Fotos: Sie bekommen verschiedene IDs. Gelesen werden nur solche Namensvettern."""
        gruppen = {}
        for _titel, d in eintraege:
            gruppen.setdefault((to._klein(d.titel), d.groesse), []).append(d)
        for gruppe in gruppen.values():
            if len(gruppe) < 2:
                continue
            summen = {}
            if all(d.crc is not None for d in gruppe):       # ZIP-Einträge: die Prüfsumme steht schon im Verzeichnis
                summen = {id(d): f"{d.crc:08x}" for d in gruppe}
            else:
                for d in gruppe:
                    try:
                        summen[id(d)] = d.sha1()
                    except to.LESEFEHLER:
                        pass
            if len(set(summen.values())) > 1:
                for d in gruppe:
                    d.zusatz = "|" + summen.get(id(d), "?")[:12]

    @staticmethod
    def _kopie(d, ziel, hoechstens=None):
        """Foto (auch aus einer ZIP-Datei) in eine Datei legen, auf Wunsch nur den Anfang; False, wenn es sich nicht lesen
        lässt. Geht das Schreiben nicht (Temp-Ordner voll), bricht der Plan ab: Ein still übergangenes Foto gälte sonst
        als fehlend und würde doppelt ausgepackt."""
        try:
            q = d.oeffnen()
        except to.LESEFEHLER:
            return False
        with q:
            try:
                z = open(ziel, "wb")
            except OSError:
                raise db.DienstFehler(T("zipalben", "temp_voll")) from None
            rest = hoechstens
            try:
                while rest is None or rest > 0:
                    try:
                        block = q.read(to.PAKET if rest is None else min(rest, to.PAKET))
                    except to.LESEFEHLER:
                        return False
                    if not block:
                        break
                    z.write(block)
                    if rest is not None:
                        rest -= len(block)
                z.flush()
            except OSError:
                raise db.DienstFehler(T("zipalben", "temp_voll")) from None
            finally:
                try:
                    z.close()
                except OSError:                      # voller Datenträger: ist oben schon gemeldet
                    pass
        return True

    def _in_paketen(self, fotos, ganz):
        """Album-Fotos ({ID: Foto}) paketweise als Dateien bereitstellen: ExifTool liest keine ZIP-Dateien. Liefert je Paket
        {Pfad: ID}; danach wird das Paket wieder gelöscht - im Temp-Ordner liegt nie mehr als PAKET_DATEIEN Fotos bzw.
        PAKET_BYTES. ganz=False: bei JPEG genügt der Anfang (dort steht die Aufnahmezeit)."""
        try:
            tmp = tempfile.mkdtemp(prefix="fotiqueta_albums_")
        except OSError:
            raise db.DienstFehler(T("zipalben", "temp_voll")) from None
        try:
            paket, groesse, nr = {}, 0, 0
            for schl, d in fotos.items():
                nr += 1
                if d.in_zip or not os.path.isfile(d.pfad):
                    ziel = os.path.join(tmp, f"{nr}{os.path.splitext(d.name)[1]}")
                    teil = None if ganz or not d.name.lower().endswith(JPEG) else ANFANG
                    if not self._kopie(d, ziel, teil):
                        continue
                    groesse += min(d.groesse, teil or d.groesse)
                else:
                    ziel = d.pfad                    # Album als Ordner: die Datei selbst lesen
                paket[ziel] = schl
                if len(paket) >= PAKET_DATEIEN or groesse >= PAKET_BYTES:
                    yield paket
                    for p in paket:
                        if p.startswith(tmp):
                            os.remove(p)
                    paket, groesse = {}, 0
            if paket:
                yield paket
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
            self.schliessen()

    def _album_zeiten(self, offen, weiter=lambda i, n: None):
        """{ID: (Aufnahmezeit, Sekundenbruchteil, Modell)} für diese Album-Fotos ({ID: Foto})"""
        erg, fertig = {}, 0
        for paket in self._in_paketen(offen, False):
            for p, z in _exif(list(paket), self._stopp).items():
                erg[paket[p]] = z
            fertig += len(paket)
            weiter(fertig, len(offen))
        return erg

    def _album_hashes(self, fotos, weiter=lambda i, n: None):
        """{ID: Prüfsumme des Bildinhalts} für diese Album-Fotos ({ID: Foto})"""
        erg, fertig = {}, 0
        for paket in self._in_paketen(fotos, True):
            for p, h in _bildhash(list(paket), self._stopp).items():
                erg[paket[p]] = h
            fertig += len(paket)
            weiter(fertig, len(fotos))
        return erg

    def _finden(self, fotos, online, auswahl, weiter):
        """Wie Takeout. Danach, nur für Album-Fotos, die so nicht gefunden wurden: Fotos am PC, deren Name die Aufnahmezeit
        eines solchen Album-Fotos enthält, über EXIF-Aufnahmezeit und Kameramodell (von Fotiqueta umbenannt und getaggt).
        Ein Treffer gilt, wenn der Bildinhalt gleich ist; ohne Bildvergleich (Dateiart ohne Prüfsumme) nur, wenn er in
        beiden Richtungen eindeutig ist und die Sekundenbruchteile übereinstimmen. Hat ein Album-Foto am PC nur Nachbarn
        mit anderem Bild, die alle einem anderen Album-Foto gehören, fehlt es am PC und darf ausgepackt werden. Alles
        andere bleibt offen: weder zugeordnet noch ausgepackt (self.nicht_auspacken, self.hinweise_finden)."""
        fotos, online = list(fotos), set(online)
        erg = super()._finden(fotos, online, auswahl, weiter)
        self.hinweise_finden, self.nicht_auspacken = [], set()
        gefunden = {x.id for x in erg.values() if isinstance(x, db.Fundstelle)}
        offen = {}
        for d in self._dateien:
            if d.schluessel not in gefunden:
                offen.setdefault(d.schluessel, d)
        roh = [f for f in fotos if f not in online and not isinstance(erg.get(f), db.Fundstelle)
               and ZEIT_IM_NAMEN.search(os.path.basename(f))]
        if not offen or not roh:
            return erg
        je_stempel = {}
        for schl, (zeit, sub, modell) in self._album_zeiten(offen, weiter).items():
            je_stempel.setdefault(_stempel(zeit), []).append((schl, sub, modell))
        kandidaten = [f for f in roh if any(a + b in je_stempel for a, b in ZEIT_IM_NAMEN.findall(os.path.basename(f)))]
        je_album, je_foto, sicher = {}, {}, set()    # ID -> passende Fotos am PC und umgekehrt; sicher: gleiche Bruchteile
        for f, (zeit, sub, modell) in (_exif(kandidaten, self._stopp) if kandidaten else {}).items():
            for schl, s2, m2 in je_stempel.get(_stempel(zeit), ()):
                if (not sub or not s2 or sub == s2) and (not modell or not m2 or modell == m2):
                    je_album.setdefault(schl, []).append(f)
                    je_foto.setdefault(f, []).append(schl)
                    if sub and sub == s2:
                        sicher.add((schl, f))
        neu = {}                                     # Foto am PC -> ID

        def eindeutig(schl):
            fs = je_album[schl]
            return len(fs) == 1 and len(je_foto[fs[0]]) == 1
        for schl, fs in je_album.items():            # schnell und sicher: eindeutig mit gleichen Sekundenbruchteilen
            if eindeutig(schl) and (schl, fs[0]) in sicher:
                neu[fs[0]] = schl
        rest = [schl for schl in je_album if schl not in neu.values()]
        if rest:                                     # sonst entscheidet der Bildinhalt
            album_hash = self._album_hashes({schl: offen[schl] for schl in rest}, weiter)
            pc_hash = _bildhash(sorted({f for schl in rest for f in je_album[schl] if f not in neu}), self._stopp)
            ohne = []
            for schl in rest:
                h, passend = album_hash.get(schl), je_album[schl]
                gleich = [f for f in passend if h and pc_hash.get(f) == h]
                if len(gleich) == 1 and gleich[0] not in neu:
                    neu[gleich[0]] = schl
                else:
                    ohne.append((schl, h, gleich))
            for schl, h, gleich in ohne:
                passend = je_album[schl]
                if h and not gleich and all(f in pc_hash and f in neu for f in passend):
                    continue                         # alle Nachbarn gehören anderen Album-Fotos: Dieses fehlt am PC
                self.nicht_auspacken.add(schl)
            if self.nicht_auspacken:
                self.hinweise_finden.append(T("zipalben", "mehrdeutig", anzahl=len(self.nicht_auspacken)))
        for f, schl in neu.items():
            erg[f] = db.Fundstelle(schl)
        return erg

    def _speicher_datei(self):
        if self._speicher:
            return self._speicher
        import merker
        return os.path.join(os.path.dirname(merker.DATEI), "zipalben_zuordnungen.json")
