"""Fotiqueta Albums: gespeicherte Verbindungen zu Fotodiensten (Nextcloud, Google Fotos über einen Takeout-Export).

Art, Name, Server (bei Takeout: der Export), Benutzername und Fotoordner stehen in der Einstellungsdatei (merker.py). Das App-Passwort steht dort NIE: Es liegt
auf Wunsch in der Windows-Anmeldeinformationsverwaltung (tresor.py, je Verbindung ein Eintrag „Nextcloud-Alben/<Kennung>“),
sonst nur im Arbeitsspeicher bis zum Programmende."""
import os
import uuid

import merker
import nc_schnittstelle as nc
import tresor

# „uid“ = Kennung des Kontos, wie der Dienst sie nach dem Anmelden nennt (Durchsicht 23.12.2026): Daran erkennt das
# Programm dasselbe Konto wieder, auch wenn der Benutzername anders geschrieben ist (Anmeldename, E-Mail, Kennung).
FELDER = ("id", "name", "server", "benutzer", "ordner", "art", "uid")
OHNE_PASSWORT = {"takeout", "zipalben"}              # Dienste ohne Anmeldung (nur Dateien auf dem PC)


class Verbindungen:
    def __init__(self, konten=()):
        self.liste, self.aktiv_id, self._sitzung = [], None, {}
        self.gesperrt = False                        # Einstellungen beim Start nicht lesbar: dann auch nichts überschreiben
        try:
            werte = merker.lesen_streng()
        except ValueError:
            werte = {}
        except OSError:
            self.gesperrt = True
            return
        if isinstance(werte.get("verbindungen"), list):
            gesehen = set()
            for v in werte["verbindungen"]:
                if isinstance(v, dict) and all(isinstance(v.get(f, ""), str) for f in FELDER) and v.get("id") and v["id"] not in gesehen:
                    gesehen.add(v["id"])
                    neu = {f: v.get(f, "") for f in FELDER} | {"merken": bool(v.get("merken"))}
                    neu["art"] = neu["art"] or "nextcloud"          # Verbindungen von vor dem 19.12.2026
                    self.liste.append(neu)
            self.aktiv_id = werte.get("aktiv") if werte.get("aktiv") in gesehen else (self.liste[0]["id"] if self.liste else None)
        else:
            self._uebernehmen(werte, konten)

    # ---- Übernahme aus der ersten Fassung (eine Verbindung) bzw. aus dem Nextcloud-Client -----------------------------
    def _uebernehmen(self, werte, konten):
        alt = None
        if tresor.verfuegbar():
            try:
                alt = tresor.lesen()
            except (tresor.TresorFehler, OSError, AttributeError):
                pass
        quellen = [alt] if alt else []
        quellen += [(k["url"], k["benutzer"], "") for k in konten
                    if not alt or (self._adresse(k["url"]), k["benutzer"].casefold()) != (self._adresse(alt[0]), alt[1].casefold())]
        for server, benutzer, passwort in quellen:
            if not server:
                continue
            v = {"id": uuid.uuid4().hex[:8], "name": self.freier_name(self._adresse(server).split("://")[-1]),
                 "server": self._adresse(server), "benutzer": benutzer, "ordner": "", "merken": False, "art": "nextcloud", "uid": ""}
            self.liste.append(v)
            if passwort:
                self._sitzung[v["id"]] = passwort
                v["merken"] = self._tresor_schreiben(v, passwort)
        if self.liste:
            self.aktiv_id = self.liste[0]["id"]
            if isinstance(werte.get("fotoordner"), str):
                self.liste[0]["ordner"] = werte["fotoordner"]
            # den alten Eintrag erst löschen, wenn der neue sicher da ist
            if self.speichern() and alt and self.liste[0]["merken"]:
                try:
                    tresor.vergessen()
                except (tresor.TresorFehler, OSError):
                    pass

    @staticmethod
    def _adresse(server):
        try:
            return nc.server_adresse(server)
        except nc.NcFehler:
            return server

    # ---- Liste ---------------------------------------------------------------------------------------------------------
    def speichern(self):
        if self.gesperrt:
            return False
        ok = merker.merken("verbindungen", [dict(v) for v in self.liste])
        return merker.merken("aktiv", self.aktiv_id) and ok

    def nach_id(self, kennung):
        return next((v for v in self.liste if v["id"] == kennung), None)

    @property
    def aktiv(self):
        return self.nach_id(self.aktiv_id)

    def namen(self):
        return [v["name"] for v in self.liste]

    def freier_name(self, name, ausser=None):
        name = " ".join(name.split()) or "Nextcloud"
        da = {v["name"].casefold() for v in self.liste if v["id"] != ausser}
        n, neu = 1, name
        while neu.casefold() in da:
            n += 1
            neu = f"{name} ({n})"
        return neu

    def doppelt(self, server, benutzer, ausser=None, art="nextcloud", uid=""):
        """Andere Verbindung derselben Art mit demselben Server (Export) und Benutzer, oder None.
        uid = Kennung des Kontos nach dem Anmelden: Dasselbe Konto ist es auch, wenn nur die Schreibweise des Benutzers
        abweicht (die andere Verbindung nennt die Kennung als Benutzer oder hat dieselbe Kennung gemerkt)."""
        gleich = (lambda a, b: os.path.normcase(os.path.normpath(a)) == os.path.normcase(os.path.normpath(b))) \
            if art in OHNE_PASSWORT else (lambda a, b: a == b)

        def selbes_konto(v):
            namen = {benutzer.casefold()} | ({uid.casefold()} if uid else set())
            return v["benutzer"].casefold() in namen or bool(v.get("uid")) and v["uid"].casefold() in namen
        return next((v for v in self.liste if v["id"] != ausser and v["art"] == art and gleich(v["server"], server)
                     and selbes_konto(v)), None)

    def ordner_belegt(self, ordner, ausser=None):
        """Nur ein Dienst je Bilderordner (Nutzer 19.12.2026): andere Verbindung, deren Fotoordner gleich ist oder darin bzw.
        darüber liegt, oder None"""
        if not ordner:
            return None
        def norm(o):
            return os.path.normcase(os.path.abspath(o)).rstrip("\\/") + os.sep
        mein = norm(ordner)
        return next((v for v in self.liste if v["id"] != ausser and v["ordner"]
                     and (mein.startswith(norm(v["ordner"])) or norm(v["ordner"]).startswith(mein))), None)

    def bereit(self, kennung):
        """Kann die Verbindung arbeiten? Nextcloud braucht das App-Passwort, Takeout nichts."""
        v = self.nach_id(kennung)
        return bool(v) and (v["art"] in OHNE_PASSWORT or bool(self.passwort(kennung)))

    def aufnehmen(self, kennung, name, server, benutzer, passwort, merken, art="nextcloud", uid=""):
        """Neu (kennung None) oder geändert. -> (Verbindung, hat Windows das Passwort gespeichert bzw. gelöscht?)
        uid = Kennung des Kontos nach dem Anmelden (siehe FELDER); ohne Angabe bleibt sie leer."""
        v = self.nach_id(kennung)
        if v is None:
            v = {"id": uuid.uuid4().hex[:8], "ordner": ""}
            self.liste.append(v)
        v.update(name=name, server=server, benutzer=benutzer, art=art, uid=uid if isinstance(uid, str) else "")
        if art in OHNE_PASSWORT:
            passwort, merken = "", False
        self._sitzung[v["id"]] = passwort
        ok = True
        if merken:
            v["merken"] = ok = self._tresor_schreiben(v, passwort)
        else:
            ok = self._tresor_loeschen(v["id"])
            v["merken"] = False
        if self.aktiv is None:
            self.aktiv_id = v["id"]
        return v, self.speichern() and ok

    def entfernen(self, kennung):
        ok = self._tresor_loeschen(kennung)
        self.liste = [v for v in self.liste if v["id"] != kennung]
        self._sitzung.pop(kennung, None)
        if self.aktiv_id == kennung:
            self.aktiv_id = self.liste[0]["id"] if self.liste else None
        return self.speichern() and ok

    # ---- App-Passwort --------------------------------------------------------------------------------------------------
    @staticmethod
    def _ziel(kennung):
        return f"{tresor.ZIEL}/{kennung}"

    def _tresor_schreiben(self, v, passwort):
        if not tresor.verfuegbar():
            return False
        try:
            tresor.merken(v["server"], v["benutzer"], passwort, self._ziel(v["id"]))
            gelesen = tresor.lesen(self._ziel(v["id"]))
            return bool(gelesen) and gelesen[2] == passwort
        except (tresor.TresorFehler, OSError, AttributeError):
            return False

    def _tresor_loeschen(self, kennung):
        if not tresor.verfuegbar():
            return True
        try:
            tresor.vergessen(self._ziel(kennung))
            return True
        except (tresor.TresorFehler, OSError, AttributeError):
            return False

    def passwort(self, kennung):
        """App-Passwort der Verbindung oder \"\" (dann muss es eingegeben werden)"""
        v = self.nach_id(kennung)
        if v and kennung not in self._sitzung and v["merken"] and tresor.verfuegbar():
            try:
                e = tresor.lesen(self._ziel(kennung))
            except (tresor.TresorFehler, OSError, AttributeError):
                e = None
            # nur verwenden, wenn der Eintrag wirklich zu diesem Server und Benutzer gehört
            if e and (e[0], e[1].casefold()) == (v["server"], v["benutzer"].casefold()):
                self._sitzung[kennung] = e[2]
        return self._sitzung.get(kennung, "")
