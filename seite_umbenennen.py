"""Nextcloud-Alben: Seite „Alben“ - alle Alben auflisten und umbenennen, in Nextcloud und in den Album-Tags der Fotos zugleich."""
import tkinter as tk
from tkinter import ttk

import sicherung
import sprache
import stil as S
import uebertragung as ue

T = sprache.bereich("umbenennen")
W = sprache.anzahl


class UmbenennenSeite(tk.Frame):
    schluessel = "alben"

    def __init__(self, eltern, app):
        super().__init__(eltern, bg=S.BG)
        self.app, self.stand, self.alben = app, None, []
        px = S.px
        S.seitenkopf(self, "album", T("titel"), T("unter")).pack(fill="x", padx=px(28), pady=(px(16), px(8)))
        self.karte = k = S.karte(self, T("karte", dienst=app.dienst()), T("hilfe"))
        k.pack(fill="both", expand=True, padx=px(24), pady=(0, px(16)))
        self.meldung = S.Meldung(k.innen)
        self.meldung.pack(fill="x", pady=(0, px(8)))
        self.fortschritt = tk.Label(k.innen, text=sprache.text("allgemein", "bereit"), font=(S.SCHRIFT, 9), fg=S.GRAU, bg=S.KARTE, anchor="w")
        self.fortschritt.pack(side="bottom", fill="x", pady=(px(2), 0))
        self.balken = ttk.Progressbar(k.innen, mode="determinate")
        self.balken.pack(side="bottom", fill="x", pady=(px(8), 0))
        r = tk.Frame(k.innen, bg=S.KARTE)
        r.pack(side="bottom", fill="x", pady=(px(10), 0))
        self.k_lesen = ttk.Button(r, text=T("einlesen"), command=self.einlesen)
        self.k_lesen.pack(side="left")
        self.k_stopp = ttk.Button(r, text=sprache.text("allgemein", "stoppen"), command=app.stoppen, style="Stopp.TButton")
        self.k_name = ttk.Button(r, text=T("umbenennen"), command=self.umbenennen)
        self.k_name.pack(side="right")
        self.name = tk.StringVar(self)
        self.feld = ttk.Entry(r, textvariable=self.name, font=(S.SCHRIFT, 10), width=38, style="Eingabe.TEntry")
        self.feld.hoechstens, self.feld.melden = S.NAME_HOECHSTENS, lambda text: self.meldung.setzen("hinweis", text)
        self.feld.pack(side="right", padx=px(8))
        self.feld.bind("<Return>", lambda e: self.k_name.invoke())
        self.vor = ttk.Label(r, text="✎ " + T("neuer_name"))
        self.vor.pack(side="right")
        self.name.trace_add("write", lambda *_: self.knoepfe())
        tabelle = tk.Frame(k.innen, bg=S.KARTE)
        tabelle.pack(fill="both", expand=True)
        self.liste = t = ttk.Treeview(tabelle, columns=("ober", "fotos", "wolke"), show="tree headings", height=3, selectmode="browse")
        for s, titel, b in (("#0", "album", 320), ("ober", "ober", 220), ("fotos", "fotos", 150), ("wolke", "wolke", 150)):
            rechts = s in ("fotos", "wolke")
            t.heading(s, text=T("spalten", titel, dienst=app.dienst()), anchor="e" if rechts else "w")
            t.column(s, width=px(b), minwidth=px(80), anchor="e" if rechts else "w", stretch=not rechts)
        rollen = ttk.Scrollbar(tabelle, orient="vertical", command=t.yview)
        t.configure(yscrollcommand=S.balken_bei_bedarf(rollen, t))
        t.pack(side="left", fill="both", expand=True)
        t.bind("<<TreeviewSelect>>", lambda e: self._gewaehlt())
        self.meldung.setzen("info", T("info"))

    # ---- Anzeige ---------------------------------------------------------------------------------------------------
    def sichtbar(self):
        """Wurde auf „Fotos → Nextcloud“ gerade geprüft, gilt dieselbe Liste auch hier."""
        anderer = self.app.seiten["hin"].stand
        if not self.stand and anderer and not self.app.laeuft:
            self._gelesen(anderer, None)
        self.knoepfe()

    def zeigen(self, wahl=None):
        self.liste.delete(*self.liste.get_children())
        self.alben = ue.albenliste(self.stand) if self.stand else []
        for nr, a in enumerate(self.alben):
            self.liste.insert("", "end", iid=str(nr), text=a["name"], values=(
                " › ".join((a["schluessel"] or "").split("/")[:-1]), ue.tausend(len(a["fotos"])) if a["fotos"] else "–",
                "–" if a["gesamt"] is None else ue.tausend(a["gesamt"])))
            if a["name"] == wahl:
                self.liste.selection_set(str(nr))
                self.liste.see(str(nr))
        if not self.liste.selection():
            self.name.set("")

    def _wahl(self):
        w = self.liste.selection()
        return self.alben[int(w[0])] if w and self.alben else None

    def _gewaehlt(self):
        a = self._wahl()
        if a and not self.app.laeuft:
            self.name.set(a["name"])
        self.knoepfe()

    def knoepfe(self):
        frei, a = not self.app.laeuft, self._wahl()
        hier = self.app.arbeitet is self
        bereit = bool(frei and a and self.name.get().strip() not in ("", a["name"]))
        geht, dienst = not self.app.nur_lesen(), self.app.dienst()     # Google Fotos (Takeout): nichts umbenennen
        S.an(self.k_lesen, frei and geht and self.app.ordner.get() and self.app.verbindungen.aktiv)
        self.karte.titel.configure(text=T("karte", dienst=dienst))
        self.liste.heading("wolke", text=T("spalten", "wolke", dienst=dienst))
        if not geht and not hier:
            text = T("nur_lesen", dienst=dienst)
            if self.meldung.text.cget("text") != text:
                self._nur_lesen_text = text
                self.meldung.setzen("hinweis", text)
        elif getattr(self, "_nur_lesen_text", None):
            self._nur_lesen_text = None
            self.meldung.setzen("info", T("info"))
        self.k_lesen.configure(style="TButton" if self.stand else "Primaer.TButton")
        S.an(self.feld, frei and a)
        S.an(self.k_name, bereit)
        self.k_name.configure(style="Primaer.TButton" if bereit else "TButton")
        S.an(self.k_stopp, not self.app.stopp.is_set())
        if hier and not self.k_stopp.winfo_manager():
            self.k_stopp.pack(side="left", padx=S.px(6))
        elif not hier:
            self.k_stopp.pack_forget()

    auffrischen = knoepfe

    def veraltet(self, grund=None):
        if self.stand or grund:
            self.stand = None
            self.zeigen()
            self.balken["value"] = 0
            self.fortschritt.configure(text=sprache.text("allgemein", "bereit"))
            self.meldung.setzen("info", (grund + " " if grund else "") + T("info"))
        self.knoepfe()

    def beginnt(self):
        self.balken["value"] = 0

    def fortschritt_zeigen(self, text, i, n):
        if n:
            self.balken.configure(maximum=n, value=i)
            text = sprache.text("allgemein", "von", text=text, i=i, n=n)
        self.fortschritt.configure(text=text)

    def wird_gestoppt(self):
        self.fortschritt.configure(text=sprache.text("allgemein", "wird_gestoppt"))

    # ---- Arbeit ----------------------------------------------------------------------------------------------------
    def einlesen(self):
        zugang = self.app.zugang()
        if not zugang:
            return
        self.stand = None
        self.zeigen()
        self.meldung.setzen("info", T("liest"))
        ordner = self.app.ordner.get()
        self.app.arbeiten(self, lambda melden, stopp: ue.pruefen(*zugang, ordner, self.app.konten, melden, stopp,
                                                                 self.app.verbunden_melden), self._gelesen)

    def _gelesen(self, stand, fehler):
        self.balken["value"] = 0
        self.fortschritt.configure(text=sprache.text("allgemein", "bereit"))
        if fehler:
            return self.meldung.setzen("hinweis" if fehler == "gestoppt" else "fehler", T("gestoppt") if fehler == "gestoppt" else fehler)
        self.stand = stand
        self.zeigen()
        if not self.alben:
            return self.meldung.setzen("hinweis", T("keine"))
        text = T("gelesen", alben=W("album", len(self.alben)))
        ungelesen = len(stand["online"]) + len(stand["unlesbar"])
        if ungelesen:
            text += " " + T("ungelesen", anzahl=ungelesen)
        self.meldung.setzen("hinweis" if ungelesen else "info", text)

    def umbenennen(self):
        a, stand = self._wahl(), self.stand
        try:
            name, schluessel, hinweis = ue.neuer_name(stand, a, self.name.get())
        except ue.at.TagFehler as e:
            return self.meldung.setzen("hinweis", str(e))
        return self.app.vorbereiten(self, lambda: (
            len(ue.oa.betroffen(stand["ordner"], a["schluessel"])) if schluessel else 0, self.app.platz_zeile(a["fotos"])),
            lambda erg: self._rueckfrage(stand, a, name, schluessel, hinweis, *erg))

    def _rueckfrage(self, stand, a, name, schluessel, hinweis, angaben, platz):
        n = len(a["fotos"])
        punkte = [(a["gesamt"] is not None, T("frage", "nc_ja" if a["gesamt"] is not None else "nc_nein")),
                  (bool(n), T("frage", "pc_ja", fotos=W("foto", n)) if n else T("frage", "pc_nein"))]
        if angaben:
            punkte.append((True, T("frage", "angaben", ordner=W("ordner", angaben))))
        zeilen = [("ordner", (S.ordner_kurz(stand["ordner"]), stand["ordner"])), ("punkte", punkte)]
        if hinweis:
            zeilen.append(("hinweis", hinweis))
        if n and (a["gesamt"] or 0) > n:
            zeilen.append(("hinweis", T("frage", "andere", gesamt=a["gesamt"], n=n)))
        if n:
            zeilen.append(("sicherung", T("frage", "sicherung")))
            zeilen.append(platz)
            zeilen.append(("klein", T("frage", "nur_ordner")))
        if not S.rueckfrage(self.app.root, T("frage", "kopf", alt=a["name"], neu=name), zeilen, T("frage", "ja")):
            return
        self.meldung.setzen("info", T("laeuft"))
        ordner = sicherung.ordner_finden()
        self.app.arbeiten(self, lambda melden, stopp: ue.umbenennen(stand, a, name, schluessel, ordner, melden, stopp),
                          lambda erg, fehler: self._umbenannt(a, name, schluessel, erg, fehler), schreibt=True)

    def _umbenannt(self, a, name, schluessel, erg, fehler):
        if fehler == "gestoppt":                     # beim Warten auf Fotiqueta gestoppt: Es wurde noch nichts geändert
            self.fortschritt.configure(text=sprache.text("allgemein", "gestoppt"))
            return self.meldung.setzen("hinweis", T("gestoppt_vorher"))
        self.fortschritt.configure(text=sprache.text("allgemein", "fertig") if erg and not erg["rest"] else T("nicht_fertig"))
        self.app.fotos_geaendert(self)               # die Prüfungen der anderen Seiten kennen noch den alten Namen
        if fehler:                                   # Stand unbekannt -> neu einlesen
            self.stand = None
            self.zeigen()
            return self.meldung.setzen("fehler", fehler + ("" if isinstance(fehler, ue.Programmfehler) else " " + T("nicht_geaendert"))
                                        + " " + T("neu_einlesen"))
        if not erg["rest"]:
            self.balken["value"] = self.balken["maximum"]
        teile = ([T("in_nextcloud")] if erg["nextcloud"] else []) + ([T("in_fotos", fotos=W("foto", erg["fotos"]))] if a["fotos"] else [])
        text = T("fertig", alt=a["name"], neu=name, wo=T("und").join(teile))
        if erg["angaben"]:
            text += " " + T("angaben", anzahl=erg["angaben"])
        if erg["rest"]:
            self.stand = None
            self.zeigen()
            grund = (" " + sprache.text("allgemein", "gestoppt") + "." if erg["abbruch"] == "gestoppt" else " " + erg["abbruch"]
                     if erg["abbruch"] else " " + T("grund", grund=erg["fehler"][0][1]) if erg["fehler"] else "")
            return self.meldung.setzen("hinweis" if erg["abbruch"] == "gestoppt" else "fehler", text + " " + T("rest", anzahl=erg["rest"])
                                       + grund + " " + T("fertigmachen", alt=a["name"], neu=name))
        self.stand = ue.umbenannt(self.stand, a, name, schluessel)
        self.zeigen(name)
        self.meldung.setzen("fertig", text)
