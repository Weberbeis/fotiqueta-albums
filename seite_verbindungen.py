"""Fotiqueta Albums: Seite „Verbindungen“ - mehrere Verbindungen anlegen, ändern, auswählen und entfernen.
Neu angelegt wird nur Nextcloud (Server, Benutzer, App-Passwort): Google-Exporte und Album-ZIPs wählt man direkt im
Import-Assistenten, sie brauchen keine Verbindung. Früher gespeicherte Verbindungen zu einem Takeout-Export oder Album-Ordner
(nur ein Pfad, nur lesen) bleiben gültig und lassen sich ändern und entfernen; ihr Dienst steht dann fest."""
import os
import tkinter as tk
from tkinter import filedialog, ttk

import nc_schnittstelle as nc
import sprache
import stil as S
import tresor
import uebertragung as ue
import verbindungen as vb

T = sprache.bereich("verbindungen")
NEU = ("nextcloud",)                                 # nur dafür gibt es neue Verbindungen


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
        self.art = tk.StringVar(self, "nextcloud")
        self.felder, self.nur_nextcloud = [], []            # Zeilen, die es bei Takeout nicht gibt
        zeilen = (("name", self.name, 0), ("server", self.server, 2), ("benutzer", self.benutzer, 3), ("passwort", self.passwort, 4))
        for titel, var, i in zeilen:
            l = ttk.Label(g, text=T("felder", titel))
            l.grid(row=i, column=0, sticky="w", pady=px(3))
            e = ttk.Entry(g, textvariable=var, font=(S.SCHRIFT, 9), show="•" if var is self.passwort else "")
            e.grid(row=i, column=1, sticky="ew", padx=px(10))
            h = ttk.Label(g, text=T("feld_hilfe", titel), foreground=S.GRAU)
            h.grid(row=i, column=2, sticky="w")
            e.hoechstens = S.NAME_HOECHSTENS if var is self.name else S.EINFUEGEN_HOECHSTENS
            e.melden = lambda text: self.meldung.setzen("hinweis", text)
            self.felder.append(e)
            if titel == "server":
                self.server_titel, self.server_hilfe = l, h
            elif titel != "name":
                self.nur_nextcloud += [l, e, h]
        art_titel = ttk.Label(g, text=T("felder", "art"))    # Zeile „Dienst“: nur bei früheren Verbindungen ohne Anmeldung
        art_titel.grid(row=1, column=0, sticky="w", pady=px(3))
        self.k_art = ttk.Combobox(g, state="readonly", font=(S.SCHRIFT, 9))
        self.k_art.grid(row=1, column=1, sticky="ew", padx=px(10))
        self.k_art.bind("<<ComboboxSelected>>", lambda e: self.art.set(self._arten()[self.k_art.current()]))
        for rad in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.k_art.bind(rad, lambda e: "break")
        art_hilfe = ttk.Label(g, text=T("feld_hilfe", "art"), foreground=S.GRAU)
        art_hilfe.grid(row=1, column=2, sticky="w")
        self.art_zeile = (art_titel, self.k_art, art_hilfe)
        self.export_knoepfe = tk.Frame(g, bg=S.KARTE)             # bei Takeout statt der Hilfe neben dem Pfad
        self.k_export_ordner = ttk.Button(self.export_knoepfe, text=T("export_ordner"), command=lambda: self._export_waehlen(False))
        self.k_export_zip = ttk.Button(self.export_knoepfe, text=T("export_zip"), command=lambda: self._export_waehlen(True))
        self.k_export_ordner.pack(side="left")
        self.k_export_zip.pack(side="left", padx=(px(6), 0))
        z = tk.Frame(g, bg=S.KARTE)
        z.grid(row=5, column=1, sticky="w", padx=px(10), pady=(px(4), 0))
        self.k_merken = ttk.Checkbutton(z, text=T("merken"), variable=self.merken)
        self.k_merken.pack(side="left")
        S.frage(z, T("hilfe_merken")).pack(side="left", padx=px(8))
        v_text = ttk.Label(g, text=T("verschluesselt"), foreground=S.GRAU)
        v_text.grid(row=5, column=2, sticky="w", pady=(px(4), 0))
        self.nur_nextcloud += [z, v_text]
        self.hilfe_text = ttk.Label(k.innen, text=T("hilfe_takeout"), foreground=S.GRAU, wraplength=px(760), justify="left")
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
        self.art.trace_add("write", lambda *_: self._art_zeigen())
        self._laden(app.verbindungen.aktiv_id)

    # ---- Anzeige ---------------------------------------------------------------------------------------------------
    def zeigen(self):
        v_ = self.app.verbindungen
        self.liste.delete(*self.liste.get_children())
        for v in v_.liste:
            if v["art"] in vb.OHNE_PASSWORT:
                pw, ort, wer = T("pw", "keins"), v["server"], "–"
            else:
                pw = T("pw", "gemerkt" if v["merken"] else "bis_schliessen" if v_.passwort(v["id"]) else "fehlt")
                ort, wer = v["server"].replace("https://", ""), v["benutzer"]
            self.liste.insert("", "end", iid=v["id"], text=v["name"], image=S.bild("voll" if v["id"] == v_.aktiv_id else "leer") or "",
                              values=(ort, wer, pw))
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
        self.art.set(v["art"] if v else "nextcloud")
        self._laedt = False
        self.karte.titel.configure(text=T("bearbeiten" if v else "neue"))
        self.zeigen()
        if not v:
            self.liste.selection_set(())
        if meldung:
            if v and not self._takeout() and not self.passwort.get():
                self.meldung.setzen("hinweis", T("pw_fehlt"))
            else:
                self.meldung.setzen("info", T("erst_nach_pruefen"))
        self.knoepfe()

    def _geaendert(self):
        v = self.app.verbindungen.nach_id(self.kennung)
        werte = (self.name.get().strip(), self.server.get().strip(), self.benutzer.get().strip(), self.passwort.get().strip(),
                 self.merken.get(), self.art.get())
        alt = (v["name"], v["server"], v["benutzer"], self.app.verbindungen.passwort(v["id"]), v["merken"], v["art"]) if v \
            else ("", "", "", "", False, "nextcloud")
        return werte != alt

    def _takeout(self):
        """Dienst ohne Anmeldung (Takeout, Album-ZIPs): nur ein Ordner oder eine ZIP-Datei am PC"""
        return self.art.get() in vb.OHNE_PASSWORT

    def _art_text(self, schluessel, art=None):
        """Text des Dienstes: „…_zipalben“ bei Album-ZIPs, sonst der Takeout-Text"""
        return schluessel + "_zipalben" if (art or self.art.get()) == "zipalben" else schluessel

    def _arten(self):
        """Dienste zur Auswahl: Nextcloud; bei einer früheren Verbindung ohne Anmeldung nur deren Dienst"""
        return NEU if self.art.get() in NEU else (self.art.get(),)

    def _art_zeigen(self):
        """Felder passend zum Dienst: Nextcloud mit Server, Benutzer und Passwort, Takeout nur mit dem Export, Album-ZIPs nur
        mit dem Ordner der Alben"""
        takeout, zips = self._takeout(), self.art.get() == "zipalben"
        arten = self._arten()
        self.k_art.configure(values=[T("arten", a) for a in arten])
        self.k_art.current(arten.index(self.art.get()))
        for w in self.art_zeile:                     # eine Auswahl mit nur „Nextcloud“ sagt nichts
            (w.grid if takeout else w.grid_remove)()
        self.server_titel.configure(text=T("felder", "zipalben" if zips else "export" if takeout else "server"))
        self.hilfe_text.configure(text=T("hilfe_zipalben" if zips else "hilfe_takeout"))
        for w in self.nur_nextcloud:
            (w.grid_remove if takeout else w.grid)()
        if takeout:
            self.server_hilfe.grid_remove()
            self.export_knoepfe.grid(row=2, column=2, sticky="w")
            self.hilfe_text.pack(fill="x", pady=(S.px(8), 0), before=self.meldung)
        else:
            self.export_knoepfe.grid_remove()
            self.server_hilfe.grid()
            self.hilfe_text.pack_forget()
        if not self._laedt:
            self.knoepfe()

    def _export_waehlen(self, zip_datei):
        start = self.server.get().strip()
        start = start if os.path.isdir(start) else os.path.dirname(start) if start else os.path.expanduser("~")
        if zip_datei:
            p = filedialog.askopenfilename(parent=self.app.root, title=T(self._art_text("export_waehlen")), initialdir=start,
                                           filetypes=[("ZIP", "*.zip"), ("*", "*")])
        else:
            p = filedialog.askdirectory(parent=self.app.root, title=T(self._art_text("export_waehlen")), initialdir=start,
                                        mustexist=True)
        if p:
            self.server.set(os.path.normpath(p))

    def knoepfe(self):
        frei, v_ = not self.app.laeuft, self.app.verbindungen
        voll = all(x.get().strip() for x in ((self.server,) if self._takeout() else (self.server, self.benutzer, self.passwort)))
        S.an(self.k_verwenden, frei and self.kennung and self.kennung != v_.aktiv_id)
        self.k_verwenden.configure(style="Primaer.TButton" if self.kennung and self.kennung != v_.aktiv_id else "TButton")
        S.an(self.k_neu, frei)
        S.an(self.k_weg, frei and self.kennung)
        S.an(self.k_speichern, frei and voll)
        S.an(self.k_verwerfen, frei and self._geaendert())
        for e in self.felder:
            S.an(e, frei)
        S.an(self.k_merken, frei and tresor.verfuegbar())
        S.an(self.k_art, frei)
        self.k_art.configure(state="readonly" if frei else "disabled")
        for k_ in (self.k_export_ordner, self.k_export_zip):
            S.an(k_, frei)

    def auffrischen(self):
        self.zeigen()
        self.knoepfe()

    def sichtbar(self):
        if not self._geaendert() or self.kennung is None and not self.name.get() + self.server.get() + self.benutzer.get():
            self._laden(self.app.verbindungen.aktiv_id)

    def passwort_fehlt(self):
        """Aufruf von außen: aktive Verbindung zeigen und ins Passwortfeld springen"""
        self._laden(self.app.verbindungen.aktiv_id)
        self.felder[3 if self.kennung and not self._takeout() else 1].focus_set()

    # ---- Aktionen --------------------------------------------------------------------------------------------------
    def _gewaehlt(self):
        wahl = self.liste.selection()
        if wahl and wahl[0] != self.kennung:
            if self.app.laeuft:
                return self.zeigen()
            self._laden(wahl[0])

    def neu(self, art=None, danach=None):
        """Neue Verbindung. art = gleich diesen Dienst vorwählen; danach = Menüeintrag, der nach dem Speichern mit der neuen
        Verbindung gezeigt wird (z. B. „google“, wenn man über „Google → Fotos“ kam)."""
        self._laden(None)
        if art in NEU:
            self.art.set(art)
        self._danach = danach
        self.felder[1 if art in vb.OHNE_PASSWORT else 0].focus_set()

    def verwenden(self):
        self.app.verbindung_waehlen(self.kennung)
        self._laden(self.kennung, meldung=False)
        self.meldung.setzen("fertig", T("arbeitet_mit", name=self.app.verbindungen.aktiv["name"]))

    def speichern(self):
        v_, art = self.app.verbindungen, self.art.get()
        if self._takeout():
            server, benutzer, passwort = os.path.normpath(os.path.expanduser(self.server.get().strip())), "", ""
            standard = os.path.basename(server)
        else:
            try:
                server = nc.server_adresse(self.server.get())
            except nc.NcFehler as e:
                return self.meldung.setzen("fehler", str(e))
            benutzer, passwort = self.benutzer.get().strip(), self.passwort.get().strip()
            standard = server.split("://")[1]
        doppelt = v_.doppelt(server, benutzer, self.kennung, art)
        if doppelt:
            return self.meldung.setzen("hinweis", T("doppelt", name=doppelt["name"]))
        name = " ".join(self.name.get().split()) or standard
        if len(name) > S.NAME_HOECHSTENS:
            return self.meldung.setzen("hinweis", T("zu_lang", zeichen=len(name), grenze=S.NAME_HOECHSTENS))
        if v_.freier_name(name, self.kennung) != name:
            return self.meldung.setzen("hinweis", T("name_da"))
        werte = (name, server, benutzer, passwort, self.merken.get() and art not in vb.OHNE_PASSWORT)
        self.meldung.setzen("info", T("prueft"))
        self.app.arbeiten(self, lambda melden, stopp: ue.verbinden(server, benutzer, passwort, art, (), melden, stopp),
                          lambda erg, fehler: self._geprueft(werte, erg, fehler, art))

    def _geprueft(self, werte, erg, fehler, art="nextcloud"):
        if fehler:
            if self.kennung and self.kennung == self.app.verbindungen.aktiv_id and not self._geaendert():
                self.app.verbunden(None, True)
            return self.meldung.setzen("fehler", fehler + " " + T("nichts_gespeichert"))
        v, ok = self.app.verbindungen.aufnehmen(self.kennung, *werte, art=art)
        danach, self._danach = getattr(self, "_danach", None), None
        if danach and ok:                            # über „Google → Fotos“ gekommen: gleich damit weiter
            self.app.verbindung_waehlen(v["id"])
            return self.app.zeige(danach)
        if v["id"] == self.app.verbindungen.aktiv_id:
            self.app.verbindung_geaendert(erg[1])
        self._laden(v["id"], meldung=False)
        if art in vb.OHNE_PASSWORT:
            text = T("gespeichert_zipalben" if art == "zipalben" else "gespeichert_takeout",
                     alben=sprache.anzahl("album", len(erg[2])))
            hinweise = list(getattr(erg[0], "hinweise", []))      # z. B. „OneDrive_1_….zip bitte umbenennen“
            if v["id"] != self.app.verbindungen.aktiv_id:
                text += " " + T("mit_verwenden")
            return self.meldung.setzen("fertig" if ok and not hinweise else "hinweis", " ".join([text, *hinweise]))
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
                ("text", T("frage", "nur_hier")), *([("sicherung", T("frage", "bleiben_" + v["art"]))] if v["art"] in vb.OHNE_PASSWORT else
                                                    [("sicherung", T("frage", "bleiben")), ("klein", T("frage", "selbst"))])], T("frage", "ja"),
                knopf="Gefahr.TButton", stufe="gelb"):
            return
        war_aktiv = self.kennung == self.app.verbindungen.aktiv_id
        ok = self.app.verbindungen.entfernen(self.kennung)
        if war_aktiv:
            self.app.verbindung_geaendert()
        self.app.auffrischen()
        self._laden(self.app.verbindungen.aktiv_id, meldung=False)
        self.meldung.setzen("fertig" if ok else "hinweis", T("entfernt" if ok else "entfernt_pw"))
