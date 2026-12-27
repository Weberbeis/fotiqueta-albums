"""Kleine nachgestellte Nextcloud (https) für Tests - nach den Regeln aus „Referenz\\Nextcloud_Photos_34“.
Kein Ersatz für den Versuch am echten Server. Das Testzertifikat liegt fertig in tests\\daten (nur für 127.0.0.1,
nur für diese Tests) - so braucht es kein openssl, das unter Windows meist fehlt."""
import base64
import json
import ssl
import os
import shutil
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PASSWORT = "abcde-fghij-klmno"
DATEN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "daten")   # Testzertifikat (gültig bis 2126)


class Wolke:
    """Zustand: dateien {(Teile): (id, groesse, besitzer)}, alben {Name: {id: name}}, protokoll [(Methode, Pfad, Ziel)]"""

    def __init__(self, ordner, uid="erika+1", login="erika@example.com", unterordner="/wolke"):
        self.uid, self.login, self.unter = uid, login, unterordner
        self.dateien, self.alben, self.protokoll = {}, {}, []
        self.stoerung = {}                       # {Methode: Status}
        self.luegen = False                      # COPY meldet Erfolg, tut aber nichts
        self.anmeldung = None                    # Anmeldung im Browser (Login Flow v2): {"token", "bestaetigt", "abgeholt"}
        self.anmelde_antwort = None              # Test: diese Antwort statt der richtigen (z. B. fremde Adresse)
        self.geraet = None                       # User-Agent der letzten Anmeldung = Name des App-Passworts
        self.propfind_antwort = None             # Test: diese Bytes statt der richtigen Liste (z. B. XML mit DTD)
        self.abbrechen = False                   # Test: nur die halbe Antwort senden, dann die Verbindung beenden
        self.cert = ordner + "/cert.pem"
        for name, ziel in (("test_cert.pem", self.cert), ("test_key.pem", ordner + "/key.pem")):
            shutil.copyfile(os.path.join(DATEN, name), ziel)
        wolke = self

        class H(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *_):
                pass

            def antwort(self, status, text="", kopf=()):
                roh = text.encode("utf-8")
                self.send_response(status)
                for k, v in kopf:
                    self.send_header(k, v)
                self.send_header("Content-Length", str(len(roh)))
                self.end_headers()
                if wolke.abbrechen and len(roh) > 1:
                    self.wfile.write(roh[:len(roh) // 2])
                    self.wfile.flush()
                    self.close_connection = True
                    return
                self.wfile.write(roh)

            def alles(self):
                self.rfile.read(int(self.headers.get("Content-Length") or 0))
                wolke.protokoll.append((self.command, self.path, self.headers.get("Destination")))
                if self.command in wolke.stoerung:
                    s = wolke.stoerung[self.command]
                    return self.antwort(s, kopf=[("Location", "https://boese.example/")] if 300 <= s < 400 else ())
                soll = "Basic " + base64.b64encode(f"{wolke.login}:{PASSWORT}".encode()).decode()
                if self.headers.get("Authorization") != soll:
                    return self.antwort(401)
                pfad = urllib.parse.urlsplit(self.path).path
                if not pfad.startswith(wolke.unter + "/"):
                    return self.antwort(404)
                pfad = pfad[len(wolke.unter):]
                if pfad == "/ocs/v2.php/cloud/user":
                    return self.antwort(200, json.dumps({"ocs": {"data": {"id": wolke.uid}}}))
                if pfad == "/ocs/v2.php/cloud/capabilities":
                    return self.antwort(200, json.dumps({"ocs": {"data": {"version": {"string": "34.0.7"}}}}))
                t = [urllib.parse.unquote(x) for x in pfad.strip("/").split("/")][2:]
                return getattr(self, "m_" + self.command.lower())(t)

            def ms(self, eintraege):
                x = '<?xml version="1.0"?><d:multistatus xmlns:d="DAV:" xmlns:oc="http://owncloud.org/ns">'
                for teile, props in eintraege:
                    href = wolke.unter + "/remote.php/dav/" + "/".join(urllib.parse.quote(p) for p in teile)
                    x += (f"<d:response><d:href>{href}</d:href><d:propstat><d:prop>{props}</d:prop><d:status>HTTP/1.1 200 OK"
                          "</d:status></d:propstat><d:propstat><d:prop><d:getcontentlength/></d:prop><d:status>HTTP/1.1 "
                          "404 Not Found</d:status></d:propstat></d:response>")
                self.antwort(207, x + "</d:multistatus>")

            def m_propfind(self, t):
                if wolke.propfind_antwort is not None:
                    roh = wolke.propfind_antwort
                    self.send_response(207)
                    self.send_header("Content-Length", str(len(roh)))
                    self.end_headers()
                    return self.wfile.write(roh)
                ordner = "<d:resourcetype><d:collection/></d:resourcetype>"
                if t[:3] == ["photos", wolke.uid, "albums"]:
                    if len(t) == 3:
                        return self.ms([(t, ordner)] + [(t + [a], ordner) for a in wolke.alben])
                    if t[3] in wolke.alben:
                        return self.ms([(t, ordner)] + [(t + [f"{i}-{n}"], "<d:resourcetype/>")
                                                        for i, n in wolke.alben[t[3]].items()])
                if t[:2] == ["files", wolke.uid] and tuple(t[2:]) in wolke.dateien:
                    i, g, b = wolke.dateien[tuple(t[2:])]
                    return self.ms([(t, f"<oc:fileid>{i}</oc:fileid><oc:size>{g}</oc:size><oc:owner-id>{b}</oc:owner-id>"
                                        "<d:resourcetype/>")])
                if t[:2] == ["files", wolke.uid] and self.headers.get("Depth") == "1":
                    o, erg, unter = tuple(t[2:]), [], set()
                    for teile, (i, g, b) in wolke.dateien.items():
                        if teile[:-1] == o:
                            erg.append((t + [teile[-1]], f"<oc:fileid>{i}</oc:fileid><oc:size>{g}</oc:size><oc:owner-id>{b}"
                                                         "</oc:owner-id><d:resourcetype/>"))
                        elif teile[:len(o)] == o:
                            unter.add(teile[len(o)])
                    if erg or unter:
                        return self.ms([(t, ordner)] + [(t + [u], ordner) for u in unter] + erg)
                self.antwort(404)

            def m_mkcol(self, t):
                if t[3] in wolke.alben:
                    return self.antwort(405)
                wolke.alben[t[3]] = {}
                self.antwort(201)

            def m_copy(self, t):
                ziel = urllib.parse.urlsplit(self.headers["Destination"]).path
                z = [urllib.parse.unquote(x) for x in ziel[len(wolke.unter):].strip("/").split("/")][2:]
                if self.headers.get("Overwrite") != "F" or z[:3] != ["photos", wolke.uid, "albums"] or z[3] not in wolke.alben:
                    return self.antwort(409)
                d = wolke.dateien.get(tuple(t[2:]))
                if d is None:
                    return self.antwort(404)
                if d[2] != wolke.uid:
                    return self.antwort(403)
                if d[0] in wolke.alben[z[3]]:
                    return self.antwort(409)
                if not wolke.luegen:
                    wolke.alben[z[3]][d[0]] = t[-1]
                self.antwort(201)

            def m_move(self, t):
                z = [urllib.parse.unquote(x) for x in urllib.parse.urlsplit(self.headers["Destination"]).path[len(wolke.unter):].strip("/").split("/")][2:]
                if t[3] not in wolke.alben:
                    return self.antwort(404)
                if z[3] in wolke.alben:
                    return self.antwort(412)
                wolke.alben = {z[3] if k == t[3] else k: v for k, v in wolke.alben.items()}
                self.antwort(201)

            def do_POST(self):
                """Login Flow v2: ohne Anmeldedaten beginnen und abfragen - sonst gibt es kein POST"""
                koerper = self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode("ascii", "replace")
                wolke.protokoll.append((self.command, self.path, None))
                if self.headers.get("Authorization"):
                    return self.antwort(400)             # das Programm darf hier keine Anmeldedaten mitschicken
                if "POST" in wolke.stoerung:
                    return self.antwort(wolke.stoerung["POST"])
                pfad = urllib.parse.urlsplit(self.path).path
                if pfad == wolke.unter + "/index.php/login/v2" and not koerper:
                    wolke.geraet = self.headers.get("User-Agent")
                    wolke.anmeldung = {"token": "t" * 128, "bestaetigt": False, "abgeholt": False}
                    antwort = wolke.anmelde_antwort if wolke.anmelde_antwort is not None else {
                        "poll": {"token": wolke.anmeldung["token"], "endpoint": wolke.adresse + "/login/v2/poll"},
                        "login": wolke.adresse + "/login/v2/flow/" + "f" * 64}
                    return self.antwort(200, json.dumps(antwort))
                a = wolke.anmeldung
                if pfad == wolke.unter + "/login/v2/poll" and a and urllib.parse.parse_qs(koerper).get("token") == [a["token"]] \
                        and a["bestaetigt"] and not a["abgeholt"]:
                    a["abgeholt"] = True                 # Nextcloud gibt das App-Passwort nur einmal heraus
                    return self.antwort(200, json.dumps({"server": wolke.adresse, "loginName": wolke.login,
                                                         "appPassword": PASSWORT}))
                self.antwort(404)

            do_GET = do_PROPFIND = do_MKCOL = do_COPY = do_DELETE = do_PUT = do_MOVE = alles

        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)     # fest IPv4: "localhost" kostet unter Windows je Anfrage ~2 s
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(self.cert, ordner + "/key.pem")
        self.srv.socket = ctx.wrap_socket(self.srv.socket, server_side=True)
        self.adresse = f"https://127.0.0.1:{self.srv.server_address[1]}{unterordner}"
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def im_browser_bestaetigen(self):
        """Der Nutzer hat sich im Browser angemeldet und den Zugriff erlaubt"""
        self.anmeldung["bestaetigt"] = True

    def schliessen(self):
        self.srv.shutdown()
        self.srv.server_close()
