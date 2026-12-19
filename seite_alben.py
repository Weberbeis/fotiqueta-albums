"""Fotiqueta Albums: die Seiten „Fotos → Dienst“ und „Dienst → Fotos“ (gleicher Aufbau, eigener Stand je Seite). Dienst =
Nextcloud oder Google Fotos (Takeout, nur „Google Fotos → Fotos“)."""
import os
import tkinter as tk
from tkinter import ttk

import album_tags as at
import sicherung
import sprache
import stil as S
import uebertragung as ue

T = sprache.bereich("alben")
W = sprache.anzahl


def texte(zurueck, dienst="Nextcloud"):
    """Überschriften der Seite; erst zur Laufzeit gelesen, denn die Sprache steht beim Laden des Moduls noch nicht fest"""
    seite = "zurueck" if zurueck else "hin"
    return {s: T(seite, s, dienst=dienst) for s in ("titel", "start", "stand", "da", "unter")} | {
        "symbol": "runter" if zurueck else "hoch", "hilfe": T("hilfe", seite, dienst=dienst), "info": T("info")}


class AlbenSeite(tk.Frame):
    SPALTEN = (("#0", "album", 260), ("stand", "", 190), ("pc", "pc", 80), ("da", "", 105), ("neu", "neu", 70),
               ("fehlt", "fehlt", 100))

    def __init__(self, eltern, app, zurueck):
        super().__init__(eltern, bg=S.BG)
        self.app, self.zurueck, self.schluessel = app, zurueck, "zurueck" if zurueck else "hin"
        self.stand, self.uebertraegt, self.meldung_text, self.listenfenster = None, False, "", None
        px, t = S.px, texte(zurueck, app.dienst())
        self.dienst_jetzt = app.dienst()
        self.kopf = S.seitenkopf(self, t["symbol"], t["titel"], t["unter"])
        self.kopf.pack(fill="x", padx=px(28), pady=(px(16), px(8)))
        self._unten()                                # vor der Mitte, damit die Knöpfe auch im kleinen Fenster sichtbar bleiben
        self.karte = k = S.karte(self, T("karte"), t["hilfe"])
        k.pack(fill="both", expand=True, padx=px(24), pady=(0, px(12)))
        self.meldung = S.Meldung(k.innen)
        self.meldung.pack(fill="x", pady=(0, px(8)))
        reihe = tk.Frame(k.innen, bg=S.KARTE)
        reihe.pack(side="bottom", fill="x", pady=(px(8), 0))
        self.k_alle = ttk.Button(reihe, text=T("keine"), command=self.alle_umschalten, width=max(len(T("keine")), len(T("alle"))) + 1)
        self.k_alle.pack(side="left")
        self.k_liste = ttk.Button(reihe, text=T("ausgelassene"), command=self.liste_zeigen)
        self.k_liste.pack(side="left", padx=px(6))
        self.k_bericht = ttk.Button(reihe, text=T("bericht"), command=self.kopieren, width=max(17, len(T("bericht")) + 2))
        self.k_bericht.pack(side="right")
        tabelle = tk.Frame(k.innen, bg=S.KARTE)
        tabelle.pack(fill="both", expand=True)
        self.liste = b = ttk.Treeview(tabelle, columns=[s[0] for s in self.SPALTEN[1:]], show="tree headings", height=3,
                                      selectmode="browse", style="Haken.Treeview")
        for s, titel, breite in self.SPALTEN:
            rechts = s in ("pc", "da", "neu", "fehlt")
            b.heading(s, text=t.get(s) or (T("spalten", titel) if titel else ""), anchor="e" if rechts else "w")
            b.column(s, width=px(breite), minwidth=px(60), stretch=s in ("#0", "stand"), anchor="e" if rechts else "w")
        for art, farbe in (("fertig", S.GRUEN), ("hinweis", S.GELB_SCHRIFT), ("fehler", S.ROT), ("neu", S.TEXT), ("aus", S.HELLGRAU)):
            b.tag_configure(art, foreground=farbe)
        rollen = ttk.Scrollbar(tabelle, orient="vertical", command=b.yview)
        b.configure(yscrollcommand=S.balken_bei_bedarf(rollen, b))
        b.pack(side="left", fill="both", expand=True)
        b.bind("<ButtonRelease-1>", lambda e: self._umschalten(b.identify_row(e.y)))
        b.bind("<space>", lambda e: self._umschalten(b.focus()))
        self.melde("info", t["info"])
        self._zahlen()

    def _unten(self):
        px, t = S.px, texte(self.zurueck, self.app.dienst())
        u = tk.Frame(self, bg=S.KARTE, highlightthickness=1, highlightbackground=S.RAND, highlightcolor=S.RAND)
        u.pack(side="bottom", fill="x")
        akt = tk.Frame(u, bg=S.KARTE)
        akt.pack(fill="x", padx=px(20), pady=(px(12), px(6)))
        self.k_pruefen = ttk.Button(akt, text=T("pruefen"), command=self.pruefen)
        self.k_start = ttk.Button(akt, text=t["start"], command=self.starten)
        self.k_stopp = ttk.Button(akt, text=sprache.text("allgemein", "stoppen"), command=self.app.stoppen, style="Gross.Stopp.TButton")
        self.k_pruefen.pack(side="left")
        self.k_start.pack(side="left", padx=px(8))
        self.werte = S.Statuswerte(u, (("alben", T("werte", "alben"), S.TEXT, False), ("fotos", T("werte", "fotos"), S.TEXT, False),
                                       ("da", t["da"], S.GRUEN, False), ("noch", T("werte", "noch"), S.AKZENT, True),
                                       ("aus", T("werte", "aus"), S.TEXT, False), ("rest", T("werte", "rest"), S.AKZENT, True)))
        self.werte.pack(fill="x", padx=px(20), pady=px(4))
        for schl, text in (("fotos", T("werte", "fotos_hinweis")), ("aus", T("werte", "aus_hinweis"))):
            for teil in self.werte.teile[schl][:3]:
                S.Hinweis(teil, text)
        self.balken = ttk.Progressbar(u, mode="determinate")
        self.balken.pack(fill="x", padx=px(20), pady=(px(4), 0))
        self.fortschritt = tk.Label(u, text=sprache.text("allgemein", "bereit"), font=(S.SCHRIFT, 9), fg=S.GRAU, bg=S.KARTE, anchor="w")
        self.fortschritt.pack(fill="x", padx=px(20), pady=(px(2), px(10)))

    # ---- Anzeige ---------------------------------------------------------------------------------------------------
    def melde(self, art, text):
        self.meldung_text = text
        self.meldung.setzen(art, text)

    def _waehlbar(self):
        return [a for a in self.stand["alben"] if a["neu"] and not a["unklar"]] if self.stand else []

    def _gewaehlt(self):
        """(Alben, neue Einträge), die der Startknopf jetzt bearbeiten würde"""
        a = [a for a in self._waehlbar() if a["gewaehlt"]]
        return len(a), sum(len(x["neu"]) for x in a)

    def knoepfe(self):
        """Die gerade sinnvolle Aktion ist blau, was nichts bewirken würde, ist grau (Designregel von Fotiqueta)."""
        laeuft, hier = self.app.laeuft, self.app.arbeitet is self
        bereit = not laeuft and bool(self._gewaehlt()[1])
        geht = self.zurueck or not self.app.nur_lesen()
        S.an(self.k_pruefen, not laeuft and geht and self.app.ordner.get() and self.app.verbindungen.aktiv)
        S.an(self.k_start, bereit)
        self.k_pruefen.configure(style="Gross.TButton" if bereit else "Gross.Primaer.TButton")
        self.k_start.configure(style="Gross.Primaer.TButton" if bereit else "Gross.TButton")
        S.an(self.k_stopp, not self.app.stopp.is_set())
        if laeuft and hier and not self.k_stopp.winfo_manager():
            self.k_stopp.pack(side="left")
        elif not (laeuft and hier):
            self.k_stopp.pack_forget()
        S.an(self.k_alle, not laeuft and self._waehlbar())
        self.k_alle.configure(text=T("keine") if self._gewaehlt()[0] or not self._waehlbar() else T("alle"))
        S.an(self.k_liste, not laeuft and self.stand and ue.auffaellig(self.stand))
        S.an(self.k_bericht, not (laeuft and hier))
        self.werte.hervorheben(laeuft and hier)

    def _zahlen(self):
        """Fotos in Alben = schon drin + noch zu tun + ausgelassen. Abgewählte Alben zählen zu „ausgelassen“."""
        if not self.stand:
            return self.werte.setzen(**dict.fromkeys(("fotos", "alben", "noch", "da", "aus", "rest"), "–"))
        z, noch = ue.summen(self.stand), self._gewaehlt()[1]
        self.werte.setzen(alben=ue.tausend(len(self.stand["alben"])), fotos=ue.tausend(z["gesamt"]), da=ue.tausend(z["da"]),
                          noch=ue.tausend(noch), aus=ue.tausend(z["gesamt"] - z["da"] - noch), rest="–")

    def _zeile(self, a):
        if self.zurueck:
            tag = " › ".join((ue.zweig(), *a["schluessel"].split("/")))
            stand = (T("zeile", "geht_nicht") if a["unklar"] else T("zeile", "leer") if not a["gesamt"]
                     else T("zeile", "fertig", tag=tag) if a["fertig"] else tag)
        elif a["unklar"]:
            stand = T("zeile", "unklar")
        elif a["gibt_es"]:
            stand = T("zeile", "wird") if self.app.arbeitet is self and self.uebertraegt and a["gewaehlt"] and a["neu"] else T(
                "zeile", "fertig_fotos" if a["fertig"] else "gibt_es", fotos=W("foto", a["gesamt"]))
        else:
            stand = T("zeile", "neu") if a["neu"] else "–"
        offen = a["neu"] and not a["unklar"]
        art = ("fehler" if a["fehler"] else "aus" if offen and not a["gewaehlt"] or not a["fotos"] else "hinweis"
               if a["unklar"] or a["fehlt"] else "neu" if offen else "fertig")
        haken = ("voll" if a["gewaehlt"] else "leer") if offen else "aus_voll" if a["da"] and not a["neu"] else "aus_leer"
        return {"text": a["name"], "image": S.bild(haken) or "", "tags": (art,), "values": (
            stand, *(ue.tausend(n) for n in (len(a["fotos"]), a["da"], len(a["neu"]), len(a["fehlt"]) + len(a["fehler"]))))}

    def zeigen(self):
        """Liste auffrischen; gleiche Zeilen bleiben stehen, damit sie beim Anklicken nicht nach oben springt."""
        alben = self.stand["alben"] if self.stand else []
        if len(self.liste.get_children()) != len(alben):
            self.liste.delete(*self.liste.get_children())
            for nr in range(len(alben)):
                self.liste.insert("", "end", iid=str(nr))
        for nr, a in enumerate(alben):
            self.liste.item(str(nr), **self._zeile(a))

    def auffrischen(self):
        self._dienst_zeigen()
        self.zeigen()
        self._zahlen()
        self.knoepfe()

    def _dienst_zeigen(self):
        """Titel und Hilfe nennen den Dienst der aktiven Verbindung; „Fotos → Google Fotos“ sagt, dass es nicht geht."""
        dienst = self.app.dienst()
        if dienst != self.dienst_jetzt:
            self.dienst_jetzt, t = dienst, texte(self.zurueck, dienst)
            self.kopf.titel.configure(text=t["titel"])
            self.kopf.unter.configure(text=t["unter"])
            if self.karte.frage is not None:
                self.karte.frage.hinweis.text = t["hilfe"]
            self.liste.heading("stand", text=t["stand"])
        if not self.zurueck and self.app.nur_lesen() and not self.stand:
            text = T("nur_lesen", dienst=dienst, zurueck=texte(True, dienst)["titel"])
            if self.meldung_text != text:
                self.melde("hinweis", text)
                self.nur_lesen_gezeigt = True
        elif getattr(self, "nur_lesen_gezeigt", False):        # wieder ein Dienst, der Alben anlegen kann
            self.nur_lesen_gezeigt = False
            if not self.stand:
                self.melde("info", T("info"))

    def schild(self):
        """Stand fürs Menü: (Text, Art)"""
        if not self.stand:
            return None, None
        offen = sum(len(a["neu"]) for a in self._waehlbar())
        if offen:
            return ue.tausend(offen), "zahl"
        return ("!", "hinweis") if ue.auffaellig(self.stand) else ("✓", "gut")

    def veraltet(self, grund=None):
        """Verbindung, Ordner oder Fotos haben sich geändert -> die alte Prüfung gilt nicht mehr."""
        if self.stand or grund:
            self.stand = None
            self.balken["value"] = 0
            self.fortschritt.configure(text=sprache.text("allgemein", "bereit"))
            self.melde("info", (grund + " " if grund else "") + T("info"))
        self.auffrischen()

    def _umschalten(self, zeile):
        """Klick oder Leertaste: Album aus- oder abwählen."""
        if zeile and self.stand and not self.app.laeuft:
            a = self.stand["alben"][int(zeile)]
            if a["neu"] and not a["unklar"]:
                a["gewaehlt"] = not a["gewaehlt"]
                self.auffrischen()
                self._plan_melden()

    def alle_umschalten(self):
        an = not self._gewaehlt()[0]
        for a in self._waehlbar():
            a["gewaehlt"] = an
        self.auffrischen()
        self._plan_melden()

    # ---- Arbeit ----------------------------------------------------------------------------------------------------
    def beginnt(self):
        self.uhr, self.phase, self.letzter_text = None, None, None
        self.balken["value"] = 0

    def fortschritt_zeigen(self, text, i, n):
        phase = T("phase_uebertragen") if self.uebertraegt else text
        if phase != self.phase:                      # neuer Abschnitt: Zeitschätzung beginnt von vorn
            self.phase, self.uhr = phase, at.Uhr(i)
        if self.uebertraegt and self.stand and text != self.letzter_text:
            self.letzter_text = text                 # nächstes Album: fertige gleich grün zeigen
            self.zeigen()
        if n:
            self.balken.configure(maximum=n, value=i)
            text = sprache.text("allgemein", "von", text=text, i=i, n=n)
            self.werte.setzen(noch=ue.tausend(n - i), rest=self.uhr.rest(i, n) if i < n else "–")
            if self.uebertraegt:
                self.werte.setzen(da=ue.tausend(self.da_vorher + i))
        self.fortschritt.configure(text=text)

    def wird_gestoppt(self):
        self.fortschritt.configure(text=sprache.text("allgemein", "wird_gestoppt"))

    def pruefen(self):
        zugang = self.app.zugang()                   # fehlt etwas, sagt die App, was zu tun ist
        if not zugang:
            return
        self.stand, self.uebertraegt = None, False
        self.auffrischen()
        self.melde("info", T("wird_geprueft"))
        aufruf, ordner, art = ue.pruefen_zurueck if self.zurueck else ue.pruefen, self.app.ordner.get(), self.app.art()
        self.app.arbeiten(self, lambda melden, stopp: aufruf(*zugang, ordner, self.app.konten, melden, stopp,
                                                             self.app.verbunden_melden, art), self._geprueft)

    def _geprueft(self, stand, fehler):
        self.balken["value"] = 0
        self.fortschritt.configure(text=sprache.text("allgemein", "bereit"))
        if fehler == "gestoppt":
            return self.melde("hinweis", T("pruefen_gestoppt"))
        if fehler:
            return self.melde("fehler", fehler + ("" if isinstance(fehler, ue.Programmfehler) else " " + T("nichts_geaendert")))
        self.stand = stand
        self._plan_melden()

    def _plan_melden(self):
        (self._plan_zurueck if self.zurueck else self._plan_hin)()

    def _plan_zurueck(self):
        s = self.stand
        alben, neu = self._gewaehlt()
        offen, aus = self._waehlbar(), ue.summen(s)["aus"]
        if not s["alben"]:
            return self.melde("hinweis", T("plan", "keine_alben", dienst=self.app.dienst()))
        if neu:
            text = T("plan", "zurueck_neu", tags=W("album_tag", neu), alben=W("album", alben))
        elif offen:
            text = T("plan", "zurueck_offen", alben=W("album", len(offen)))
        else:
            text = T("plan", "zurueck_nichts")
        if aus:
            text += " " + T("plan", "ausgelassen", anzahl=aus)
        self.melde("hinweis" if aus else "info" if offen else "fertig", text)

    def _plan_hin(self):
        s = self.stand
        alben, neu = self._gewaehlt()
        nicht, ungelesen = ue.summen(s)["aus"], len(s["online"]) + len(s["unlesbar"])
        if not s["fotos"] and not s["online"]:
            return self.melde("hinweis", T("plan", "keine_fotos"))
        saetze = []
        if not s["alben"]:
            saetze.append(T("plan", "ohne_tag", fotos=W("foto", s["fotos"])))
        elif neu:
            saetze.append(T("plan", "mit_tag", mit=s["mit"], fotos=W("foto", s["fotos"])))
            saetze.append(T("plan", "nimmt", fotos=W("foto", neu), alben=W("album", alben)))
        elif self._waehlbar():
            saetze.append(T("plan", "keins_gewaehlt"))
        else:
            saetze.append(T("plan", "nichts" if nicht or ungelesen else "alles_da"))
        if nicht:
            saetze.append(T("plan", "nicht", anzahl=nicht))
        if ungelesen:
            saetze.append(T("plan", "ungelesen", anzahl=ungelesen))
        lang = [a["name"] for a in s["alben"] if a["lang"]]
        if lang:
            saetze.append(T("plan", "lang", namen=", ".join(lang[:4]) + (" …" if len(lang) > 4 else "")))
        gelb = nicht or ungelesen or lang or any(a["unklar"] for a in s["alben"]) or not s["alben"]
        self.melde("hinweis" if gelb else "info" if neu or self._waehlbar() else "fertig", " ".join(saetze))

    def starten(self):
        if not self.zurueck:
            return self._los()
        fotos = {f for a in self._waehlbar() if a["gewaehlt"] for f, _t, _i in a["neu"]}
        return self.app.vorbereiten(self, lambda: self.app.platz_zeile(fotos), lambda platz: self._rueckfrage(platz) and self._los())

    def _los(self):
        stand = self.stand
        self.uebertraegt, self.da_vorher = True, ue.summen(stand)["da"]
        for a in stand["alben"]:
            a["dazu"] = 0
        if self.zurueck:
            self.melde("info", T("schreibt"))
            ordner = sicherung.ordner_finden()
            self.app.arbeiten(self, lambda melden, stopp: ue.schreiben_zurueck(stand, ordner, melden, stopp), self._geschrieben,
                              schreibt=True)
        else:
            self.melde("info", T("uebertraegt"))
            self.app.arbeiten(self, lambda melden, stopp: ue.uebertragen(stand, melden, stopp), self._uebertragen)

    def _rueckfrage(self, platz):
        """Nextcloud → Fotos: nur nach Rückfrage, denn hier ändern sich die Fotos."""
        gewaehlt = [a for a in self._waehlbar() if a["gewaehlt"]]
        fotos, namen = {f for a in gewaehlt for f, _t, _i in a["neu"]}, [a["name"] for a in gewaehlt]
        ordner = self.stand["ordner"]
        return S.rueckfrage(self.app.root, T("frage", "kopf", fotos=W("foto", len(fotos))), [
            ("ordner", (S.ordner_kurz(ordner), ordner)),
            ("punkte", [(True, n) for n in namen[:6]] + ([(True, "…")] if len(namen) > 6 else [])),
            ("sicherung", T("frage", "sicherung")), platz, ("klein", T("frage", "fotiqueta"))], T("frage", "ja"))

    def _geschrieben(self, _erg, fehler):
        s = self.stand
        dazu, fehl = sum(a["dazu"] for a in s["alben"]), sum(len(a["fehler"]) for a in s["alben"])
        text = T("geschrieben", tags=W("album_tag", dazu))
        if s.get("sicherung"):
            text += " " + T("rueckgaengig")
            self.app.fotos_geaendert(self)
        self._fertig(text, fehler, fehl, " " + T("uebrige") + " " + text)

    def _uebertragen(self, _erg, fehler):
        s = self.stand
        dazu, fehl = sum(a["dazu"] for a in s["alben"]), sum(len(a["fehler"]) for a in s["alben"])
        text = T("aufgenommen", fotos=W("foto", dazu), alben=W("album", sum(a["dazu"] > 0 for a in s["alben"])))
        if dazu or fehler:
            self.app.fotos_geaendert(self)
        if fehler and fehler != "gestoppt":
            self.stand = None                        # Stand am Server unbekannt -> erst wieder prüfen
        self._fertig(text, fehler, fehl, " " + T("nicht_fertig"))

    def _fertig(self, text, fehler, fehl, bei_abbruch):
        self.fortschritt.configure(text=sprache.text("allgemein", "gestoppt") if fehler == "gestoppt" else T("abgebrochen") if fehler
                                   else sprache.text("allgemein", "fertig"))
        if fehler == "gestoppt":
            return self.melde("hinweis", T("gestoppt_text", text=text))
        if fehler:
            return self.melde("fehler", fehler + ("" if isinstance(fehler, ue.Programmfehler) else bei_abbruch))
        self.balken["value"] = self.balken["maximum"]
        if fehl:
            return self.melde("fehler", text + " " + T("fehl", fotos=W("foto", fehl)))
        nicht = 0 if self.zurueck else ue.summen(self.stand)["aus"]
        self.melde("hinweis" if nicht else "fertig", T("fertig_text", text=text) + (
            " " + T("ausgelassen_wurden", anzahl=nicht) if nicht else ""))

    # ---- Bericht und Liste -----------------------------------------------------------------------------------------
    def kopieren(self):
        self.clipboard_clear()
        self.clipboard_append(ue.bericht(self.stand, self.meldung_text))
        self.k_bericht.configure(text=T("kopiert"))
        self.after(1500, lambda: self.k_bericht.configure(text=T("bericht")))

    def liste_zeigen(self):
        """Eigenes Fenster genau über dem Hauptfenster, nur eines (Designregel von Fotiqueta)."""
        px = S.px
        if self.listenfenster and self.listenfenster.winfo_exists():
            self.listenfenster.destroy()
        f = self.listenfenster = tk.Toplevel(self.app.root, bg=S.BG)
        f.title(T("liste", "titel", ordner=self.stand["ordner"]))
        f.geometry(self.app.root.geometry())
        kopf = tk.Frame(f, bg=S.KARTE, highlightthickness=1, highlightbackground=S.RAND, highlightcolor=S.RAND)
        kopf.pack(fill="x")
        S.marke(kopf, T("liste", "kopf"), sprache.text("allgemein", "titel"), "logo_klein", 15).pack(side="left", padx=px(14), pady=px(8))
        eintraege = ue.auffaellig(self.stand)
        k = S.karte(f, T("liste", "karte", eintraege=W("eintrag", len(eintraege))), None, T("liste", "zurueck" if self.zurueck else "hin"))
        k.pack(fill="both", expand=True, padx=px(10), pady=px(10))
        unten = tk.Frame(k.innen, bg=S.KARTE)
        unten.pack(side="bottom", fill="x", pady=(px(8), 0))
        ttk.Button(unten, text=sprache.text("allgemein", "schliessen"), command=f.destroy).pack(side="right")
        t = ttk.Treeview(k.innen, columns=("foto", "album", "grund"), show="headings", selectmode="browse")
        for s, b in (("foto", 440), ("album", 200), ("grund", 260)):
            t.heading(s, text=T("liste", s), anchor="w")
            t.column(s, width=px(b), anchor="w")
        for foto, album, grund in eintraege:
            t.insert("", "end", values=(os.path.relpath(foto, self.stand["ordner"]), album, grund))
        rollen = ttk.Scrollbar(k.innen, orient="vertical", command=t.yview)
        t.configure(yscrollcommand=S.balken_bei_bedarf(rollen, t))
        t.pack(side="left", fill="both", expand=True)
        f.bind("<Escape>", lambda e: f.destroy())
        S.nach_vorne(f)
        f.focus_set()
        return f
