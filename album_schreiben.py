"""Nextcloud-Alben: Album-Tags in Fotos schreiben - Felder und ExifTool-Aufruf wie Fotiqueta (ft_alben.alben_listen,
ft_tageditor.editor_args, ft_exiftool.schreibe_mit_exiftool, Stand 17.12.2026). Es wird nur hinzugefügt.

Das Sichern davor ist Sache des Aufrufers (sicherung.Lauf)."""
import codecs
import json
import os
import re
import unicodedata
from datetime import datetime

import album_tags as at
import sicherung as si
import sprache

T = sprache.bereich("technik")

ENDUNGEN = (".jpg", ".jpeg", ".png", ".webp")        # nur diese kann Fotiqueta zurücknehmen
OHNE_IPTC = (".webp",)
ZEITLIMIT = 180


def zweig_neu():
    """Zweig neuer Album-Tags in der Sprache des Programms: „Album“ bzw. „Álbum“ (wie Fotiqueta; erkannt werden beide)"""
    z = sprache.eintrag("allgemein", "album_zweig")
    return z if isinstance(z, str) and z.lower() in at.ZWEIGE else "Album"
# (ExifTool-Name, Schlüssel im JSON, Trenner, auch neu anlegen?)
PFAD_FELDER = (("XMP:TagsList", "TagsList", "/", True), ("XMP-lr:HierarchicalSubject", "HierarchicalSubject", "|", True),
               ("XMP-microsoft:LastKeywordXMP", "LastKeywordXMP", "/", False),
               ("XMP-mediapro:CatalogSets", "CatalogSets", "|", False))
LESEFELDER = ["-charset", "iptc=Latin", "-XMP:Subject", "-IPTC:all", "-XMP:TagsList", "-XMP-lr:HierarchicalSubject",
              "-XMP-microsoft:LastKeywordXMP", "-XMP-mediapro:CatalogSets"]
SCHLUESSEL = ("Subject", "Keywords", "TagsList", "HierarchicalSubject", "LastKeywordXMP", "CatalogSets")


class SchreibFehler(Exception):
    """Dieses Foto wurde nicht geschrieben."""


def eine_zeile(text):
    """In der Argumentdatei ist jede Zeile ein eigenes Argument - Zeilenumbrüche in einem Tag werden zu Leerzeichen."""
    return re.sub(r"[ \t]*[\r\n]+[ \t]*", " ", text)


def _liste(wert):
    werte = wert if isinstance(wert, list) else [] if wert in (None, "") else [wert]
    return [str(w).strip() for w in werte if str(w).strip()]


def _als_utf8(text):
    """IPTC-Text, den ExifTool als Latin gelesen hat, aus denselben Bytes als UTF-8; None, wenn er wirklich Latin ist. Ein am Ende
    abgeschnittenes Zeichen fällt weg (IPTC kürzt nach Bytes). „Café“ in Latin sieht auch wie abgeschnitten aus, enthält sonst
    aber kein UTF-8-Zeichen."""
    try:
        roh = b"".join(z.encode("latin-1") if ord(z) < 256 else z.encode("cp1252") for z in text)
        t = codecs.getincrementaldecoder("utf-8")().decode(roh)
    except UnicodeError:
        return None
    return None if t.isascii() and not text.isascii() else t


def _iptc(d):
    """(Schlagwörter, [Felder in Latin], {gemischte Felder: Werte}). IPTC ohne Angabe des Zeichensatzes ist UTF-8 oder Latin, auch
    beides im selben Foto (verschiedene Programme) - deshalb je Text entscheiden (Hinweis aus Fotiqueta, Schritt 568). ExifTool
    nimmt Latin an. Beim Schreiben kommt die Angabe „UTF8“ dazu: Latin-Texte müssen dann umgeschrieben werden, sonst wäre aus
    „Grüße“ „Gr?ße“ geworden. Und UTF-8 darf nicht als „GrÃ¼ÃŸe“ in den Schlagwörtern landen."""
    if d.get("CodedCharacterSet") == "UTF8":
        return _liste(d.get("Keywords")), [], {}
    latin, gemischt, woerter = [], {}, []
    for k, w in d.items():
        if k == "SourceFile" or k != "Keywords" and k in SCHLUESSEL:
            continue
        # nicht _liste: strip() nähme „à“ das zweite Byte weg (0xA0 = Leerzeichen)
        texte = [str(t) for t in (w if isinstance(w, list) else [w])]
        gelesen = [_als_utf8(t) for t in texte]
        if k == "Keywords":
            woerter = _liste([t if g is None else g for t, g in zip(texte, gelesen)])
        if None in gelesen:
            if any(g is not None and not g.isascii() for g in gelesen):
                gemischt[k] = _liste([t if g is None else g for t, g in zip(texte, gelesen)])
            else:
                latin.append(k)
    return woerter, latin, gemischt


def lesen(fotos, stopp=lambda: False):
    """-> {Foto: {Schlüssel: [Texte], „iptc_alt“: siehe _iptc}}. JSONQ: Tags wie „24.10“ bleiben Text und werden nicht zur Zahl 24.1."""
    erg = {}
    for i in range(0, len(fotos), at.PAKET):
        paket = fotos[i:i + at.PAKET]
        aus, _ = at._exiftool(["-j", "-api", "StructFormat=JSONQ", *LESEFELDER, *paket], stopp)
        try:
            daten = json.loads(aus, parse_float=str, parse_int=str) if aus.strip() else []    # „24.10“ bleibt Text, auch mit älterem ExifTool
        except ValueError:
            raise at.TagFehler(T("exiftool", "unvollstaendig")) from None
        je = {os.path.normcase(os.path.normpath(d.get("SourceFile", ""))): d for d in daten}
        for f in paket:
            d = je.get(os.path.normcase(os.path.normpath(f)))
            if d is not None:
                woerter, *alt = _iptc(d)
                erg[f] = {**{s: _liste(d.get(s)) for s in SCHLUESSEL}, "Keywords": woerter, "iptc_alt": alt}
    return erg


def name_sauber(name):
    """„/“, „|“ und „›“ trennen Ebenen und dürfen nicht im Namen stehen."""
    name = unicodedata.normalize("NFC", name)
    for z in "/|›\\":
        name = name.replace(z, "-")
    return " ".join(name.split())


def passt(schluessel, name):
    """Steht dieser Album-Tag für das Nextcloud-Album „name“? Kurzer Name (letzte Ebene) oder langer („Karin - Urlaub“)."""
    ebenen, name = schluessel.split("/"), unicodedata.normalize("NFC", name)
    return name.lower() in (ebenen[-1].lower(), " - ".join(ebenen).lower())


def _kurz(text, grenze=64):
    roh = text.encode("utf-8")
    return text if len(roh) <= grenze else roh[:grenze].decode("utf-8", "ignore").rstrip(" ,;-")


def _vereint(*listen):
    erg = {}
    for liste in listen:
        for t in liste:
            erg.setdefault(t.lower(), t)
    return list(erg.values())


def schluessel_normal(eltern, name):
    """Schlüssel eines Albums wie in Fotiqueta: Ein Unteralbum trägt den Namen des Oberalbums („Venezuela“ + „2019“ ->
    „Venezuela/Venezuela 2019“), damit auch das Schlagwort allein eindeutig ist."""
    voll = []
    for t in [*eltern, name]:
        voll.append(f"{voll[-1]} {t}" if voll and voll[-1].lower() not in t.lower() else t)
    return "/".join(voll)


def plan(meta, schluessel, pfad, weg=()):
    """Neue Feldinhalte, wenn die Alben (Schlüssel „Venezuela/Venezuela 2019“) dazukommen und „weg“ (genau diese Schlüssel)
    herausfallen. {} = nichts zu tun.
    Fehlt TagsList oder HierarchicalSubject, kommen auch die vorhandenen Schlagwörter hinein: digiKam liest zuerst die
    TagsList, sonst fehlten dort die übrigen Tags."""
    vorhanden = at.alben_von(meta)
    da = {k.lower() for k in vorhanden}
    neu = [k for k in dict.fromkeys(schluessel) if k.lower() not in da]
    dazu = {k.lower() for k in schluessel}
    raus = {k.lower() for k in weg if k.lower() in da and k.lower() not in dazu}
    if not neu and not raus:
        return {}
    erg = {}
    # Schlagwörter: auch IPTC-Keywords behalten, die (noch) nicht in Subject stehen
    subject, keywords = meta["Subject"], meta["Keywords"]
    gekuerzt = {_kurz(t).lower() for t in subject}
    basis = _vereint(subject, [k for k in keywords if k.lower() not in gekuerzt])
    # Schlagwörter entfernter Alben nur herausnehmen, wenn kein verbleibendes Album und kein anderer Zweig sie trägt
    bleiben = {e.lower() for k in [*(v for v in vorhanden if v.lower() not in raus), *neu] for e in k.split("/")}
    andere = {p.split(tr)[-1].strip().lower() for _f, schl, tr, _i in PFAD_FELDER for p in meta[schl] if _album(p, tr) is None}
    weg_namen = {e.lower() for k in vorhanden if k.lower() in raus for e in k.split("/")} - bleiben - andere
    alle = _vereint([t for t in basis if t.lower() not in weg_namen], [e for k in neu for e in k.split("/")])
    if alle != subject:
        erg["XMP:Subject"] = alle
        iptc = _vereint([_kurz(t) for t in alle])
        if iptc != keywords and not pfad.lower().endswith(OHNE_IPTC):
            erg["IPTC:Keywords"] = iptc
    album_namen = {e.lower() for k in vorhanden for e in k.split("/")}
    for feld, schl, tr, immer in PFAD_FELDER:
        alt = meta[schl]
        if not alt and (not immer or not neu):
            continue
        liste = [p for p in alt if _album(p, tr) not in raus] if alt else [t for t in basis if t.lower() not in album_namen]
        zweig = next((p.split(tr)[0].strip() for p in alt if len(p.split(tr)) > 1 and p.split(tr)[0].strip().lower() in at.ZWEIGE),
                     zweig_neu())
        schon = {p.lower() for p in liste}
        liste += [p for p in (tr.join([zweig, *k.split("/")]) for k in neu) if p.lower() not in schon]
        if liste != alt:
            erg[feld] = liste
    return erg


def _album(pfad, trenner):
    """Schlüssel (klein) eines Pfads unter dem Zweig „Album“, sonst None"""
    k = at.alben_von({"TagsList": [pfad.replace(trenner, "/")]}) if trenner in pfad else []
    return k[0].lower() if k else None


def im_abgleich(pfad):
    """Liegt das Foto in einem Ordner des Nextcloud-Clients (Journal „.sync_*.db“ in einem Ordner darüber)?"""
    o = os.path.dirname(os.path.abspath(pfad))
    while True:
        try:
            if any(n.lower().startswith((".sync_", "._sync_")) and n.lower().endswith(".db") for n in os.listdir(o)):
                return True
        except OSError:
            pass
        if os.path.dirname(o) == o:
            return False
        o = os.path.dirname(o)


def schreiben(pfad, felder, iptc_alt=((), {})):
    """Schreibt die geplanten Felder; iptc_alt: alte IPTC-Texte, die dabei in UTF-8 umgeschrieben werden (siehe _iptc). Das Dateidatum bleibt (-P). Nur wenn auch die Größe gleich bliebe, rückt es um eine
    Sekunde, sonst lüde der Nextcloud-Client die Änderung nicht hoch, wie in Fotiqueta."""
    lp = si.lang_pfad(pfad)
    vorher = os.stat(lp).st_size
    latin = [k for k in iptc_alt[0] if "IPTC:" + k not in felder]
    felder = {**{"IPTC:" + k: werte for k, werte in iptc_alt[1].items()}, **felder}
    args = ["-P", "-m", "-charset", "iptc=" + ("Latin" if latin else "UTF8")]
    if latin:                                        # aus dem Foto selbst übernehmen: Zeilenumbrüche bleiben
        args += ["-tagsfromfile", "@", *("-IPTC:" + k for k in latin)]
    args += ["-codedcharacterset=utf8", "-overwrite_original"]
    for feld, werte in felder.items():
        args += [f"-{feld}="] + [f"-{feld}={eine_zeile(w)}" for w in werte]
    args += [f"-XMP:MetadataDate={datetime.now().strftime('%Y:%m:%d %H:%M:%S')}", pfad]
    try:
        aus, fehler = at._exiftool(args, lambda: False, ZEITLIMIT)
    except at.TagFehler as e:
        si._weg(lp + "_exiftool_tmp")                # halbe Zwischendatei sperrte sonst jeden weiteren Versuch
        raise SchreibFehler(str(e)) from None
    if "1 image files updated" not in aus + fehler:
        zeile = next((z.strip() for z in (fehler + "\n" + aus).splitlines() if z.strip().lower().startswith("error")), "")
        raise SchreibFehler(T("exiftool", "schreiben_grund", zeile=zeile.split(" - ")[0][:150]) if zeile else T("exiftool", "schreiben"))
    st = os.stat(lp)
    if st.st_size == vorher and im_abgleich(pfad):
        sek, rest = divmod(st.st_mtime_ns, 10 ** 9)
        os.utime(lp, ns=(st.st_atime_ns, (sek + (1 if sek % 2 == 0 else -1)) * 10 ** 9 + rest))
