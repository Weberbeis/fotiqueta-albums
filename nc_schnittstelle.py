"""Nextcloud-Alben: Verbindung zur Nextcloud (WebDAV), ohne Oberfläche.

Sicherheitsregeln - hier an EINER Stelle erzwungen, in Nextcloud._anfrage():
- nur lesen (GET, PROPFIND), Album anlegen (MKCOL), verknüpfen (COPY) und ein Album umbenennen (MOVE). Kein DELETE, PUT,
  PROPPATCH.
- MKCOL, das Ziel von COPY und beide Seiten von MOVE müssen unter /photos/<uid>/albums/ liegen, sonst wird NICHTS gesendet. MOVE
  geht nur von Album zu Album und überschreibt nie (Overwrite: F) - Dateien lassen sich damit nicht verschieben.
- nur https, Umleitungen werden nicht befolgt. Das App-Passwort bleibt im Arbeitsspeicher.
- Anmeldung im Browser (Login Flow v2 von Nextcloud, anmeldung_beginnen/anmeldung_abfragen): zwei POST ohne Anmeldedaten,
  nur an „<Server>/index.php/login/v2“ und an die Abfrage-Adresse, die Nextcloud dort nennt - und nur, wenn diese und die
  Seite für den Browser auf demselben Server liegen (https, gleicher Rechner, gleicher Port). Das Programm sieht dabei weder
  das Nextcloud-Passwort noch den zweiten Faktor; es erhält ein eigenes App-Passwort.
Nur Python-Standardbibliothek."""
import base64
import json
import os
import re
import socket
import ssl
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import http.client
import xml.etree.ElementTree as ET
import xml.parsers.expat

import aktualisierung
import dienst_basis as db
import sicherung as si
import sprache

T = sprache.bereich("technik")

ERLAUBT = ("GET", "PROPFIND", "MKCOL", "COPY", "MOVE")
DAV = "/remote.php/dav"
NS_D, NS_OC = "{DAV:}", "{http://owncloud.org/ns}"
ZEITLIMIT = 60                                       # Sekunden je Anfrage
ZEITLIMIT_LISTE = 300                                # Inhalt eines Ordners oder Albums mit vielen Fotos
# So viel Antwort wird höchstens gelesen (externe Prüfung 23.12.2026): Ein falsch eingestellter oder fremder Server kann
# das Programm sonst mit einer endlosen Antwort den Speicher füllen lassen. 64 MB reichen für etwa 90.000 Fotos in EINEM
# Ordner; gelesen wird je Ordner und je Album einzeln.
ANTWORT_HOECHSTENS = 64 * 1024 ** 2
ANMELDE_HOECHSTENS = 1024 ** 2                       # Antworten der Anmeldung im Browser sind wenige hundert Zeichen
ANMELDE_PFAD = "/index.php/login/v2"                 # Login Flow v2: Anmeldung im Browser beginnen
ANMELDE_DAUER = 20 * 60                              # so lange nimmt Nextcloud die Bestätigung an
ANMELDE_PAUSE = 2                                    # Sekunden zwischen zwei Abfragen
ANMELDE_AUSSETZER = 90                               # Sekunden: so lange darf die Verbindung beim Warten ausfallen (WLAN weg)
ANMELDE_ZEITLIMIT = 10                               # Sekunden je Abfrage - länger warten „Stoppen“ und Schließen nie

FRAGE_DATEI = (b'<?xml version="1.0" encoding="utf-8"?><d:propfind xmlns:d="DAV:" xmlns:oc="http://owncloud.org/ns">'
               b'<d:prop><oc:fileid/><oc:size/><d:getcontentlength/><oc:owner-id/><d:resourcetype/></d:prop></d:propfind>')
FRAGE_NAMEN = (b'<?xml version="1.0" encoding="utf-8"?><d:propfind xmlns:d="DAV:">'
               b'<d:prop><d:resourcetype/></d:prop></d:propfind>')


class NcFehler(db.DienstFehler):
    """Fehler von Nextcloud mit einer Meldung, die der Nutzer versteht. status = HTTP-Nummer oder None (keine Antwort)."""


Verboten = db.Verboten


class _KeineUmleitung(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_a, **_k):
        return None                                  # -> HTTPError 30x, das Passwort geht nirgendwo anders hin


def _ascii_host(host):
    """„wolke.müller.de“ -> „wolke.xn--mller-kva.de“, so wie es auch der Browser macht. Vorher ging die Anmeldung im Browser
    bei solchen Adressen nicht, und in der Kopfzeile „Destination“ standen Umlaute (Prüfung 31.12.2026)."""
    if host.isascii():
        return host
    teile = re.split(r"[.\u3002]", unicodedata.normalize("NFKC", host).lower())
    return ".".join(t if t.isascii() else "xn--" + t.encode("punycode").decode("ascii") for t in teile)


def server_adresse(text):
    """Eingabe des Nutzers -> „https://server[/unterordner]“. Reste aus der Adresszeile werden abgeschnitten."""
    text = (text or "").strip()
    if not text:
        raise NcFehler(T("nc", "adresse_fehlt"))
    if "://" not in text:
        text = "https://" + text
    try:
        teile = urllib.parse.urlsplit(text)
        host, port = teile.hostname, teile.port
    except ValueError:
        raise NcFehler(T("nc", "adresse_ungueltig")) from None
    if teile.scheme.lower() != "https":
        raise NcFehler(T("nc", "nur_https"))
    if not host or teile.username or teile.password or re.search(r"\s", teile.netloc):
        raise NcFehler(T("nc", "adresse_ungueltig"))
    pfad = re.split(r"/(?:index\.php|apps|remote\.php|login|settings|s|f)(?:/|$)", teile.path + "/")[0].rstrip("/")
    host = _ascii_host(host)
    if ":" in host:                                  # IPv6: „https://[::1]“, ohne Klammern wäre es keine Adresse
        host = f"[{host}]"
    return "https://" + host + (f":{port}" if port and port != 443 else "") + pfad


def kodiert(*teile):
    """Pfadteile für die Adresse kodieren („+“ -> %2B, Leerzeichen -> %20, Umlaute als UTF-8)."""
    for t in teile:
        if not t or t in (".", "..") or "/" in t or "\\" in t or any(ord(z) < 32 for z in t):
            raise Verboten(f"Ungültiger Name: {t!r}")
    return "/".join(urllib.parse.quote(unicodedata.normalize("NFC", t), safe="") for t in teile)


def kodiert_album(name):
    """VORHANDENE Alben genau so ansprechen, wie sie heißen: Vom Mac oder iPhone kommt „ü“ auch zerlegt (u + Punkte).
    Für neue Namen gilt weiter kodiert()."""
    if not name or name in (".", "..") or "/" in name:
        raise Verboten(f"Ungültiger Albumname: {name!r}")
    return urllib.parse.quote(name, safe="")


def _meldung(status):
    if status in (401, 403, 404, 423, 429, 503):
        return T("nc", str(status))
    return T("nc", "umleitung" if 300 <= status < 400 else "unerwartet", status=str(status))


def _senden(oeffner, anfrage, zeitlimit, hoechstens=None):
    """Anfrage senden -> (Status, Inhalt). Jeder Fehler wird zu einem NcFehler mit einer Meldung, die der Nutzer versteht."""
    grenze = hoechstens or ANTWORT_HOECHSTENS
    try:
        with oeffner.open(anfrage, timeout=zeitlimit) as a:
            status, roh = a.status, a.read(grenze + 1)       # nie mehr als die Grenze in den Speicher
            # read(n) meldet - anders als read() - nicht, wenn die Verbindung mitten in der Antwort endet (Durchsicht
            # 23.12.2026): Die halbe Antwort galt als ganze und wurde als „nicht lesbar“ / „keine Nextcloud“ gemeldet.
            laenge = a.headers.get("Content-Length") or ""
            if laenge.isdigit() and len(roh) < min(int(laenge), grenze + 1):
                raise http.client.IncompleteRead(roh, int(laenge) - len(roh))
    except urllib.error.HTTPError as e:
        status = e.code
        e.close()
        raise NcFehler(_meldung(status), status) from None
    except (TimeoutError, socket.timeout):
        raise NcFehler(T("nc", "zeit")) from None
    except urllib.error.URLError as e:
        g = e.reason
        if isinstance(g, ssl.SSLCertVerificationError):
            text = T("nc", "zertifikat")
        elif isinstance(g, socket.gaierror):
            text = T("nc", "nicht_gefunden")
        elif isinstance(g, (TimeoutError, socket.timeout)):
            text = T("nc", "zeit")
        else:
            text = T("nc", "keine_verbindung", art=type(g).__name__)
        raise NcFehler(text) from None
    except (OSError, ValueError) as e:
        raise NcFehler(T("nc", "unterbrochen", art=type(e).__name__)) from None
    except Exception as e:                           # z. B. http.client.HTTPException
        raise NcFehler(T("nc", "verbindungsfehler", art=type(e).__name__)) from None
    if len(roh) > grenze:
        raise NcFehler(T("nc", "zu_gross", mb=max(1, grenze // 1024 ** 2)), status)
    return status, roh


def _ohne_dtd(roh):
    """Antworten von WebDAV haben nie eine DTD. Eine Antwort mit DTD (eigene Entities - bekannt für „Billion Laughs“ und
    das Einbinden fremder Dateien) wird gar nicht erst gelesen (externe Prüfung 23.12.2026). Eine DTD stünde vor dem
    ersten Element; weiter liest diese Vorprüfung nicht, sie kostet auch bei großen Antworten keine Zeit."""
    class ErstesElement(Exception):
        pass

    def dtd(*_):
        raise NcFehler(T("nc", "unlesbar"))

    def element(*_):
        raise ErstesElement
    p = xml.parsers.expat.ParserCreate()
    p.StartDoctypeDeclHandler, p.StartElementHandler = dtd, element
    try:
        p.Parse(roh, True)
    except ErstesElement:
        pass
    except xml.parsers.expat.ExpatError:
        raise NcFehler(T("nc", "unlesbar")) from None


# ---- Anmeldung im Browser (Login Flow v2) ------------------------------------------------------------------------------
def _ort(adresse):
    """(Rechner, Port) einer https-Adresse, sonst None"""
    try:
        t = urllib.parse.urlsplit(adresse)
        return (t.hostname.lower(), t.port or 443) if t.scheme.lower() == "https" and t.hostname and not t.username else None
    except (ValueError, AttributeError):
        return None


def _geraet():
    """Name, unter dem Nextcloud das App-Passwort führt (Einstellungen › Sicherheit): „Fotiqueta Albums (PC-Name)“"""
    pc = re.sub(r"[^A-Za-z0-9._-]", "", socket.gethostname() or "")[:40]
    return "Fotiqueta Albums" + (f" ({pc})" if pc else "")


def _anmelde_adresse(adresse, basis, ende):
    """Adresse, die Nextcloud für die Anmeldung nennt: nur am eingetragenen Server und nur genau in der Form
    „<Server>[/index.php]/login/v2/<ende>“ - ohne Benutzerangabe, Leer- und Steuerzeichen, „\\“, „..“, Abfrage oder Anker.
    -> die Adresse, aus dem eingetragenen Server neu zusammengesetzt, oder None. So bekommt der Browser nichts Ungeprüftes
    (Durchsicht 23.12.2026: „HTTPS://…“, ein Leerzeichen davor oder „/../“ wurden angenommen)."""
    if not isinstance(adresse, str) or not adresse.startswith("https://") or not adresse.isascii() \
            or re.search(r"[\x00-\x20\x7f\\?#@]", adresse):
        return None
    try:
        pfad, unter = urllib.parse.urlsplit(adresse).path, urllib.parse.urlsplit(basis).path
    except ValueError:
        return None
    if _ort(adresse) is None or _ort(adresse) != _ort(basis) or not pfad.startswith(unter + "/"):
        return None
    rest = pfad[len(unter):]
    return basis + rest if re.fullmatch(r"(/index\.php)?/login/v2/" + ende, rest) else None


def _anmelde_post(basis, adresse, daten=None, zeitlimit=ZEITLIMIT):
    """Die zweite Stelle, die etwas sendet - ohne Anmeldedaten und nur für die Anmeldung im Browser."""
    if _ort(adresse) is None or _ort(adresse) != _ort(basis):
        raise Verboten("Anmeldung nur am eingetragenen Server")
    if not (adresse == basis + ANMELDE_PFAD and daten is None
            or adresse == _anmelde_adresse(adresse, basis, "poll") and daten is not None):
        raise Verboten("POST nur für die Anmeldung im Browser")
    kopf = {"User-Agent": _geraet(), "Accept": "application/json", "OCS-APIRequest": "true"}
    if daten is not None:
        kopf["Content-Type"] = "application/x-www-form-urlencoded"
    anfrage = urllib.request.Request(adresse, data=daten if daten is not None else b"", headers=kopf, method="POST")
    status, roh = _senden(urllib.request.build_opener(_KeineUmleitung()), anfrage, zeitlimit, ANMELDE_HOECHSTENS)
    try:
        antwort = json.loads(roh.decode("utf-8"))
    except ValueError:
        antwort = None
    if not isinstance(antwort, dict):
        raise NcFehler(T("nc", "anmeldung_nicht"), status)
    return antwort


def anmeldung_beginnen(server):
    """Anmeldung im Browser anstoßen. -> {"basis", "login" (Seite für den Browser), "endpunkt", "token"}
    Nextcloud muss beide Adressen auf demselben Server nennen wie eingetragen - sonst wird nichts geöffnet und nichts
    abgefragt (falsch eingestellter Server hinter einem Proxy, oder jemand lenkt um)."""
    basis = server_adresse(server)
    try:
        a = _anmelde_post(basis, basis + ANMELDE_PFAD)
    except NcFehler as e:
        if e.status in (404, 405):                   # keine Nextcloud oder eine sehr alte ohne diese Anmeldung
            raise NcFehler(T("nc", "anmeldung_nicht"), e.status) from None
        raise
    abfrage = a.get("poll") if isinstance(a.get("poll"), dict) else {}
    login, endpunkt, token = a.get("login"), abfrage.get("endpoint"), abfrage.get("token")
    if not all(isinstance(x, str) and x for x in (login, endpunkt, token)):
        raise NcFehler(T("nc", "anmeldung_nicht"))
    login, endpunkt = _anmelde_adresse(login, basis, "flow/[A-Za-z0-9_-]+"), _anmelde_adresse(endpunkt, basis, "poll")
    if not login or not endpunkt:
        raise NcFehler(T("nc", "anmeldung_adresse"))
    return {"basis": basis, "login": login, "endpunkt": endpunkt, "token": token}


def anmeldung_abfragen(anmeldung, zeitlimit=ANMELDE_ZEITLIMIT):
    """Hat der Nutzer im Browser bestätigt? -> None (noch nicht) oder (Server, Benutzername, App-Passwort).
    Nextcloud gibt das App-Passwort nur ein einziges Mal heraus. Der Server ist immer der eingetragene: Über ihn lief die
    Anmeldung nachweislich; die Adresse, die Nextcloud selbst nennt, kann bei falscher Einstellung einen anderen Pfad haben."""
    try:
        a = _anmelde_post(anmeldung["basis"], anmeldung["endpunkt"],
                          urllib.parse.urlencode({"token": anmeldung["token"]}).encode("ascii"), zeitlimit)
    except NcFehler as e:
        if e.status == 404:                          # noch nicht bestätigt
            return None
        raise
    benutzer, passwort = a.get("loginName"), a.get("appPassword")
    if not all(isinstance(x, str) and x.strip() for x in (benutzer, passwort)):
        raise NcFehler(T("nc", "anmeldung_nicht"))
    return anmeldung["basis"], benutzer.strip(), passwort.strip()


def im_browser_anmelden(server, oeffnen, stopp=lambda: False, pause=None, dauer=None, aussetzer=None):
    """Ganzer Ablauf: beginnen, Seite im Browser öffnen (oeffnen(adresse)), abfragen, bis der Nutzer bestätigt hat.
    -> (Server, Benutzername, App-Passwort) oder None, wenn gestoppt wurde.
    Fällt die Verbindung beim Warten aus, wird bis zu „aussetzer“ Sekunden weiter gefragt (nach jedem Fehler seltener) -
    die Anmeldung im Browser soll an einem kurzen WLAN-Ausfall nicht scheitern."""
    pause, dauer = pause or ANMELDE_PAUSE, dauer or ANMELDE_DAUER
    aussetzer = ANMELDE_AUSSETZER if aussetzer is None else aussetzer
    anmeldung = anmeldung_beginnen(server)
    oeffnen(anmeldung["login"])
    ende, ausfall_seit, in_folge = time.monotonic() + dauer, None, 0
    while time.monotonic() < ende:
        naechste = time.monotonic() + min(pause * 2 ** in_folge, max(pause, 15))
        while time.monotonic() < naechste:           # in kleinen Schritten warten: „Stoppen“ wirkt sofort
            if stopp():
                return None
            time.sleep(0.05)
        try:
            erg = anmeldung_abfragen(anmeldung, ANMELDE_ZEITLIMIT)
        except NcFehler as e:                        # kurzer Aussetzer der Verbindung: die Anmeldung im Browser nicht verlieren
            jetzt = time.monotonic()
            ausfall_seit, in_folge = jetzt if ausfall_seit is None else ausfall_seit, in_folge + 1
            if e.status not in (None, 429, 502, 503, 504) or jetzt - ausfall_seit > aussetzer:
                raise
            continue
        ausfall_seit, in_folge = None, 0
        if erg:
            return erg
    raise NcFehler(T("nc", "anmeldung_zeit", minuten=round(dauer / 60)))


class Nextcloud:
    art, name = "nextcloud", "Nextcloud"
    faehigkeiten = frozenset({"anlegen", "hinzufuegen", "umbenennen"})

    def __init__(self, server, benutzer, app_passwort, zeitlimit=ZEITLIMIT, konten=()):
        self.basis = server_adresse(server)
        benutzer, app_passwort = (benutzer or "").strip(), (app_passwort or "").strip()
        if not benutzer:
            raise NcFehler(T("nc", "benutzer_fehlt"))
        if not app_passwort:
            raise NcFehler(T("nc", "pw_fehlt"))
        self._kopf = "Basic " + base64.b64encode(f"{benutzer}:{app_passwort}".encode("utf-8")).decode("ascii")
        self._zeitlimit = zeitlimit
        self._oeffner = urllib.request.build_opener(_KeineUmleitung())
        self.uid = None
        self.konten = list(konten)                   # Konto des Nextcloud-Clients für den Bilderordner (konten_fuer)

    def konto(self):
        return f"{self.basis}\n{self.uid}"

    # ---- EINZIGE Stelle, die etwas sendet --------------------------------------------------------------------
    def _pruefe_regeln(self, methode, pfad, ziel):
        if methode not in ERLAUBT:
            raise Verboten(f"{methode} ist nicht erlaubt")
        if not self.basis.startswith("https://"):
            raise Verboten("nur https")
        if methode in ("MKCOL", "COPY", "MOVE"):
            if not self.uid:
                raise Verboten("Benutzerkennung fehlt")
            uid = kodiert(self.uid)
            name = r"(?!\.{1,2}(?:/|$))[^/?#]+"
            alben = re.escape(f"{DAV}/photos/{uid}/albums/")
            if methode == "MKCOL" and (ziel is not None or not re.fullmatch(alben + name, pfad)):
                raise Verboten("MKCOL nur für ein Album")
            if methode == "COPY" and not (re.fullmatch(alben + name + "/" + name, ziel or "")
                                          and pfad.startswith(f"{DAV}/files/{uid}/")):
                raise Verboten("COPY nur von einer eigenen Datei in ein Album")
            if methode == "MOVE" and not (re.fullmatch(alben + name, pfad) and re.fullmatch(alben + name, ziel or "") and pfad != ziel):
                raise Verboten("MOVE nur, um ein Album umzubenennen")
        elif ziel is not None:
            raise Verboten("Ziel nur bei COPY und MOVE")

    def _anfrage(self, methode, pfad, ziel=None, daten=None, kopf=None, zeitlimit=None):
        self._pruefe_regeln(methode, pfad, ziel)
        k = {"Authorization": self._kopf, "OCS-APIRequest": "true", "User-Agent": "Fotiqueta-Alben/" + aktualisierung.VERSION}
        k.update(kopf or {})
        if daten is not None:
            k["Content-Type"] = "application/xml; charset=utf-8"
        if methode in ("COPY", "MOVE"):
            k["Destination"] = self.basis + ziel
            k["Overwrite"] = "F"
        anfrage = urllib.request.Request(self.basis + pfad, data=daten, headers=k, method=methode)
        return _senden(self._oeffner, anfrage, zeitlimit or self._zeitlimit)

    def _propfind(self, pfad, tiefe, frage):
        """-> [(Pfad nach /remote.php/dav, dekodierte Teile, {Eigenschaft: Text}, ist_ordner)]"""
        status, roh = self._anfrage("PROPFIND", pfad, daten=frage, kopf={"Depth": str(tiefe)},
                                    zeitlimit=max(self._zeitlimit, ZEITLIMIT_LISTE) if tiefe else None)
        if status != 207:
            raise NcFehler(T("nc", "adresse_falsch", status=str(status)), status)
        _ohne_dtd(roh)
        try:
            wurzel = ET.fromstring(roh)
        except ET.ParseError:
            raise NcFehler(T("nc", "unlesbar")) from None
        erg = []
        for r in wurzel.iter(NS_D + "response"):
            href = urllib.parse.urlsplit(r.findtext(NS_D + "href") or "").path
            if DAV + "/" not in href:
                continue
            teile = [urllib.parse.unquote(t) for t in href.split(DAV + "/", 1)[1].strip("/").split("/")]
            werte, ordner = {}, False
            for ps in r.iter(NS_D + "propstat"):
                if " 200" not in (ps.findtext(NS_D + "status") or ""):
                    continue
                for p in ps.iterfind(NS_D + "prop/*"):
                    werte[p.tag] = p.text or ""
                    if p.tag == NS_D + "resourcetype" and p.find(NS_D + "collection") is not None:
                        ordner = True
            erg.append((teile, werte, ordner))
        return erg

    # ---- lesen -----------------------------------------------------------------------------------------------
    def _ocs(self, pfad):
        status, roh = self._anfrage("GET", pfad + "?format=json")
        try:
            return json.loads(roh.decode("utf-8"))["ocs"]["data"]
        except (ValueError, KeyError, TypeError):
            raise NcFehler(T("nc", "keine_nextcloud"), status) from None

    def anmelden(self):
        """Prüft die Anmeldung, merkt sich die Benutzerkennung. -> (Kennung, Nextcloud-Version)"""
        daten = self._ocs("/ocs/v2.php/cloud/user")
        uid = daten.get("id") if isinstance(daten, dict) else None
        if not uid or not isinstance(uid, str):
            raise NcFehler(T("nc", "keine_kennung"))
        kodiert(uid)
        self.uid = uid
        try:
            version = str(self._ocs("/ocs/v2.php/cloud/capabilities")["version"]["string"])
        except (NcFehler, KeyError, TypeError):
            version = "unbekannt"
        return uid, version

    def alben(self):
        """Namen aller eigenen Alben."""
        try:
            liste = self._propfind(f"{DAV}/photos/{kodiert(self.uid)}/albums/", 1, FRAGE_NAMEN)
        except NcFehler as e:
            if e.status == 404:
                raise NcFehler(T("nc", "keine_fotos_app"), 404) from None
            raise
        return [t[3] for t, _w, _o in liste if len(t) == 4]

    def album_ids(self, album):
        """Datei-IDs aller Fotos im Album."""
        return set(self.album_inhalt(album))

    def album_inhalt(self, album):
        """-> {Datei-ID: Dateiname}; Einträge heißen „<Datei-ID>-<Dateiname>“."""
        liste = self._propfind(f"{DAV}/photos/{kodiert(self.uid)}/albums/{kodiert_album(album)}", 1, FRAGE_NAMEN)
        inhalt = {}
        for t, _w, _o in liste:
            m = re.match(r"(\d+)-(.*)", t[4], re.S) if len(t) == 5 else None
            if m:
                inhalt[int(m.group(1))] = unicodedata.normalize("NFC", m.group(2))
        return inhalt

    def datei(self, teile):
        """Eine Datei in Nextcloud suchen. teile = Pfad ab dem Nextcloud-Hauptordner. -> dict oder None"""
        try:
            liste = self._propfind(f"{DAV}/files/{kodiert(self.uid, *teile)}", 0, FRAGE_DATEI)
        except NcFehler as e:
            if e.status == 404:
                return None
            raise
        if not liste or liste[0][2]:
            return None
        return self._dateiwerte(liste[0][1])

    def ordner(self, teile):
        """Alle Dateien eines Ordners (ohne Unterordner). -> {Name: wie datei()}; None, wenn es den Ordner nicht gibt"""
        try:
            liste = self._propfind(f"{DAV}/files/{kodiert(self.uid, *teile)}", 1, FRAGE_DATEI)
        except NcFehler as e:
            if e.status == 404:
                return None
            raise
        return {unicodedata.normalize("NFC", t[-1]): self._dateiwerte(w) for t, w, ordner in liste
                if not ordner and len(t) == 3 + len(teile)}

    def _dateiwerte(self, w):
        if not w.get(NS_OC + "fileid", "").isdigit():
            raise NcFehler(T("nc", "keine_id"))
        groesse = w.get(NS_D + "getcontentlength") or w.get(NS_OC + "size") or ""
        besitzer = w.get(NS_OC + "owner-id", "")
        return {"id": int(w[NS_OC + "fileid"]), "groesse": int(groesse) if groesse.isdigit() else None,
                "eigene": not besitzer or besitzer == self.uid}

    # ---- hinzufügen (sonst nichts) -----------------------------------------------------------------------------
    def album_anlegen(self, album):
        """-> True = neu angelegt, False = gab es schon"""
        try:
            self._anfrage("MKCOL", f"{DAV}/photos/{kodiert(self.uid)}/albums/{kodiert(album)}")
            return True
        except NcFehler as e:
            if e.status == 405:                      # „gibt es schon“
                return False
            raise

    def album_umbenennen(self, alt, neu):
        """Nur der Name ändert sich, die Fotos bleiben im Album. Gibt es den neuen Namen schon, passiert nichts (Fehler)."""
        basis = f"{DAV}/photos/{kodiert(self.uid)}/albums/"
        try:
            self._anfrage("MOVE", basis + kodiert_album(alt), ziel=basis + kodiert(neu))
        except NcFehler as e:
            if e.status in (409, 412):
                raise NcFehler(T("nc", "album_da"), e.status) from None
            raise

    def ins_album(self, teile, album):
        """Foto mit dem Album verknüpfen (keine Kopie). -> True = neu, False = war schon drin"""
        try:
            self._anfrage("COPY", f"{DAV}/files/{kodiert(self.uid, *teile)}",
                          ziel=f"{DAV}/photos/{kodiert(self.uid)}/albums/{kodiert_album(album)}/{kodiert(teile[-1])}")
            return True
        except NcFehler as e:
            if e.status == 409:
                return False
            raise


    # ---- Fotos am PC in Nextcloud finden ------------------------------------------------------------------------------
    def finden(self, fotos, online=(), auswahl=None, weiter=lambda i, n: None, aufrufen=lambda f: f()):
        """Fotos am PC in Nextcloud suchen: Ordner über den Client (konten), Name zuerst genau, sonst ohne Groß/klein,
        dazu die gleiche Größe. online = Platzhalter „nur online“ (Größe zählt nicht, Endung .nextcloud fällt weg).
        auswahl(name) = nur diese Fotos suchen; weiter(i, n) vor jedem Ordner; aufrufen(f) = f() mit Wiederholungen.
        -> {Foto: Fundstelle oder db.NOCH_NICHT}, je Ordner in sortierter Reihenfolge"""
        online = set(online)
        je_ordner = {}
        for f in fotos:
            if auswahl is None or auswahl(_name_am_pc(f, online)):
                je_ordner.setdefault(os.path.dirname(f), []).append(f)
        erg = {}
        for i, (o, liste) in enumerate(sorted(je_ordner.items()), 1):
            weiter(i, len(je_ordner))
            teile = pfad_in_nextcloud(os.path.join(o, "x"), self.konten)[:-1]
            dort = aufrufen(lambda: self.ordner(teile)) or {}
            klein = {n.lower(): n for n in dort}
            for f in liste:
                name = _dort_finden(_name_am_pc(f, online), dort, klein)
                if name is None or not (f in online or _gleich_gross(f, dort[name])):
                    erg[f] = db.NOCH_NICHT
                else:
                    erg[f] = db.Fundstelle(dort[name]["id"], dort[name]["eigene"], teile + [name])
        return erg


def _name_am_pc(foto, online):
    n = os.path.basename(foto)
    return n[:-10] if foto in online and n.lower().endswith(".nextcloud") else n


def _dort_finden(foto_name, dort, klein):
    """Name des Fotos in Nextcloud: zuerst ganz genau, sonst ohne Groß/klein. None = nicht da"""
    name = unicodedata.normalize("NFC", foto_name)
    return name if name in dort else klein.get(name.lower())


def _gleich_gross(foto, dort):
    """Gleich groß wie die Datei in Nextcloud? Sonst ist sie entweder noch nicht (in diesem Stand) hochgeladen, oder der
    Ordner am PC entspricht einem anderen Ordner in Nextcloud (Client ohne lesbare Einstellungen, siehe pfad_in_nextcloud) -
    dann lieber „noch nicht in Nextcloud“ als eine gleichnamige fremde Datei verknüpfen."""
    if dort.get("groesse") is None:
        return True
    try:
        return os.path.getsize(si.lang_pfad(foto)) == dort["groesse"]
    except OSError:
        return False


def ordner_pruefen(ordner, konten, server, benutzer):
    """-> passende Konten des Clients; None = der Ordner liegt in keinem Nextcloud-Ordner. NcFehler, wenn er zu einer
    anderen Nextcloud gehört."""
    konten = konten_fuer(konten, server, benutzer, ordner)
    return None if pfad_in_nextcloud(os.path.join(ordner, "x"), konten) is None else konten


# ---- Ordner am PC -> Ordner in Nextcloud ---------------------------------------------------------------------------
def _ini_text(wert):
    """Wert aus der Einstellungsdatei des Clients (Qt-Format: Anführungszeichen, \\xNNNN, \\\\)."""
    wert = wert.strip()
    if len(wert) >= 2 and wert[0] == wert[-1] == '"':
        wert = wert[1:-1]
    return re.sub(r"\\x([0-9a-fA-F]{1,4})|\\(.)", lambda m: chr(int(m[1], 16)) if m[1] else m[2], wert)


def client_konten(datei=None):
    """Liest (nur lesend) Adresse, Benutzer und Ordner aus den Einstellungen des Nextcloud-Clients. Dort steht kein
    Passwort; andere Zeilen werden nicht beachtet. -> [{url, benutzer, ordner: [(am PC, in Nextcloud)]}]"""
    if datei is None:
        datei = os.path.join(os.environ.get("APPDATA") or "", "Nextcloud", "nextcloud.cfg")
    konten, ordner = {}, {}
    try:
        with open(datei, encoding="utf-8", errors="replace") as f:
            for zeile in f:
                m = re.match(r"(\d+)\\(url|dav_user|webflow_user)=(.*)", zeile)
                if m:
                    konten.setdefault(m[1], {})[m[2]] = _ini_text(m[3])
                m = re.match(r"(\d+)\\(\w+\\[^\\=]+)\\(localPath|targetPath)=(.*)", zeile)
                if m:
                    ordner.setdefault(m[1], {}).setdefault(m[2], {})[m[3]] = _ini_text(m[4])
    except OSError:
        return []
    return [{"url": k.get("url", ""), "benutzer": k.get("webflow_user") or k.get("dav_user") or "",
             "ordner": [(o["localPath"], o.get("targetPath", "/")) for o in ordner.get(nr, {}).values()
                        if o.get("localPath")]} for nr, k in sorted(konten.items())]


def konten_fuer(konten, server, benutzer, ordner):
    """Nur das Konto des Nextcloud-Clients, in dessen Ordner „ordner“ liegt. Gehört der Ordner zu einer anderen Nextcloud als
    die gewählte Verbindung, gibt es einen Fehler - sonst landeten die falschen Pfade am falschen Server.
    [] = der Client kennt den Ordner nicht (dann hilft das Journal, siehe pfad_in_nextcloud)."""
    ziel = os.path.normcase(os.path.abspath(ordner)).rstrip("\\/") + os.sep
    bestes, laenge = None, -1
    for k in konten:
        for am_pc, _dort in k["ordner"]:
            w = os.path.normcase(os.path.abspath(am_pc)).rstrip("\\/") + os.sep
            if ziel.startswith(w) and len(w) > laenge:
                bestes, laenge = k, len(w)
    if bestes is None:
        return []

    def adresse(k):
        try:
            return server_adresse(k["url"])
        except NcFehler:
            return k["url"]
    hier = server_adresse(server)
    gleicher_server = [k for k in konten if adresse(k) == hier]
    fremder_benutzer = bestes["benutzer"].casefold() != benutzer.strip().casefold() and any(
        k["benutzer"].casefold() == benutzer.strip().casefold() for k in gleicher_server)
    if bestes not in gleicher_server or fremder_benutzer:
        raise NcFehler(T("nc", "anderer_ordner", server=adresse(bestes).replace("https://", "")
                         + (f" ({bestes['benutzer']})" if fremder_benutzer else "")))
    return [bestes]


def _teile(pfad):
    return [t for t in re.split(r"[\\/]+", pfad) if t]


def pfad_in_nextcloud(foto, konten=()):
    """Pfadteile eines Fotos in Nextcloud, oder None, wenn es in keinem Nextcloud-Ordner liegt.
    Zuerst nach den Einstellungen des Clients, sonst nach seinem Journal (.sync_*.db) in der Wurzel. Im zweiten Fall ist nicht
    sicher, dass der Ordner der Wurzel in Nextcloud entspricht (er kann auf einen Unterordner abgebildet sein). Deshalb
    vergleicht der Abgleich zusätzlich die Größe jeder Datei mit Nextcloud (uebertragung._gleich_gross)."""
    foto = os.path.abspath(foto)
    gleich = os.path.normcase
    treffer = None
    for k in konten:
        for am_pc, dort in k["ordner"]:
            wurzel = os.path.abspath(am_pc)
            if gleich(foto).startswith(gleich(wurzel.rstrip("\\/") + os.sep)) and (treffer is None or len(wurzel) > len(treffer[0])):
                treffer = (wurzel, dort)
    if treffer is None:
        ordner = os.path.dirname(foto)
        while True:
            try:
                with os.scandir(ordner) as eintraege:
                    if any(re.fullmatch(r"\.(?:_)?sync_.*\.db", e.name) for e in eintraege):
                        treffer = (ordner, "/")
                        break
            except OSError:
                pass
            oben = os.path.dirname(ordner)
            if oben == ordner:
                return None
            ordner = oben
    return _teile(treffer[1]) + _teile(foto[len(treffer[0]):])
