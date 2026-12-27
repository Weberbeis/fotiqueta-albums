"""Fotiqueta Albums: Import- und Export-Assistent (Nutzer 22.12.2026, Vorbild Fotiqueta „Ordner bereinigen“): links die
Checkliste „Ablauf“, rechts immer nur der aktuelle Schritt.

    Import (Seite „zurueck“): 1 Quelle wählen · 2 Plan erstellen · 3 Alben auswählen · 4 Album-Tags schreiben · 5 Fertig
    Export (Seite „hin“):     1 Ziel wählen   · 2 Plan erstellen · 3 Alben auswählen · 4 Alben anlegen        · 5 Fertig

Quellen des Imports: Nextcloud (über eine gespeicherte Verbindung) oder Dateien am PC - ein Google-Takeout-Export bzw.
Album-ZIPs (ZIP- oder Ordnername = Albumname, z. B. ein OneDrive-Download). Dateien sind kein „Dienst“ und brauchen keine
Verbindung (Nutzer 22.12.2026). Ziel des Exports ist eine Nextcloud-Verbindung. Plan, Rückfrage, Sicherung und Schreiben
sind dieselben wie vorher auf den Seiten „Fotos → Nextcloud“ und „Nextcloud → Fotos“."""
import os
import tkinter as tk
from tkinter import filedialog, ttk

import album_tags as at
import merker
import sicherung
import sprache
import stil as S
import uebertragung as ue

T = sprache.bereich("alben")
W = sprache.anzahl
# Erweiterbar (Nutzer 22.12.2026): eine neue Quelle bzw. ein neues Ziel = ein Eintrag hier, die Texte unter
# alben.json › assistent (quellen, quellen_kurz, quellen_hilfe, waehlen) und der Dienst in dienste.py. Art des Zugangs:
# „verbindung“ = gespeicherte Verbindung dieser Art (Seite „Verbindungen“), „datei“ = Datei(en) oder Ordner am PC.
IMPORT_QUELLEN = {"nextcloud": "verbindung", "takeout": "datei", "onedrive": "datei", "icloud": "datei", "eigene": "datei"}
# Nutzer 22.12.2026: OneDrive, iCloud und eigene Alben je mit eigener Anleitung - gelesen werden alle als Album-ZIPs
WEBSEITEN = {"takeout": "takeout.google.com", "onedrive": "onedrive.com", "icloud": "icloud.com/photos"}   # „Im Browser öffnen“
LESER = {"onedrive": "zipalben", "icloud": "zipalben", "eigene": "zipalben"}
EXPORT_ZIELE = {"nextcloud": "verbindung"}
QUELLEN = tuple(IMPORT_QUELLEN)
DATEI_QUELLEN = tuple(k for k, z in IMPORT_QUELLEN.items() if z == "datei")
SCHRITTE = {True: ("quelle", "plan", "auswahl", "schreiben", "fertig"), False: ("ziel", "plan", "auswahl", "schreiben", "fertig")}


def texte(zurueck, dienst="Nextcloud"):
    """Überschriften der Seite; erst zur Laufzeit gelesen, denn die Sprache steht beim Laden des Moduls noch nicht fest"""
    seite = "zurueck" if zurueck else "hin"
    return {s: T(seite, s, dienst=dienst) for s in ("titel", "start", "stand", "da", "unter")} | {
        "symbol": "haus" if zurueck else "wolke", "hilfe": T("hilfe", seite, dienst=dienst), "info": T("info")}


def A(*pfad, **werte):
    return T("assistent", *pfad, **werte)


def listenpfad(foto, ordner, pm=os.path):
    """Pfad eines Fotos für „Liste zeigen“: im Bilderordner kurz (ab dem Bilderordner), sonst ganz. Ausgepackte Fotos
    können außerhalb liegen; auf einem anderen Laufwerk scheitert relpath unter Windows (ValueError) - dann blieb die
    Liste leer (Durchsicht 23.12.2026)."""
    try:
        kurz = pm.relpath(foto, ordner)
    except ValueError:
        return foto
    return foto if kurz == pm.pardir or kurz.startswith(pm.pardir + pm.sep) else kurz


class AlbenSeite(tk.Frame):
    SPALTEN = (("#0", "album", 180), ("stand", "", 150), ("pc", "pc", 60), ("da", "", 95), ("neu", "neu", 50),
               ("fehlt", "fehlt", 85))

    def __init__(self, eltern, app, zurueck):
        super().__init__(eltern, bg=S.BG)
        self.app, self.zurueck, self.schluessel = app, zurueck, "zurueck" if zurueck else "hin"
        self.stand, self.uebertraegt, self.meldung_text, self.listenfenster = None, False, "", None
        self.schritte, self.schritt, self.ergebnis = SCHRITTE[zurueck], SCHRITTE[zurueck][0], None
        self.gestoppt = False                        # der letzte Durchgang wurde gestoppt, der Plan gilt noch
        self.ergebnis_kurz, self.gewaehlt_vorher = "", 0
        gemerkt = merker.lesen()
        q = gemerkt.get("import_quelle")
        q = "eigene" if q == "zipalben" else q       # vor der Aufteilung gemerkt
        auswahl = IMPORT_QUELLEN if zurueck else EXPORT_ZIELE
        q = q if zurueck else gemerkt.get("export_ziel")
        self.quelle_art = q if q in auswahl else next(iter(auswahl))
        p = gemerkt.get("import_pfade")
        p = dict(p) if isinstance(p, dict) else {}
        if "zipalben" in p and "eigene" not in p:
            p["eigene"] = p.pop("zipalben")
        self.pfade = {k: v for k, v in p.items() if k in DATEI_QUELLEN and isinstance(v, str)}
        takeout = next((v["server"] for v in app.verbindungen.liste if v["art"] == "takeout" and v["server"]), None)
        if takeout and "takeout" not in self.pfade:   # früher als Verbindung eingerichteter Export: gleich vorschlagen
            self.pfade["takeout"] = takeout
        px = S.px
        self.dienst_jetzt = app.dienst()
        t = texte(zurueck, self.dienst_jetzt)
        self.kopf = S.seitenkopf(self, t["symbol"], A("titel_" + self.schluessel), A("unter_" + self.schluessel))
        self.kopf.pack(fill="x", padx=px(28), pady=(px(16), px(8)))
        self._unten()                                # vor der Mitte, damit Fortschritt und Stopp auch im kleinen Fenster bleiben
        ganz = tk.Frame(self, bg=S.BG)
        ganz.pack(fill="both", expand=True, padx=px(24), pady=(0, px(12)))
        ganz.columnconfigure(1, weight=1)
        ganz.rowconfigure(0, weight=1)
        self._ablauf_bauen(ganz)
        rechts = tk.Frame(ganz, bg=S.KARTE, highlightthickness=1, highlightbackground=S.RAND, highlightcolor=S.RAND)
        rechts.grid(row=0, column=1, sticky="nsew")
        rechts.columnconfigure(0, weight=1)
        rechts.rowconfigure(1, weight=1)
        self.meldung = S.Meldung(rechts)
        self.meldung.grid(row=2, column=0, sticky="ew", padx=px(22), pady=(0, px(4)))
        self.tafeln = {}
        for nr, schritt in enumerate(self.schritte, 1):
            self.tafeln[schritt] = self._tafel(rechts, schritt, nr)
        self._quelle_bauen(self.tafeln[self.schritte[0]])
        self._plan_bauen(self.tafeln["plan"])
        self._auswahl_bauen(self.tafeln["auswahl"])
        self._schreiben_bauen(self.tafeln["schreiben"])
        self._fertig_bauen(self.tafeln["fertig"])
        self.melde("info", t["info"])
        self.gehe(self.schritte[0])
        self._zahlen()

    # ---- Aufbau ----------------------------------------------------------------------------------------------------
    def _ablauf_bauen(self, ganz):
        px = S.px
        links = tk.Frame(ganz, bg=S.KARTE, highlightthickness=1, highlightbackground=S.RAND, highlightcolor=S.RAND)
        links.grid(row=0, column=0, sticky="nsew", padx=(0, px(12)))
        links.columnconfigure(0, minsize=px(230))
        tk.Label(links, text=A("ablauf"), font=(S.SCHRIFT, 10, "bold"), fg=S.AKZENT_DUNKEL, bg=S.KARTE, anchor="w").grid(
            row=0, column=0, sticky="w", padx=px(16), pady=(px(14), px(6)))
        self.ablauf = {}
        for n, schritt in enumerate(self.schritte):
            z = tk.Frame(links, bg=S.KARTE, cursor="hand2")
            z.grid(row=n + 1, column=0, sticky="ew", padx=px(10), pady=1)
            z.columnconfigure(1, weight=1)
            punkt = tk.Label(z, text="○", width=2, font=(S.SCHRIFT, 11, "bold"), bg=S.KARTE, fg=S.GRAU)
            punkt.grid(row=0, column=0, rowspan=2, sticky="n", padx=(px(4), px(4)), pady=(px(6), 0))
            titel = tk.Label(z, text=self._schritt_text(schritt, "kurz"), font=(S.SCHRIFT, 10, "bold"), bg=S.KARTE,
                             fg=S.TEXT, anchor="w")
            titel.grid(row=0, column=1, sticky="w", pady=(px(6), 0))
            info = tk.Label(z, text="", font=(S.SCHRIFT, 8), bg=S.KARTE, fg=S.GRAU, anchor="w", justify="left",
                            wraplength=px(200))
            info.grid(row=1, column=1, sticky="w", pady=(0, px(6)))
            for w in (z, punkt, titel, info):
                w.bind("<Button-1>", lambda e, s=schritt: self._ablauf_klick(s))
            self.ablauf[schritt] = (z, punkt, titel, info)

    @staticmethod
    def _umbrechen(label):
        """Text bricht an der Breite um, die er gerade hat (Texte können übersetzt 30 % länger sein)"""
        rand = 2 * int(label.cget("padx") or 0) + S.px(8)
        label.bind("<Configure>", lambda e: label.configure(wraplength=max(e.width - rand, S.px(200))), add="+")

    def _schritt_text(self, schritt, teil, **werte):
        """Texte je Schritt; „schreiben“ heißt beim Export „Alben anlegen“"""
        name = schritt + ("_" + self.schluessel if schritt == "schreiben" else "")
        return A("schritte", name, teil, **werte)

    def _tafel(self, rechts, schritt, nr):
        px = S.px
        t = tk.Frame(rechts, bg=S.KARTE)
        t.columnconfigure(0, weight=1)
        t.rowconfigure(1, weight=1)
        k = tk.Frame(t, bg=S.KARTE)
        k.grid(row=0, column=0, sticky="ew", padx=px(22), pady=(px(16), px(6)))
        tk.Label(k, text=A("schritt_von", nr=nr, n=len(self.schritte)), font=(S.SCHRIFT, 8), fg=S.GRAU, bg=S.KARTE,
                 anchor="w").pack(anchor="w")
        tk.Label(k, text=self._schritt_text(schritt, "titel"), font=(S.SCHRIFT, 13, "bold"), fg=S.AKZENT_DUNKEL,
                 bg=S.KARTE, anchor="w").pack(anchor="w")
        text = tk.Label(k, text=self._schritt_text(schritt, "text"), font=(S.SCHRIFT, 9), fg=S.TEXT, bg=S.KARTE, anchor="w",
                        justify="left", wraplength=px(640))
        text.pack(anchor="w", fill="x", pady=(px(4), 0))
        self._umbrechen(text)
        t.innen = tk.Frame(t, bg=S.KARTE)
        t.innen.grid(row=1, column=0, sticky="nsew", padx=px(22))
        t.unten = tk.Frame(t, bg=S.KARTE)
        t.unten.grid(row=2, column=0, sticky="ew", padx=px(22), pady=(px(10), px(14)))
        if schritt != self.schritte[0] and schritt != "fertig":
            t.zurueck = ttk.Button(t.unten, text=A("knoepfe", "zurueck"), command=self.zurueck_gehen)
            t.zurueck.pack(side="left", padx=(0, px(8)))
        return t

    def _quelle_bauen(self, t):
        """Schritt 1 (Nutzer 22.12.2026): erst den Anbieter wählen, dann steht die Anleitung dazu da, darunter die Auswahl
        (Verbindung, ZIP-Dateien oder Ordner) und bei Dateien der Ordner für fehlende Fotos. Import: IMPORT_QUELLEN,
        Export: EXPORT_ZIELE."""
        px = S.px
        self.quelle_var = tk.StringVar(self, value=self.quelle_art)
        self.quelle_zeilen, self.verb_auswahl = {}, {}
        arten = IMPORT_QUELLEN if self.zurueck else EXPORT_ZIELE
        liste = tk.Frame(t.innen, bg=S.KARTE)
        liste.pack(fill="x", pady=(px(4), 0))
        for nr, art in enumerate(arten):
            if len(arten) > 1:                       # zwei Spalten: die Seite bleibt auch mit mehr Anbietern kurz
                ttk.Radiobutton(liste, text=A("quellen", art), value=art, variable=self.quelle_var,
                                command=self._quelle_gewaehlt).grid(row=nr // 2, column=nr % 2, sticky="w", padx=(0, px(18)),
                                                                    pady=px(2))
            else:
                tk.Label(liste, text=A("quellen", art), font=(S.SCHRIFT, 10, "bold"), fg=S.TEXT, bg=S.KARTE).grid(
                    row=0, column=0, sticky="w")
        # Nutzer 22.12.2026: „Schon im Assistenten muss darauf hingewiesen werden“ - so geht es mit der gewählten Quelle
        # Nutzer 23.12.2026: ausführlich, Schritt für Schritt. Der Kasten nimmt den Platz, der über den Feldern bleibt, und
        # lässt sich rollen, wenn das Fenster klein oder der Text (übersetzt) länger ist - die Felder bleiben immer sichtbar.
        fuss = tk.Frame(t.innen, bg=S.KARTE)
        fuss.pack(side="bottom", fill="x")
        kasten = tk.Frame(t.innen, bg=S.AKZENT_HELL)
        kasten.pack(fill="both", expand=True, pady=(px(10), 0))
        self.info_leiste = ttk.Scrollbar(kasten, orient="vertical")
        self.quelle_info = tk.Text(kasten, font=(S.SCHRIFT, 9), fg=S.TEXT, bg=S.AKZENT_HELL, wrap="word", relief="flat", bd=0,
                                   highlightthickness=0, padx=px(12), pady=px(8), height=4, cursor="arrow", takefocus=0,
                                   spacing1=px(1), spacing3=px(2), yscrollcommand=self._info_leiste_zeigen)
        self.info_leiste.configure(command=self.quelle_info.yview)
        self.quelle_info.pack(side="left", fill="both", expand=True)
        self.quelle_info.configure(state="disabled")
        self.quelle_info_text = ""
        t.innen = fuss                               # alles Weitere steht darunter, fest am unteren Rand
        links = tk.Frame(t.innen, bg=S.KARTE)
        links.pack(fill="x", pady=(px(2), 0))
        # Nutzer 23.12.2026: die Seite des Anbieters direkt öffnen - feste https-Adressen, es wird nichts mitgegeben
        self.browser_link = tk.Label(links, text="", font=(S.SCHRIFT, 9, "underline"), fg=S.AKZENT, bg=S.KARTE,
                                     cursor="hand2", anchor="w")
        self.browser_link.bind("<Button-1>", lambda e: self._im_browser())
        # kleines Fenster: Der Kasten hat keinen Platz mehr - dann zeigt ein Link die Anleitung in einem eigenen Fenster
        self.info_link = tk.Label(links, text=A("so_gehts_link"), font=(S.SCHRIFT, 9, "underline"), fg=S.AKZENT, bg=S.KARTE,
                                  cursor="hand2", anchor="w")
        self.info_link.bind("<Button-1>", lambda e: self._info_fenster())
        self.info_kasten = kasten
        fuss.bind("<Configure>", lambda e: self.after_idle(self._info_platz), add="+")
        kasten.bind("<Configure>", lambda e: self.after_idle(self._info_platz), add="+")
        link = tk.Label(links, text=A("anleitung_link"), font=(S.SCHRIFT, 9, "underline"), fg=S.AKZENT, bg=S.KARTE,
                        cursor="hand2", anchor="w")
        link.pack(side="right")
        link.bind("<Button-1>", lambda e: self._anleitung())
        bereich = tk.Frame(t.innen, bg=S.KARTE)
        bereich.pack(fill="x", pady=(px(8), 0))
        for art, zugang in arten.items():
            d = tk.Frame(bereich, bg=S.KARTE)
            d.packen = {"fill": "x"}
            d.pack(**d.packen)
            d.columnconfigure(0, weight=1)
            if zugang == "verbindung":
                auswahl = ttk.Combobox(d, state="readonly")
                auswahl.grid(row=0, column=0, sticky="ew")
                auswahl.bind("<<ComboboxSelected>>", lambda e, a=art: self._verbindung_gewaehlt(a))
                k = ttk.Button(d, text=A("knoepfe", "einrichten"), command=lambda a=art: self._einrichten(a))
                k.grid(row=0, column=1, padx=(px(8), 0))
                self.verb_auswahl[art] = auswahl
                knoepfe = (k,)
            else:
                pfad = tk.Label(d, text="", font=(S.SCHRIFT, 9), fg=S.TEXT, bg=S.AKZENT_HELL, anchor="w", padx=px(8), pady=px(3))
                pfad.grid(row=0, column=0, sticky="ew")
                k1 = ttk.Button(d, text=A("knoepfe", "zips" if LESER.get(art) == "zipalben" else "zip"),
                                command=lambda a=art: self._pfad_waehlen(a, True))
                k2 = ttk.Button(d, text=A("knoepfe", "ordner"), command=lambda a=art: self._pfad_waehlen(a, False))
                k1.grid(row=0, column=1, padx=(px(8), 0))
                k2.grid(row=0, column=2, padx=(px(6), 0))
                S.Hinweis(pfad, A("quellen_hilfe", art))           # die Erklärung als Hinweis: die Seite bleibt kurz
                knoepfe = (k1, k2)
                d.pfad = pfad
            self.quelle_zeilen[art] = (d, knoepfe)
            if zugang == "datei":                    # „Gewählt: [Pfad] [ZIP-Dateien …] [Ordner …]“
                tk.Label(d, text=A("gewaehlt"), font=(S.SCHRIFT, 9, "bold"), fg=S.TEXT, bg=S.KARTE).grid(
                    row=0, column=0, sticky="w", padx=(0, px(8)))
                d.pfad.grid_configure(column=1)
                k1.grid_configure(column=2)
                k2.grid_configure(column=3)
                d.columnconfigure(0, weight=0)
                d.columnconfigure(1, weight=1)
        if self.zurueck:                             # Nutzer 22.12.2026: fehlende Fotos auspacken, je Album ein Unterordner
            z = tk.Frame(t.innen, bg=S.KARTE)
            z.pack(fill="x", pady=(px(10), 0))
            z.columnconfigure(1, weight=1)
            tk.Label(z, text=A("auspacken_nach"), font=(S.SCHRIFT, 9, "bold"), fg=S.TEXT, bg=S.KARTE).grid(
                row=0, column=0, sticky="w", padx=(0, px(8)))
            self.ziel_label = tk.Label(z, text="", font=(S.SCHRIFT, 9), fg=S.TEXT, bg=S.AKZENT_HELL, anchor="w", padx=px(8),
                                       pady=px(3))
            self.ziel_label.grid(row=0, column=1, sticky="ew")
            S.Hinweis(self.ziel_label, A("auspacken_hilfe"))
            self.k_ziel = ttk.Button(z, text=A("knoepfe", "ordner"), command=self._ziel_waehlen)
            self.k_ziel.grid(row=0, column=2, padx=(px(8), 0))
            self.ziel_zeile = z
        self.ordner_zeile = tk.Label(t.innen, text="", font=(S.SCHRIFT, 9), fg=S.TEXT, bg=S.KARTE, anchor="w",
                                     justify="left", wraplength=px(640))
        self.ordner_zeile.packen = {"anchor": "w", "fill": "x", "pady": (px(10), 0)}      # nur, wenn der Bilderordner fehlt
        self.ordner_zeile.pack(**self.ordner_zeile.packen)
        self._umbrechen(self.ordner_zeile)
        self.k_weiter_quelle = ttk.Button(t.unten, text=A("knoepfe", "weiter"), command=lambda: self.gehe("plan"),
                                          style="Primaer.TButton")
        self.k_weiter_quelle.pack(side="left")

    def _plan_bauen(self, t):
        px = S.px
        r = tk.Frame(t.innen, bg=S.AKZENT_HELL)
        r.pack(fill="x", pady=(px(6), 0))
        self.plan_quelle = tk.Label(r, text="", font=(S.SCHRIFT, 9), fg=S.TEXT, bg=S.AKZENT_HELL, anchor="w",
                                    justify="left", wraplength=px(620))
        self.plan_quelle.pack(anchor="w", fill="x", padx=px(14), pady=(px(10), px(6)))
        self._umbrechen(self.plan_quelle)
        self.k_pruefen = ttk.Button(r, text=A("knoepfe", "plan"), command=self.pruefen, style="Primaer.TButton")
        self.k_pruefen.pack(anchor="w", padx=px(14), pady=(0, px(12)))
        self.k_weiter_plan = ttk.Button(t.unten, text=A("knoepfe", "weiter"), command=lambda: self.gehe("auswahl"))
        self.k_weiter_plan.pack(side="left")

    def _auswahl_bauen(self, t):
        px = S.px
        tt = texte(self.zurueck, self.dienst_jetzt)
        self.karte = k = S.karte(t.innen, T("karte"), tt["hilfe"])
        k.pack(fill="both", expand=True)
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
            b.heading(s, text=tt.get(s) or (T("spalten", titel) if titel else ""), anchor="e" if rechts else "w")
            b.column(s, width=px(breite), minwidth=px(60), stretch=s in ("#0", "stand"), anchor="e" if rechts else "w")
        for art, farbe in (("fertig", S.GRUEN), ("hinweis", S.GELB_SCHRIFT), ("fehler", S.ROT), ("neu", S.TEXT), ("aus", S.HELLGRAU)):
            b.tag_configure(art, foreground=farbe)
        rollen = ttk.Scrollbar(tabelle, orient="vertical", command=b.yview)
        b.configure(yscrollcommand=S.balken_bei_bedarf(rollen, b))
        b.pack(side="left", fill="both", expand=True)
        b.bind("<ButtonRelease-1>", lambda e: self._umschalten(b.identify_row(e.y)))
        b.bind("<space>", lambda e: self._umschalten(b.focus()))
        self.k_weiter_auswahl = ttk.Button(t.unten, text=A("knoepfe", "weiter"), command=lambda: self.gehe("schreiben"))
        self.k_weiter_auswahl.pack(side="left")

    def _schreiben_bauen(self, t):
        px = S.px
        self.schreiben_text = tk.Label(t.innen, text="", font=(S.SCHRIFT, 10), fg=S.TEXT, bg=S.KARTE, anchor="w",
                                       justify="left", wraplength=px(640))
        self.schreiben_text.pack(anchor="w", fill="x", pady=(px(8), px(10)))
        self._umbrechen(self.schreiben_text)
        self.k_start = ttk.Button(t.innen, text=texte(self.zurueck)["start"], command=self.starten, style="Gross.Primaer.TButton")
        self.k_start.pack(anchor="w")

    def _fertig_bauen(self, t):
        px = S.px
        self.fertig_text = tk.Label(t.innen, text="", font=(S.SCHRIFT, 10), fg=S.TEXT, bg=S.KARTE, anchor="w",
                                    justify="left", wraplength=px(640))
        self.fertig_text.pack(anchor="w", fill="x", pady=(px(8), px(10)))
        self._umbrechen(self.fertig_text)
        r = tk.Frame(t.innen, bg=S.KARTE)
        r.pack(anchor="w")
        self.k_liste_fertig = ttk.Button(r, text=T("ausgelassene"), command=self.liste_zeigen)
        self.k_liste_fertig.pack(side="left")
        if self.zurueck:
            ttk.Button(r, text=A("knoepfe", "sicherungen"), command=lambda: self.app.zeige("sicherungen")).pack(
                side="left", padx=(px(6), 0))
        self.k_neu = ttk.Button(t.unten, text=A("knoepfe", "neu"), command=self.neu_beginnen, style="Primaer.TButton")
        self.k_neu.pack(side="left")
        self.k_weitermachen = ttk.Button(t.unten, text=A("knoepfe", "weitermachen"), command=self.weitermachen,
                                         style="Primaer.TButton")

    def _unten(self):
        px = S.px
        u = tk.Frame(self, bg=S.KARTE, highlightthickness=1, highlightbackground=S.RAND, highlightcolor=S.RAND)
        u.pack(side="bottom", fill="x")
        t = texte(self.zurueck, self.app.dienst())
        self.werte = S.Statuswerte(u, (("alben", T("werte", "alben"), S.TEXT, False), ("fotos", T("werte", "fotos"), S.TEXT, False),
                                       ("da", t["da"], S.GRUEN, False), ("noch", T("werte", "noch"), S.AKZENT, True),
                                       ("aus", T("werte", "aus"), S.TEXT, False), ("rest", T("werte", "rest"), S.AKZENT, True)))
        self.werte.pack(fill="x", padx=px(20), pady=(px(8), px(4)))
        for schl, text in (("fotos", T("werte", "fotos_hinweis")), ("aus", T("werte", "aus_hinweis"))):
            for teil in self.werte.teile[schl][:3]:
                S.Hinweis(teil, text)
        akt = tk.Frame(u, bg=S.KARTE)
        akt.pack(fill="x", padx=px(20))
        self.balken = ttk.Progressbar(akt, mode="determinate")
        self.k_stopp = ttk.Button(akt, text=sprache.text("allgemein", "stoppen"), command=self.app.stoppen, style="Stopp.TButton")
        self.balken.pack(side="left", fill="x", expand=True, pady=(px(4), 0))
        self.fortschritt = tk.Label(u, text=sprache.text("allgemein", "bereit"), font=(S.SCHRIFT, 9), fg=S.GRAU, bg=S.KARTE, anchor="w")
        self.fortschritt.pack(fill="x", padx=px(20), pady=(px(2), px(10)))

    # ---- Schritte --------------------------------------------------------------------------------------------------
    def gehe(self, schritt):
        if self.app.laeuft and self.app.arbeitet is self:
            return
        for t in self.tafeln.values():
            t.grid_forget()
        self.schritt = schritt
        self.tafeln[schritt].grid(row=1, column=0, sticky="nsew")
        if schritt == "schreiben" and self.stand:
            self._plan_melden()
        self._meldung_platz()
        self.auffrischen()

    def zurueck_gehen(self):
        i = self.schritte.index(self.schritt)
        if i:
            vorher = self.schritte[i - 1]
            self.gehe("plan" if vorher == "auswahl" and self.auswahl_vorab() else vorher)

    def auswahl_vorab(self):
        """Nutzer 22.12.2026: Wer in Schritt 1 einzelne ZIP-Dateien wählt, hat die Alben damit schon ausgewählt - „Alben
        auswählen“ entfällt. Bei einem Ordner voller Alben, bei Google und Nextcloud bleibt die Auswahl."""
        art = self.art_jetzt()
        if not self.zurueck or LESER.get(art) != "zipalben":
            return False
        pfade = [p for p in self.pfade.get(art, "").split("\n") if p]
        return bool(pfade) and all(p.lower().endswith(".zip") and not os.path.isdir(p) for p in pfade)

    def _ablauf_klick(self, schritt):
        """Zurück geht immer, vor nur so weit, wie der Stand reicht"""
        if self.app.laeuft or schritt == self.schritt:
            return
        if self.schritte.index(schritt) <= self.schritte.index(self.schritt) or self._erreichbar(schritt):
            self.gehe(schritt)

    def _erreichbar(self, schritt):
        if schritt == "plan":
            return self._quelle_bereit()
        if schritt == "auswahl":
            return bool(self.stand)
        if schritt == "schreiben":
            return bool(self.stand and self._gewaehlt()[1])
        if schritt == "fertig":
            return self.ergebnis is not None
        return True

    def weitermachen(self):
        """Nach „Stoppen“ mit demselben Plan den Rest erledigen (wie „starten“, also wieder mit Rückfrage)"""
        if not self.gestoppt or not self.stand or self.app.laeuft:
            return
        self.ergebnis, self.gestoppt = None, False
        self.gehe("schreiben")
        self.starten()

    def neu_beginnen(self):
        self.ergebnis, self.gestoppt = None, False
        self.veraltet()
        self.gehe(self.schritte[0])

    def _ablauf_zeigen(self):
        jetzt = self.schritte.index(self.schritt)
        for i, schritt in enumerate(self.schritte):
            _z, punkt, titel, info = self.ablauf[schritt]
            erledigt = i < jetzt or schritt == "fertig" and self.ergebnis is not None
            punkt.configure(text="●" if i == jetzt else "✓" if erledigt else "○",
                            fg=S.AKZENT if i == jetzt else S.GRUEN if erledigt else S.HELLGRAU)
            titel.configure(fg=S.AKZENT_DUNKEL if i == jetzt else S.TEXT if erledigt or self._erreichbar(schritt) else S.GRAU)
            info.configure(text=self._ablauf_info(schritt))

    def _ablauf_info(self, schritt):
        if schritt in ("quelle", "ziel"):
            art = self.art_jetzt()
            if self.zugang_art(art) == "verbindung":
                v = self.app.verbindungen.aktiv
                return A("quellen_kurz", art) + ": " + (v["name"] if v and v["art"] == art else A("leer"))
            pfad = self.pfade.get(art)
            return A("quellen_kurz", art) + (": " + self._pfad_kurz(pfad) if pfad else "")
        if not self.stand:
            return ""
        if schritt == "plan":
            return A("info", "plan", alben=W("album", len(self.stand["alben"])), fotos=W("foto", ue.summen(self.stand)["gesamt"]))
        if schritt == "auswahl" and self.auswahl_vorab():
            return A("info", "vorab")
        if schritt == "auswahl":
            return A("info", "auswahl", alben=W("album", self.gewaehlt_vorher if self.ergebnis is not None
                                                  else self._gewaehlt()[0]))
        if schritt == "schreiben" and self.ergebnis is not None:
            return self.ergebnis_kurz
        return ""

    # ---- Quelle und Ziel -------------------------------------------------------------------------------------------
    def art_jetzt(self):
        """Woher der Import liest bzw. wohin der Export geht: „nextcloud“, „takeout“, „zipalben“ …"""
        return self.quelle_art

    def zugang_art(self, art=None):
        """„verbindung“ oder „datei“ (IMPORT_QUELLEN, EXPORT_ZIELE)"""
        return (IMPORT_QUELLEN if self.zurueck else EXPORT_ZIELE).get(art or self.quelle_art, "verbindung")

    def _verbindungen_der_art(self, art):
        return [v for v in self.app.verbindungen.liste if v["art"] == art]

    def _quelle_gewaehlt(self):
        art = self.quelle_var.get()
        if art == self.quelle_art:
            return
        self.quelle_art = art
        merker.merken("import_quelle" if self.zurueck else "export_ziel", art)
        if self.zugang_art(art) == "verbindung" and self.app.art() != art and self._verbindungen_der_art(art):
            return self.app.verbindung_waehlen(self.app._verbindung_der_art(art))     # frischt alles auf
        self.veraltet()

    def _verbindung_gewaehlt(self, art):
        name = self.verb_auswahl[art].get()
        v = next((v for v in self._verbindungen_der_art(art) if v["name"] == name), None)
        if v and v["id"] != self.app.verbindungen.aktiv_id:
            self.app.verbindung_waehlen(v["id"])

    def _einrichten(self, art):
        if self._verbindungen_der_art(art):
            return self.app.zeige("verbindungen")
        self.app._seite_zeigen("verbindungen")
        self.app.seiten["verbindungen"].neu(art=art, danach=self.schluessel)

    def _pfad_waehlen(self, art, dateien):
        alt = self.pfade.get(art, "").split("\n")[0]
        start = alt if os.path.isdir(alt) else os.path.dirname(alt) if alt else os.path.expanduser("~")
        titel = A("waehlen", art)
        if dateien and LESER.get(art) == "zipalben":
            p = filedialog.askopenfilenames(parent=self.app.root, title=titel, initialdir=start,
                                            filetypes=[("ZIP", "*.zip"), ("*", "*")])
            p = "\n".join(os.path.normpath(x) for x in p) if p else ""
        elif dateien:
            p = filedialog.askopenfilename(parent=self.app.root, title=titel, initialdir=start,
                                           filetypes=[("ZIP", "*.zip"), ("*", "*")])
            p = os.path.normpath(p) if p else ""
        else:
            p = filedialog.askdirectory(parent=self.app.root, title=titel, initialdir=start, mustexist=True)
            p = os.path.normpath(p) if p else ""
        if p:
            self.pfad_setzen(art, p)

    def pfad_setzen(self, art, pfad):
        """Datei(en) oder Ordner für Takeout bzw. Album-ZIPs; mehrere ZIP-Dateien durch Zeilenumbruch getrennt"""
        self.pfade[art] = pfad
        merker.merken("import_pfade", dict(self.pfade))
        if self.quelle_art != art:
            self.quelle_var.set(art)
            self.quelle_art = art
            merker.merken("import_quelle", art)
        self.veraltet()

    def auspacken_ziel(self):
        """Ordner für Fotos, die nicht im Bilderordner liegen (je Album ein Unterordner); Vorschlag: <Bilderordner>\\Album-Import"""
        gemerkt = merker.lesen().get("import_ziel")
        if isinstance(gemerkt, str) and gemerkt:
            return gemerkt
        ordner = self.app.ordner.get()
        return os.path.join(ordner, A("auspacken_standard")) if ordner else ""

    def _ziel_ungueltig(self):
        """Das Ziel darf nicht in der Quelle liegen (sonst würden ausgepackte Ordner beim nächsten Mal zu Alben)"""
        ziel, art = self.auspacken_ziel(), self.art_jetzt()
        if not ziel or art not in DATEI_QUELLEN:
            return False
        z = os.path.normcase(os.path.abspath(ziel)).rstrip("\\/") + os.sep
        for q in self.pfade.get(art, "").split("\n"):
            q = q if os.path.isdir(q) else os.path.dirname(q)
            if q and z.startswith(os.path.normcase(os.path.abspath(q)).rstrip("\\/") + os.sep):
                return True
        return False

    def _info_leiste_zeigen(self, von, bis):
        """Rollbalken nur, wenn die Anleitung nicht ganz in den Kasten passt"""
        self.info_leiste.set(von, bis)
        if float(von) <= 0 and float(bis) >= 1:
            self.info_leiste.pack_forget()
        elif not self.info_leiste.winfo_ismapped():
            self.info_leiste.pack(side="right", fill="y")

    def _info_platz(self):
        try:                                         # kommt verzögert (after_idle): Das Fenster kann inzwischen zu sein
            if not self.info_link.winfo_exists() or not self.info_link.master.winfo_viewable():
                return
        except tk.TclError:
            return
        # weniger als drei Zeilen - oder gar kein Platz (dann zeigt Tk den Kasten nicht mehr an)
        zu_klein = not self.info_kasten.winfo_ismapped() or self.info_kasten.winfo_height() < S.px(58)
        if zu_klein and not self.info_link.winfo_ismapped():
            self.info_link.pack(side="left", padx=(0, S.px(14)), before=self.browser_link if self.browser_link.winfo_ismapped() else None)
        elif not zu_klein and self.info_link.winfo_ismapped():
            self.info_link.pack_forget()

    def _info_fenster(self):
        zeilen = self.quelle_info_text.split("\n")
        S.rueckfrage(self.app.root, zeilen[0], [("text", z) for z in zeilen[1:]], None, sprache.text("allgemein", "schliessen"))

    def _info_setzen(self, text):
        if text != self.quelle_info_text:
            self.quelle_info_text = text
            self.quelle_info.configure(state="normal")
            self.quelle_info.delete("1.0", "end")
            self.quelle_info.insert("1.0", text)
            self.quelle_info.configure(state="disabled")
            self.info_leiste.pack_forget()           # neu entscheiden: Ohne Rollbalken ist der Text breiter und passt eher
            self.quelle_info.yview_moveto(0)

    def _im_browser(self):
        adresse = WEBSEITEN.get(self.art_jetzt()) if self.zurueck else None
        if adresse:
            import aktualisierung
            aktualisierung.oeffnen("https://" + adresse)

    def _anleitung(self):
        """Der Teil der Anleitung zur gewählten Quelle (Export: der Teil zum Export-Assistenten)"""
        import aktualisierung
        aktualisierung.oeffnen(aktualisierung.dokument(aktualisierung.anleitung(self.art_jetzt() if self.zurueck else "export")))

    def _ziel_waehlen(self):
        start = self.auspacken_ziel()
        start = start if os.path.isdir(start) else self.app.ordner.get() or os.path.expanduser("~")
        p = filedialog.askdirectory(parent=self.app.root, title=A("auspacken_waehlen"), initialdir=start)
        if p:
            merker.merken("import_ziel", os.path.normpath(p))
            self.veraltet()

    @staticmethod
    def _pfad_kurz(pfad):
        teile = pfad.split("\n")
        return S.ordner_kurz(teile[0]) + (" " + A("und_weitere", anzahl=len(teile) - 1) if len(teile) > 1 else "")

    def _quelle_bereit(self):
        if not self.app.ordner.get():
            return False
        art = self.art_jetzt()
        if self.zugang_art(art) == "verbindung":
            return self.app.art() == art and bool(self.app.verbindungen.aktiv)
        return bool(self.pfade.get(art)) and not (self.zurueck and self._ziel_ungueltig())

    def _quelle_fehlt(self):
        """Was in Schritt 1 noch fehlt, damit es weitergeht ("" = nichts): Solange „Weiter“ grau ist, steht unten der Grund
        statt „Weiter mit ‚Plan erstellen‘“."""
        art = self.art_jetzt()
        if not self.app.ordner.get():
            return A("kein_ordner")
        if self.zugang_art(art) == "verbindung":
            return "" if self._quelle_bereit() else A("fehlt", "verbindung")
        if not self.pfade.get(art):
            return A("fehlt", "datei")
        return A("fehlt", "ziel") if self.zurueck and self._ziel_ungueltig() else ""

    def _quelle_melden(self):
        """Unten in Schritt 1 den passenden Hinweis zeigen - nur anstelle der Standardtexte, andere Meldungen bleiben."""
        standard = (T("info"), A("kein_ordner"), *(A("fehlt", k) for k in ("verbindung", "datei", "ziel")))
        alt = next((t for t in standard if self.meldung_text.endswith(t)), None)
        if getattr(self, "schritt", None) != "quelle" or self.stand or self.app.laeuft or alt is None:
            return
        fehlt = self._quelle_fehlt()
        neu = self.meldung_text[:-len(alt)] + (fehlt or T("info"))      # ein Grund davor („Ordner gewählt.“) bleibt stehen
        if neu != self.meldung_text:
            self.melde("hinweis" if fehlt else "info", neu)

    def _quelle_zeigen(self):
        frei, aktiv = not self.app.laeuft, self.app.verbindungen.aktiv
        for art, (d, knoepfe) in self.quelle_zeilen.items():
            if len(self.quelle_zeilen) > 1:          # nur die gewählte Quelle zeigt ihre Felder: Schritt 1 bleibt kurz
                (d.pack if art == self.art_jetzt() else d.pack_forget)(**(d.packen if art == self.art_jetzt() else {}))
            if art in self.verb_auswahl:
                namen = [v["name"] for v in self._verbindungen_der_art(art)]
                auswahl = self.verb_auswahl[art]
                auswahl.configure(values=namen)
                auswahl.set(aktiv["name"] if aktiv and aktiv["art"] == art else A("nc_waehlen") if namen else A("leer"))
                auswahl.configure(state="readonly" if frei and namen else "disabled")
                knoepfe[0].configure(text=A("knoepfe", "verwalten" if namen else "einrichten"))
                S.an(knoepfe[0], frei)
            else:
                pfad = self.pfade.get(art)
                d.pfad.configure(text=self._pfad_kurz(pfad) if pfad else A("leer"), fg=S.TEXT if pfad else S.GRAU)
                for k in knoepfe:
                    S.an(k, frei)
        ordner = self.app.ordner.get()
        self.ordner_zeile.configure(text=A("kein_ordner"), fg=S.GELB_SCHRIFT)
        if self.zurueck:
            datei = self.art_jetzt() in DATEI_QUELLEN
            if datei:
                self.ziel_zeile.pack(fill="x", pady=(S.px(8), 0), after=self.quelle_zeilen[self.art_jetzt()][0].master)
            else:
                self.ziel_zeile.pack_forget()
            ziel = self.auspacken_ziel()
            self.ziel_label.configure(text=ziel or A("leer"), fg=S.ROT if self._ziel_ungueltig() else S.TEXT if ziel else S.GRAU)
            S.an(self.k_ziel, frei)
        self._info_setzen(A("so_gehts", ("" if self.zurueck else "export_") + self.art_jetzt()))
        adresse = WEBSEITEN.get(self.art_jetzt()) if self.zurueck else None
        if adresse:
            self.browser_link.configure(text=A("browser_link", adresse=adresse))
            self.browser_link.pack(side="left")
        else:
            self.browser_link.pack_forget()
        S.an(self.k_weiter_quelle, frei and self._quelle_bereit())
        art = self.art_jetzt()
        if self.zugang_art(art) == "verbindung":
            quelle = aktiv["name"] if aktiv and aktiv["art"] == art else ""
        else:
            quelle = self._pfad_kurz(self.pfade[art]) if self.pfade.get(art) else ""
        self.plan_quelle.configure(text=A("plan_von" if self.zurueck else "plan_nach", quelle=A("quellen_kurz", art) +
                                          (" – " + quelle if quelle else ""), ordner=ordner or "–"))
        self._quelle_melden()
        if ordner or self.meldung_text.endswith(A("kein_ordner")):       # derselbe Satz steht dann schon unten
            self.ordner_zeile.pack_forget()
        else:
            self.ordner_zeile.pack(**self.ordner_zeile.packen)

    # ---- Anzeige ---------------------------------------------------------------------------------------------------
    def melde(self, art, text):
        self.meldung_text, self.meldung_art = text, art
        self.meldung.setzen(art, text)
        self._meldung_platz()

    def _meldung_platz(self):
        """In „schreiben“ und „Fertig“ steht der Text schon groß in der Tafel - unten nur noch Fehler"""
        doppelt = getattr(self, "schritt", None) in ("schreiben", "fertig") and getattr(self, "meldung_art", "") != "fehler"
        (self.meldung.grid_remove if doppelt else self.meldung.grid)()

    def _waehlbar(self):
        return [a for a in self.stand["alben"] if a["neu"] and not a["unklar"]] if self.stand else []

    def _gewaehlt(self):
        """(Alben, neue Einträge), die der Startknopf jetzt bearbeiten würde"""
        a = [a for a in self._waehlbar() if a["gewaehlt"]]
        return len(a), sum(len(x["neu"]) for x in a)

    def knoepfe(self):
        """Die gerade sinnvolle Aktion ist blau, was nichts bewirken würde, ist grau (Designregel von Fotiqueta)."""
        laeuft, hier = self.app.laeuft, self.app.arbeitet is self
        frei = not laeuft
        S.an(self.k_pruefen, frei and self._quelle_bereit())
        S.an(self.k_weiter_plan, frei and bool(self.stand))
        self.k_weiter_plan.configure(style="Primaer.TButton" if self.stand else "TButton")
        self.k_pruefen.configure(style="TButton" if self.stand else "Primaer.TButton")
        S.an(self.k_weiter_auswahl, frei and bool(self._gewaehlt()[1]))
        self.k_weiter_auswahl.configure(style="Primaer.TButton" if self._gewaehlt()[1] else "TButton")
        S.an(self.k_start, frei and bool(self._gewaehlt()[1]) and self.ergebnis is None)
        for t in self.tafeln.values():
            if hasattr(t, "zurueck"):
                S.an(t.zurueck, frei)
        S.an(self.k_neu, frei)
        rest = self.gestoppt and bool(self.stand and self._gewaehlt()[1])
        self.k_neu.configure(style="TButton" if rest else "Primaer.TButton")
        S.an(self.k_weitermachen, frei and rest)
        if rest and not self.k_weitermachen.winfo_manager():
            self.k_weitermachen.pack(side="left", padx=(0, S.px(6)), before=self.k_neu)
        elif not rest:
            self.k_weitermachen.pack_forget()
        S.an(self.k_stopp, not self.app.stopp.is_set())
        if laeuft and hier and not self.k_stopp.winfo_manager():
            self.k_stopp.pack(side="left", padx=(S.px(10), 0))
        elif not (laeuft and hier):
            self.k_stopp.pack_forget()
        S.an(self.k_alle, frei and self._waehlbar())
        self.k_alle.configure(text=T("keine") if self._gewaehlt()[0] or not self._waehlbar() else T("alle"))
        geht_liste = bool(frei and self.stand and ue.auffaellig(self.stand))
        S.an(self.k_liste, geht_liste)
        S.an(self.k_liste_fertig, geht_liste)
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
        self._quelle_zeigen()
        self.zeigen()
        self._zahlen()
        self.knoepfe()
        self._ablauf_zeigen()

    def _dienst_zeigen(self):
        """Spaltenkopf und Hilfe der Tabelle nennen die gewählte Quelle (Import) bzw. Nextcloud (Export)."""
        dienst = self.app.dienst()
        if dienst != self.dienst_jetzt:
            self.dienst_jetzt, t = dienst, texte(self.zurueck, dienst)
            if self.karte.frage is not None:
                self.karte.frage.hinweis.text = t["hilfe"]
            self.liste.heading("stand", text=t["stand"])
            self.liste.heading("da", text=t["da"])

    def schild(self):
        """Stand fürs Menü: (Text, Art)"""
        if not self.stand:
            return None, None
        offen = sum(len(a["neu"]) for a in self._waehlbar())
        if offen:
            return ue.tausend(offen), "zahl"
        return ("!", "hinweis") if ue.auffaellig(self.stand) else ("✓", "gut")

    def veraltet(self, grund=None):
        """Quelle, Verbindung, Ordner oder Fotos haben sich geändert -> der alte Plan gilt nicht mehr; der Assistent geht
        höchstens bis „Plan erstellen“ zurück (ein fertiger Durchgang bleibt stehen, bis „Neuer Durchgang“)."""
        if self.stand and self.ergebnis is None and self.schritte.index(self.schritt) > 1 and not self.app.laeuft:
            self.schritt = "plan"
            for t in self.tafeln.values():
                t.grid_forget()
            self.tafeln["plan"].grid(row=1, column=0, sticky="nsew")
        self.gestoppt = False                        # der Plan passt nicht mehr: „Weitermachen“ entfällt
        if self.stand and self.ergebnis is not None and not grund:
            return self.auffrischen()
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
        """Plan erstellen: nur lesen. Nextcloud über die gewählte Verbindung, Takeout und Album-ZIPs aus den Dateien am PC."""
        art = self.art_jetzt()
        if self.zugang_art(art) == "verbindung":
            zugang = self.app.zugang()               # fehlt etwas, sagt die App, was zu tun ist
            melden_verbunden = self.app.verbunden_melden
        else:
            if not (at.EXIFTOOL or at.exiftool_finden()):
                return self.app.zugang()             # zeigt den Hinweis auf ExifTool
            zugang, melden_verbunden = (self.pfade.get(art, ""), "", ""), (lambda version: None)
        if not zugang or not zugang[0]:
            return
        self.stand, self.uebertraegt, self.ergebnis = None, False, None
        self.auffrischen()
        self.melde("info", T("wird_geprueft"))
        aufruf, ordner = ue.pruefen_zurueck if self.zurueck else ue.pruefen, self.app.ordner.get()
        extra = {"auspacken": self.auspacken_ziel()} if self.zurueck and art in DATEI_QUELLEN else {}
        leser = LESER.get(art, art)                  # OneDrive, iCloud, eigene: alle als Album-ZIPs gelesen
        self.app.arbeiten(self, lambda melden, stopp: aufruf(*zugang, ordner, self.app.konten, melden, stopp,
                                                             melden_verbunden, leser, **extra), self._geprueft)

    def _geprueft(self, stand, fehler):
        self.balken["value"] = 0
        self.fortschritt.configure(text=sprache.text("allgemein", "bereit"))
        if fehler == "gestoppt":
            return self.melde("hinweis", T("pruefen_gestoppt"))
        if fehler:
            return self.melde("fehler", fehler + ("" if isinstance(fehler, ue.Programmfehler) else " " + T("nichts_geaendert")))
        self.stand = stand
        if self.auswahl_vorab():                     # die gewählten ZIP-Dateien sind die Auswahl
            for a in self._waehlbar():
                a["gewaehlt"] = True
        self._plan_melden()
        if stand["alben"]:
            self.gehe("schreiben" if self.auswahl_vorab() else "auswahl")
        else:
            self.auffrischen()

    def _plan_melden(self):
        (self._plan_zurueck if self.zurueck else self._plan_hin)()
        namen = [a["name"] for a in self._waehlbar() if a["gewaehlt"]]
        alben = ("\n" + A("alben_liste", namen=", ".join(namen[:8]) + (" …" if len(namen) > 8 else ""))) if namen else ""
        self.schreiben_text.configure(text=self.meldung_text + alben)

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
        holen = self._auspacken_gewaehlt()
        if holen:
            text += " " + A("auspacken_plan", fotos=W("foto", len(holen)), ziel=s.get("ziel") or "")
        if aus:
            text += " " + T("plan", "ausgelassen", anzahl=aus)
        hinweise = s.get("hinweise") or []           # vom Leser: ZIP ohne Albumname übergangen, Fotos nicht eindeutig …
        if hinweise:
            text += " " + " ".join(hinweise)
        self.melde("hinweis" if aus or hinweise else "info" if offen else "fertig", text)

    def _auspacken_gewaehlt(self):
        """Fotos der gewählten Alben, die beim Schreiben erst ausgepackt werden"""
        aus = (self.stand or {}).get("auspacken") or {}
        return {f for a in self._waehlbar() if a["gewaehlt"] for f, _t, _i in a["neu"] if f in aus}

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
        holen, stand = self._auspacken_gewaehlt(), self.stand
        fotos = {f for a in self._waehlbar() if a["gewaehlt"] for f, _t, _i in a["neu"]} - holen
        return self.app.vorbereiten(self, lambda: self.app.platz_zeilen(fotos, stand, holen),
                                    lambda platz: self._nach_rueckfrage(stand, platz))

    def _nach_rueckfrage(self, stand, platz):
        """Geschrieben wird nur mit dem Plan, zu dem die Rückfrage gehört. Ist er inzwischen verworfen (anderer Ordner,
        andere Verbindung - auch während die Rückfrage offen war), geschieht nichts; vorher gab es einen Programmfehler."""
        if self.stand is stand and self._rueckfrage(platz) and self.stand is stand:
            self._los()

    def _los(self):
        self.gewaehlt_vorher = self._gewaehlt()[0]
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
        ordner, holen = self.stand["ordner"], self._auspacken_gewaehlt()
        ziel = self.stand.get("ziel") or ""
        if "stopp" in platz:                         # zu wenig Platz zum Auspacken: nur mitteilen, nichts anfangen
            return S.rueckfrage(self.app.root, A("kein_platz"), [("ordner", (S.ordner_kurz(ziel), ziel)),
                                                                 *(z for z in platz if z != "stopp")], None,
                                sprache.text("allgemein", "schliessen"), stufe="gelb")
        return S.rueckfrage(self.app.root, T("frage", "kopf", fotos=W("foto", len(fotos))), [
            ("ordner", (S.ordner_kurz(ordner), ordner)),
            *([("text", A("auspacken_frage", fotos=W("foto", len(holen)), ziel=ziel))] if holen else []),
            ("punkte", [(True, n) for n in namen[:6]] + ([(True, "…")] if len(namen) > 6 else [])),
            ("sicherung", T("frage", "sicherung")), *platz, ("klein", self._nachher_satz(ordner))], T("frage", "ja"))

    def _nachher_satz(self, ordner):
        """Hochgeladen wird nur, was in einem Nextcloud-Ordner liegt - und das macht der Nextcloud-Client, nicht die Quelle
        des Imports (im Video vom 22.12.2026 stand dort „iCloud-Client“)."""
        if self.art_jetzt() == "nextcloud" or ue.asch.im_abgleich(os.path.join(ordner, "x")):
            return T("frage", "fotiqueta", dienst=ue.dienst_name("nextcloud"))
        return T("frage", "fotiqueta_kurz")

    def _geschrieben(self, _erg, fehler):
        s = self.stand
        dazu, fehl = sum(a["dazu"] for a in s["alben"]), sum(len(a["fehler"]) for a in s["alben"])
        text = T("geschrieben", tags=W("album_tag", dazu))
        self.ergebnis_kurz = W("album_tag", dazu)
        if s.get("ausgepackt_jetzt"):
            text += " " + A("ausgepackt", fotos=W("foto", s["ausgepackt_jetzt"]), ziel=s.get("ziel") or "")
        if s.get("sicherung"):
            text += " " + T("rueckgaengig")
            self.app.fotos_geaendert(self)
        self._fertig(text, fehler, fehl, " " + T("uebrige") + " " + text)

    def _uebertragen(self, _erg, fehler):
        s = self.stand
        dazu, fehl = sum(a["dazu"] for a in s["alben"]), sum(len(a["fehler"]) for a in s["alben"])
        text = T("aufgenommen", fotos=W("foto", dazu), alben=W("album", sum(a["dazu"] > 0 for a in s["alben"])))
        self.ergebnis_kurz = W("foto", dazu)
        if dazu or fehler:
            self.app.fotos_geaendert(self)
        if fehler and fehler != "gestoppt":
            self.stand = None                        # Stand am Server unbekannt -> erst wieder prüfen
        self._fertig(text, fehler, fehl, " " + T("nicht_fertig"))

    def _fertig(self, text, fehler, fehl, bei_abbruch):
        """Ergebnis melden; ohne Abbruch geht der Assistent zu „Fertig“ mit derselben Meldung."""
        self._fertig_melden(text, fehler, fehl, bei_abbruch)
        if not fehler or fehler == "gestoppt":
            self.ergebnis, self.gestoppt = text, fehler == "gestoppt"
            self.fertig_text.configure(text=self.meldung_text)
            self.gehe("fertig")
        else:
            self.auffrischen()

    def _fertig_melden(self, text, fehler, fehl, bei_abbruch):
        self.fortschritt.configure(text=sprache.text("allgemein", "gestoppt") if fehler == "gestoppt" else T("abgebrochen") if fehler
                                   else sprache.text("allgemein", "fertig"))
        if fehler == "gestoppt":
            return self.melde("hinweis", T("gestoppt_text" if self._gewaehlt()[1] else "gestoppt_fertig", text=text))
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
            t.insert("", "end", values=(listenpfad(foto, self.stand["ordner"]), album, grund))
        rollen = ttk.Scrollbar(k.innen, orient="vertical", command=t.yview)
        t.configure(yscrollcommand=S.balken_bei_bedarf(rollen, t))
        t.pack(side="left", fill="both", expand=True)
        f.bind("<Escape>", lambda e: f.destroy())
        S.nach_vorne(f)
        f.focus_set()
        return f
