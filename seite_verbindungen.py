"""Nextcloud-Alben: Seite „Nextcloud-Verbindungen“ - mehrere Verbindungen anlegen, ändern, auswählen und entfernen."""
import tkinter as tk
from tkinter import ttk

import nc_schnittstelle as nc
import sprache
import stil as S
import tresor
import uebertragung as ue

T = sprache.bereich("verbindungen")


class VerbindungenSeite(tk.Frame):
    schluessel = "verbindungen"

    def __init__(self, eltern, app):
        super().__init__(eltern, bg=S.BG)
        self.app, self.kennung, self._laedt = app, None, False      # kennung None = neue Verbindung
        px = S.px
        S.seitenkopf(self, "wolke", T("titel"), T("unter")).pack(fill="x", padx=px(28), pady=(px(16), px(8)))
        k = S.karte(self, T("gespeichert_karte"))
        k.pack(fill="x", padx=px(24), pady=(0, px(6)))
        self.liste = t = ttk.Treeview(k.innen, columns=("server", "benutzer", "passwort"), show="tree headings", height=5,
                                      selectmode="browse", style="Haken.Treeview")
        for s, titel, b in (("#0", "name", 260), ("server", "server", 280), ("benutzer", "benutzer", 190), ("passwort", "passwort", 180)):
            t.heading(s, text=T("spalten", titel), anchor="w")
            t.column(s, width=px(b), minwidth=px(80), anchor="w")
        t.pack(fill="x")
        t.bind("<<TreeviewSelect>>", lambda e: self._gewaehlt())
        r = tk.Frame(k.innen, bg=S.KARTE)
        r.pack(fill="x", pady=(px(8), 0))
        self.k_verwenden = ttk.Button(r, text=T("verwenden"), command=self.verwenden)
        self.k_neu = ttk.Button(r, text=T("neu"), command=self.neu)
        self.k_weg = ttk.Button(r, text=T("entfernen"), command=self.entfernen, style="Gefahr.TButton")
        self.k_verwenden.pack(side="left")
        self.k_neu.pack(side="left", padx=px(6))
        self.k_weg.pack(side="left")

        self.karte = k = S.karte(self, T("bearbeiten"), T("hilfe"))
        k.pack(fill="x", padx=px(24))
        g = tk.Frame(k.innen, bg=S.KARTE)
        g.pack(fill="x")
        g.columnconfigure(1, weight=1, minsize=px(320))
        g.columnconfigure(2, weight=1)
        self.name, self.server, self.benutzer, self.passwort = (tk.StringVar(self) for _ in range(4))
        self.merken = tk.BooleanVar(self)
        self.felder = []
        for i, (titel, var) in enumerate((("name", self.name), ("server", self.server), ("benutzer", self.benutzer),
                                          ("passwort", self.passwort))):
            hilfe = T("feld_hilfe", titel)
            ttk.Label(g, text=T("felder", titel)).grid(row=i, column=0, sticky="w", pady=px(3))
            e = ttk.Entry(g, textvariable=var, font=(S.SCHRIFT, 9), show="•" if var is self.passwort else "")
            e.grid(row=i, column=1, sticky="ew", padx=px(10))
            ttk.Label(g, text=hilfe, foreground=S.GRAU).grid(row=i, column=2, sticky="w")
            e.hoechstens = S.NAME_HOECHSTENS if var is self.name else S.EINFUEGEN_HOECHSTENS
            e.melden = lambda text: self.meldung.setzen("hinweis", text)
            self.felder.append(e)
        z = tk.Frame(g, bg=S.KARTE)
        z.grid(row=4, column=1, sticky="w", padx=px(10), pady=(px(4), 0))
        self.k_merken = ttk.Checkbutton(z, text=T("merken"), variable=self.merken)
        self.k_merken.pack(side="left")
        S.frage(z, T("hilfe_merken")).pack(side="left", padx=px(8))
        ttk.Label(g, text=T("verschluesselt"), foreground=S.GRAU).grid(row=4, column=2, sticky="w", pady=(px(4), 0))
        self.meldung = S.Meldung(k.innen)
        self.meldung.pack(fill="x", pady=(px(10), 0))
        r = tk.Frame(k.innen, bg=S.KARTE)
        r.pack(fill="x", pady=(px(10), 0))
        self.k_speichern = ttk.Button(r, text=T("speichern"), command=self.speichern, style="Primaer.TButton")
        self.k_verwerfen = ttk.Button(r, text=T("verwerfen"), command=lambda: self._laden(self.kennung))
        self.k_speichern.pack(side="left")
        self.k_verwerfen.pack(side="left", padx=px(6))
        for var in (self.name, self.server, self.benutzer, self.passwort, self.merken):
            var.trace_add("write", lambda *_: None if self._laedt else self.knoepfe())
        self._laden(app.verbindungen.aktiv_id)

    # ---- Anzeige ---------------------------------------------------------------------------------------------------
    def zeigen(self):
        v_ = self.app.verbindungen
        self.liste.delete(*self.liste.get_children())
        for v in v_.liste:
            pw = T("pw", "gemerkt" if v["merken"] else "bis_schliessen" if v_.passwort(v["id"]) else "fehlt")
            self.liste.insert("", "end", iid=v["id"], text=v["name"], image=S.bild("voll" if v["id"] == v_.aktiv_id else "leer") or "",
                              values=(v["server"].replace("https://", ""), v["benutzer"], pw))
        if self.kennung and self.liste.exists(self.kennung):
            self.liste.selection_set(self.kennung)

    def _laden(self, kennung, meldung=True):
        v = self.app.verbindungen.nach_id(kennung)
        self.kennung, self._laedt = v["id"] if v else None, True
        self.name.set(v["name"] if v else "")
        self.server.set(v["server"] if v else "")
        self.benutzer.set(v["benutzer"] if v else "")
        self.passwort.set(self.app.verbindungen.passwort(kennung) if v else "")
        self.merken.set(v["merken"] if v else False)
        self._laedt = False
        self.karte.titel.configure(text=T("bearbeiten" if v else "neue"))
        self.zeigen()
        if not v:
            self.liste.selection_set(())
        if meldung:
            if v and not self.passwort.get():
                self.meldung.setzen("hinweis", T("pw_fehlt"))
            else:
                self.meldung.setzen("info", T("erst_nach_pruefen"))
        self.knoepfe()

    def _geaendert(self):
        v = self.app.verbindungen.nach_id(self.kennung)
        werte = (self.name.get().strip(), self.server.get().strip(), self.benutzer.get().strip(), self.passwort.get().strip(), self.merken.get())
        alt = (v["name"], v["server"], v["benutzer"], self.app.verbindungen.passwort(v["id"]), v["merken"]) if v else ("", "", "", "", False)
        return werte != alt

    def knoepfe(self):
        frei, v_ = not self.app.laeuft, self.app.verbindungen
        voll = all(x.get().strip() for x in (self.server, self.benutzer, self.passwort))
        S.an(self.k_verwenden, frei and self.kennung and self.kennung != v_.aktiv_id)
        self.k_verwenden.configure(style="Primaer.TButton" if self.kennung and self.kennung != v_.aktiv_id else "TButton")
        S.an(self.k_neu, frei)
        S.an(self.k_weg, frei and self.kennung)
        S.an(self.k_speichern, frei and voll)
        S.an(self.k_verwerfen, frei and self._geaendert())
        for e in self.felder:
            S.an(e, frei)
        S.an(self.k_merken, frei and tresor.verfuegbar())

    def auffrischen(self):
        self.zeigen()
        self.knoepfe()

    def sichtbar(self):
        if not self._geaendert() or self.kennung is None and not self.name.get() + self.server.get() + self.benutzer.get():
            self._laden(self.app.verbindungen.aktiv_id)

    def passwort_fehlt(self):
        """Aufruf von außen: aktive Verbindung zeigen und ins Passwortfeld springen"""
        self._laden(self.app.verbindungen.aktiv_id)
        self.felder[3 if self.kennung else 1].focus_set()

    # ---- Aktionen --------------------------------------------------------------------------------------------------
    def _gewaehlt(self):
        wahl = self.liste.selection()
        if wahl and wahl[0] != self.kennung:
            if self.app.laeuft:
                return self.zeigen()
            self._laden(wahl[0])

    def neu(self):
        self._laden(None)
        self.felder[0].focus_set()

    def verwenden(self):
        self.app.verbindung_waehlen(self.kennung)
        self._laden(self.kennung, meldung=False)
        self.meldung.setzen("fertig", T("arbeitet_mit", name=self.app.verbindungen.aktiv["name"]))

    def speichern(self):
        v_ = self.app.verbindungen
        try:
            server = nc.server_adresse(self.server.get())
        except nc.NcFehler as e:
            return self.meldung.setzen("fehler", str(e))
        benutzer, passwort = self.benutzer.get().strip(), self.passwort.get().strip()
        doppelt = v_.doppelt(server, benutzer, self.kennung)
        if doppelt:
            return self.meldung.setzen("hinweis", T("doppelt", name=doppelt["name"]))
        name = " ".join(self.name.get().split()) or server.split("://")[1]
        if len(name) > S.NAME_HOECHSTENS:
            return self.meldung.setzen("hinweis", T("zu_lang", zeichen=len(name), grenze=S.NAME_HOECHSTENS))
        if v_.freier_name(name, self.kennung) != name:
            return self.meldung.setzen("hinweis", T("name_da"))
        werte = (name, server, benutzer, passwort, self.merken.get())
        self.meldung.setzen("info", T("prueft"))
        self.app.arbeiten(self, lambda melden, stopp: ue.verbinden(server, benutzer, passwort),
                          lambda erg, fehler: self._geprueft(werte, erg, fehler))

    def _geprueft(self, werte, erg, fehler):
        if fehler:
            if self.kennung and self.kennung == self.app.verbindungen.aktiv_id and not self._geaendert():
                self.app.verbunden(None, True)
            return self.meldung.setzen("fehler", fehler + " " + T("nichts_gespeichert"))
        v, ok = self.app.verbindungen.aufnehmen(self.kennung, *werte)
        if v["id"] == self.app.verbindungen.aktiv_id:
            self.app.verbindung_geaendert(erg[1])
        self._laden(v["id"], meldung=False)
        text = T("gespeichert", version=erg[1], alben=sprache.anzahl("album", len(erg[2])))
        if not ok:
            return self.meldung.setzen("hinweis", text + " " + T("windows_nicht"))
        text += " " + T("pw_verschluesselt" if v["merken"] else "pw_bis")
        if v["id"] != self.app.verbindungen.aktiv_id:
            text += " " + T("mit_verwenden")
        self.meldung.setzen("fertig", text)

    def entfernen(self):
        v = self.app.verbindungen.nach_id(self.kennung)
        if not S.rueckfrage(self.app.root, T("frage", "kopf", name=v["name"]), [
                ("text", T("frage", "nur_hier")), ("sicherung", T("frage", "bleiben")), ("klein", T("frage", "selbst"))], T("frage", "ja"),
                knopf="Gefahr.TButton", stufe="gelb"):
            return
        war_aktiv = self.kennung == self.app.verbindungen.aktiv_id
        ok = self.app.verbindungen.entfernen(self.kennung)
        if war_aktiv:
            self.app.verbindung_geaendert()
        self.app.auffrischen()
        self._laden(self.app.verbindungen.aktiv_id, meldung=False)
        self.meldung.setzen("fertig" if ok else "hinweis", T("entfernt" if ok else "entfernt_pw"))
