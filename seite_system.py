"""Nextcloud-Alben: Seite „Technik & System“ - Pfade, Verknüpfungen, Version."""
import os
import tkinter as tk
from tkinter import filedialog, ttk

import album_tags as at
import merker
import sicherung
import sprache
import stil as S
import uebertragung as ue
import verknuepfung

T = sprache.bereich("system")
VERKNUEPFUNGEN = {"Desktop": "desktop", "Startmenü": "startmenue"}     # Name in verknuepfung.py -> Schlüssel der Texte
# Abgleich-Einträge, die man im Menü abwählen kann (Nutzer 21.12.2026 Import, 22.12.2026 auch Export); einer bleibt immer
AUSBLENDBAR = ("zurueck", "hin")
GRUPPEN = (("menue_import", ("zurueck",)), ("menue_export", ("hin",)))


class SystemSeite(tk.Frame):
    schluessel = "system"

    def __init__(self, eltern, app):
        super().__init__(eltern, bg=S.BG)
        self.app = app
        px = S.px
        S.seitenkopf(self, "zahnrad", T("titel"), T("unter")).pack(fill="x", padx=px(28), pady=(px(16), px(8)))
        k = S.karte(self, T("pfade"))
        k.pack(fill="x", padx=px(24), pady=(0, px(6)))
        g = k.innen
        g.columnconfigure(1, weight=1)
        self.exiftool, self.sicherung, self.einstellungen = (tk.StringVar(self) for _ in range(3))
        for i, (titel, var) in enumerate((("exiftool", self.exiftool), ("sicherungsordner", self.sicherung),
                                          ("einstellungen", self.einstellungen))):
            ttk.Label(g, text=T(titel)).grid(row=i, column=0, sticky="w", pady=px(3))
            ttk.Entry(g, textvariable=var, state="readonly", font=(S.SCHRIFT, 9)).grid(row=i, column=1, sticky="ew", padx=px(8))
        self.k_exif = ttk.Button(g, text=sprache.text("allgemein", "durchsuchen"), command=self.exiftool_waehlen)
        self.k_exif.grid(row=0, column=2, sticky="ew", pady=px(2))
        self.k_standard = ttk.Button(g, text=T("standard"), command=self.exiftool_standard)
        self.k_standard.grid(row=0, column=3, sticky="ew", padx=(px(4), 0))
        self.k_sich_wahl = ttk.Button(g, text=sprache.text("allgemein", "durchsuchen"), command=self.sicherung_waehlen)
        self.k_sich_wahl.grid(row=1, column=2, sticky="ew", pady=px(2))
        self.k_sich = ttk.Button(g, text=T("oeffnen"), command=lambda: S.ordner_oeffnen(self.sicherung.get()))
        self.k_sich.grid(row=1, column=3, sticky="ew", padx=(px(4), 0))
        self.k_einst = ttk.Button(g, text=T("oeffnen"), command=lambda: S.ordner_oeffnen(self.einstellungen.get()))
        self.k_einst.grid(row=2, column=2, sticky="ew", pady=px(2))

        k = S.karte(self, T("programm"))
        k.pack(fill="x", padx=px(24))
        r = tk.Frame(k.innen, bg=S.KARTE)
        r.pack(fill="x", pady=(0, px(8)))
        ttk.Label(r, text=T("sprache")).pack(side="left", padx=(0, px(10)))
        self.sprachen = sprache.namen()
        self.sprachwahl = ttk.Combobox(r, state="readonly", font=(S.SCHRIFT, 9), width=14, values=[n for _k, n in self.sprachen])
        self.sprachwahl.set(dict(self.sprachen).get(sprache.SPRACHE, sprache.SPRACHE))
        self.sprachwahl.bind("<<ComboboxSelected>>", self.sprache_gewaehlt)
        for rad in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.sprachwahl.bind(rad, lambda e: "break")
        self.sprachwahl.pack(side="left")
        ttk.Label(r, text=T("sprache_neustart"), foreground=S.GRAU).pack(side="left", padx=px(10))
        r = tk.Frame(k.innen, bg=S.KARTE)
        r.pack(fill="x")
        ttk.Label(r, text=T("verknuepfungen")).pack(side="left", padx=(0, px(10)))
        self.k_verknuepfung = {}
        for name, schl in VERKNUEPFUNGEN.items():
            b = ttk.Button(r, width=max(len(T(schl, "anlegen")), len(T(schl, "entfernen"))) + 2,
                           command=lambda n=name: self.verknuepfung_umschalten(n))
            b.pack(side="left", padx=(0, px(6)))
            self.k_verknuepfung[name] = b
        # Nutzer 21.12.2026: Import-Einträge, die man nie verwendet, im Menü ausblenden
        self.menue_an = {}
        m = tk.Frame(k.innen, bg=S.KARTE)                  # eine Tabelle: die Spalte der Beschriftung passt sich der Sprache an
        m.pack(fill="x", pady=(px(8), 0))
        for zeile, (text, schluessel) in enumerate(GRUPPEN):
            ttk.Label(m, text=T(text)).grid(row=zeile, column=0, sticky="w", padx=(0, px(10)), pady=px(2))
            r = tk.Frame(m, bg=S.KARTE)
            r.grid(row=zeile, column=1, sticky="w")
            for schl in schluessel:
                var = tk.BooleanVar(self, value=schl not in self.app.menue_aus())
                ttk.Checkbutton(r, text=self.app._menuetitel(schl), variable=var,
                                command=lambda s_=schl: self.menue_gewaehlt(s_)).pack(side="left", padx=(0, px(14)))
                self.menue_an[schl] = var
        ttk.Label(k.innen, text=T("menue_hinweis"), foreground=S.GRAU).pack(anchor="w", pady=(px(4), 0))
        self.hinweis = tk.Label(k.innen, font=(S.SCHRIFT, 9), fg=S.GRAU, bg=S.KARTE, anchor="w", justify="left")
        self.hinweis.pack(fill="x", pady=(px(8), 0))
        self.version = tk.Label(k.innen, text=T("version", version=ue.VERSION.split()[-1]), font=(S.SCHRIFT, 9), fg=S.GRAU, bg=S.KARTE, anchor="w")
        self.version.pack(
            fill="x", pady=(px(8), 0))

    def sichtbar(self):
        self.hinweis.configure(text="" if self.app.exe else T("nur_exe"), fg=S.GRAU)
        self.auffrischen()

    def auffrischen(self):
        self.exiftool.set((at.EXIFTOOL or [at.exiftool_finden() or ""])[0] or T("nicht_gefunden"))
        self.sicherung.set(sicherung.ordner_finden())
        self.einstellungen.set(os.path.dirname(merker.DATEI))
        self.knoepfe()

    def knoepfe(self):
        S.an(self.k_exif, not self.app.laeuft)
        S.an(self.k_standard, not self.app.laeuft and merker.lesen().get("exiftool"))
        S.an(self.k_sich_wahl, not self.app.laeuft)
        S.an(self.k_sich, os.path.isdir(self.sicherung.get()))
        S.an(self.k_einst, os.path.isdir(self.einstellungen.get()))
        for name, b in self.k_verknuepfung.items():
            da = bool(self.app.exe) and verknuepfung.vorhanden(name, self.app.exe)
            b.configure(text=T(VERKNUEPFUNGEN[name], "entfernen" if da else "anlegen"))
            S.an(b, self.app.exe)

    # ---- ExifTool --------------------------------------------------------------------------------------------------
    def exiftool_waehlen(self):
        p = filedialog.askopenfilename(parent=self.app.root, title=T("exiftool_waehlen"), filetypes=[("ExifTool", "exiftool.exe")])
        if not p:
            return
        alt, at.EXIFTOOL = at.EXIFTOOL, [os.path.normpath(p)]
        if not at.version():
            at.EXIFTOOL = alt
            self.hinweis.configure(text=T("kein_exiftool"), fg=S.ROT)
            return
        merker.merken("exiftool", at.EXIFTOOL[0])
        self.hinweis.configure(text=T("exiftool_ok"), fg=S.GRAU)
        self.app.exiftool_pruefen()
        self.auffrischen()

    def exiftool_standard(self):
        merker.merken("exiftool", "")
        at.EXIFTOOL = None
        self.app.exiftool_pruefen()
        self.auffrischen()

    def sicherung_waehlen(self):
        fehler = self.app.sicherungsordner_waehlen()
        if fehler is not None:
            self.hinweis.configure(text=fehler or T("sicherung_gewaehlt"),
                                   fg=S.ROT if fehler else S.GRAU)
            self.auffrischen()
            self.app.seiten["sicherungen"].einlesen()

    # ---- Menü (Nutzer 21.12.2026) ----------------------------------------------------------------------------------
    def menue_gewaehlt(self, zuletzt=None):
        """Abgewählte Abgleich-Einträge merken und das Menü anpassen. Verbindungen bleiben erhalten. Der letzte
        sichtbare Eintrag lässt sich nicht abwählen (sein Häkchen kommt wieder)."""
        aus = [schl for schl, var in self.menue_an.items() if not var.get()]
        if len(aus) == len(self.menue_an):
            self.menue_an[zuletzt or AUSBLENDBAR[0]].set(True)
            aus.remove(zuletzt or AUSBLENDBAR[0])
            self.hinweis.configure(text=T("menue_einer"), fg=S.GRAU)
        if not merker.merken("menue_aus", aus):
            self.hinweis.configure(text=sprache.text("haupt", "nicht_gespeichert"), fg=S.ROT)
        self.app.menue_anpassen()

    # ---- Verknüpfungen ---------------------------------------------------------------------------------------------
    def verknuepfung_umschalten(self, name):
        try:
            da = verknuepfung.umschalten(name, self.app.exe)
            merker.merken("verknuepfungen", True)
            self.hinweis.configure(text=T(VERKNUEPFUNGEN[name], "angelegt" if da else "entfernt"), fg=S.GRAU)
        except (OSError, AttributeError):
            self.hinweis.configure(text=T(VERKNUEPFUNGEN[name], "fehler"), fg=S.ROT)
        self.knoepfe()

    # ---- Sprache ---------------------------------------------------------------------------------------------------
    def sprache_gewaehlt(self, _e=None):
        """Wie in Fotiqueta: gespeichert wird sofort, gelten tut die Sprache nach einem Neustart"""
        self.sprachwahl.selection_clear()
        code = next((k for k, n in self.sprachen if n == self.sprachwahl.get()), None)
        if code is None:
            return
        gut = merker.merken(sprache.EINSTELLUNG, code)
        self.hinweis.configure(text=T("sprache_gewechselt") if gut else sprache.text("haupt", "nicht_gespeichert"), fg=S.GRAU if gut else S.ROT)
