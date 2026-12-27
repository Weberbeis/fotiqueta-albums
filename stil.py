"""Nextcloud-Alben: Aussehen. Farben, Schriften und Bausteine sind von Fotiqueta übernommen (gui_stil.py, gui_dialoge.py,
Stand 17.12.2026), damit beide Programme gleich aussehen. Häkchen und Logo liegen fertig gezeichnet in „bilder“, deshalb
ist kein Zusatzpaket nötig."""
import os
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk

import sprache

SCHRIFT = "Segoe UI"
SCHRIFT_HALBFETT = "Segoe UI Semibold"             # unter Windows vorhanden; sonst nimmt Tk eine Ersatzschrift
BG, KARTE, RAND, TEXT, GRAU, HELLGRAU = "#f3f5f9", "#ffffff", "#e2e6ee", "#1d2433", "#667085", "#98a2b3"
GESPERRT_GRUND = "#f3f4f6"             # gesperrte Knöpfe aller Arten, Schrift HELLGRAU (wie Fotiqueta)
AKZENT, AKZENT_DUNKEL, AKZENT_HELL, TITEL_BLAU = "#2a5ea8", "#204b87", "#e7eefa", "#1f4b8f"
EINGABE_RAND = "#9fb6d9"                             # Rand der hellblauen Inhalts-Eingabefelder (wie Fotiqueta)
GRUEN, GRUEN_HELL, ROT, ROT_HELL = "#166534", "#e7f6ec", "#c62828", "#fde8e8"
GELB, GELB_HELL, GELB_SCHRIFT = "#d4a106", "#fdf6d3", "#6b5200"
KNOPF_GRUND, KNOPF_RAND, KNOPF_HOVER, KNOPF_GEDRUECKT = "#f1f4f9", "#b6c0cf", "#d5deeb", "#bccfee"
PRIMAER_GEDRUECKT, NUR_LESEN_GRUND = "#5b86c6", "#e9edf3"
KPI_GRUND, KPI_LAUF_GRUND, KPI_LAUF_RAND = "#f7f9fc", "#d6e4fa", "#2a5ea8"
SEITE, SEITE_HOVER, SEITE_AKTIV, SEITE_TITEL, SEITE_LINIE = "#e9edf3", "#dce2eb", "#1f4b8f", "#5b6577", "#d3d9e3"
MENUE_BREITE = 232                                   # Pixel bei 100 %
BALKEN_GRUEN, BALKEN_GRUND = "#16a34a", "#e6eaf2"

ORDNER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bilder")
GROESSEN = (100, 125, 150, 175, 200, 250, 300)
FAKTOR = 1.0
BILDER = {}                                          # müssen am Leben bleiben, sonst verschwinden sie


def px(wert):
    return int(round(wert * FAKTOR))


def bild(name):
    """Fertig gezeichnetes Bild in der Größe, die zur Bildschirmskalierung passt; None, wenn es fehlt."""
    if name not in BILDER:
        stufe = min(GROESSEN, key=lambda g: abs(g - FAKTOR * 100))
        try:
            BILDER[name] = tk.PhotoImage(file=os.path.join(ORDNER, f"{name}_{stufe}.png"))
        except tk.TclError:
            BILDER[name] = None
    return BILDER[name]


EINFUEGEN_HOECHSTENS = 1000                          # Zeichen je Einfügen (Server, Benutzername, App-Passwort)
NAME_HOECHSTENS = 100                                # ein Album- oder Verbindungsname
ABSCHNITT_HOECHSTENS = 1500                          # Zeichen je Absatz einer Rückfrage


def text_fuer_feld(text, hoechstens):
    """Text aus der Zwischenablage für ein einzeiliges Feld: Zeilenumbrüche und doppelte Leerzeichen weg. None = zu lang"""
    if len(text) > 20 * EINFUEGEN_HOECHSTENS:        # eine ganze Webseite gar nicht erst aufräumen
        return None
    if any(z in text for z in "\r\n\t\0"):
        text = " ".join(text.replace("\0", "").split())
    return text if len(text.strip()) <= hoechstens else None


def feld_einfuegen(e):
    """Ersetzt das Einfügen in allen Eingabefeldern (wie in Fotiqueta): Ein versehentlich kopierter langer Text
    sperrte dort das Fenster. Feld.hoechstens = Grenze, Feld.melden(Text) zeigt den Hinweis auf der Seite."""
    w = e.widget
    try:
        if w.instate(["disabled"]) or w.instate(["readonly"]):
            return "break"
        roh, grenze = w.clipboard_get(), getattr(w, "hoechstens", EINFUEGEN_HOECHSTENS)
        text = text_fuer_feld(roh, grenze)
        if text is None:
            if hasattr(w, "melden"):
                w.melden(sprache.text("allgemein", "zu_lang", zeichen=len(roh), grenze=grenze))
            return "break"
        if w.selection_present():
            w.icursor("sel.first")
            w.delete("sel.first", "sel.last")
        w.insert("insert", text)
        w.xview("insert")
    except tk.TclError:                              # Zwischenablage leer oder ohne Text (z. B. ein Bild)
        pass
    return "break"


def einrichten(root):
    """Skalierung, Programmsymbol und ttk-Stile wie Fotiqueta (gui_stil.richte_neuen_stil_ein)."""
    global FAKTOR
    FAKTOR = max(1.0, root.winfo_fpixels("1i") / 96)
    BILDER.clear()
    if os.name == "nt":
        try:
            root.iconbitmap(default=os.path.join(ORDNER, "Symbol.ico"))
        except tk.TclError:
            pass
    root.configure(bg=BG)
    root.bind_class("TEntry", "<<Paste>>", feld_einfuegen)
    st = ttk.Style(root)
    st.theme_use("clam")
    st.configure(".", font=(SCHRIFT, 9), background=KARTE, foreground=TEXT)
    for s in ("TFrame", "TLabel"):
        st.configure(s, background=KARTE, foreground=TEXT)
    st.configure("TEntry", fieldbackground="white", bordercolor=RAND, lightcolor=RAND, darkcolor=RAND, padding=(5, 3))
    st.map("TEntry", bordercolor=[("readonly", RAND), ("focus", AKZENT)],
           lightcolor=[("readonly", RAND), ("focus", AKZENT)],
           fieldbackground=[("disabled", "#f6f7f9"), ("readonly", NUR_LESEN_GRUND)], foreground=[("disabled", HELLGRAU)])
    # Eingabefelder für Inhalte (Albumname) hellblau mit blauem Rand, davor ein Stift ✎ (wie Fotiqueta, Eingabe.TEntry)
    st.configure("Eingabe.TEntry", fieldbackground=AKZENT_HELL, bordercolor=EINGABE_RAND, lightcolor=EINGABE_RAND, darkcolor=EINGABE_RAND)
    st.map("Eingabe.TEntry", bordercolor=[("focus", AKZENT), ("hover", AKZENT)], lightcolor=[("focus", AKZENT), ("hover", AKZENT)],
           darkcolor=[("focus", AKZENT), ("hover", AKZENT)], fieldbackground=[("disabled", "#f6f7f9")], foreground=[("disabled", HELLGRAU)])
    st.configure("TButton", background=KNOPF_GRUND, bordercolor=KNOPF_RAND, lightcolor=KNOPF_GRUND, darkcolor=KNOPF_GRUND,
                 foreground=TEXT, padding=(10, 4), relief="solid", borderwidth=1, focuscolor=KNOPF_GRUND)
    st.map("TButton", background=[("disabled", "#f3f4f6"), ("pressed", KNOPF_GEDRUECKT), ("active", KNOPF_HOVER)],
           bordercolor=[("disabled", RAND), ("pressed", AKZENT_DUNKEL), ("active", AKZENT), ("focus", AKZENT)],
           foreground=[("disabled", HELLGRAU), ("pressed", AKZENT_DUNKEL), ("active", AKZENT_DUNKEL)],
           lightcolor=[("pressed", KNOPF_GEDRUECKT), ("active", KNOPF_HOVER)],
           darkcolor=[("pressed", KNOPF_GEDRUECKT), ("active", KNOPF_HOVER)])
    for name, farbe, dunkel, gedrueckt in (("Primaer.TButton", AKZENT, AKZENT_DUNKEL, PRIMAER_GEDRUECKT),
                                           ("Stopp.TButton", ROT, "#a51f1f", "#e05a5a")):
        st.configure(name, background=farbe, foreground="white", bordercolor=farbe, lightcolor=farbe, darkcolor=farbe,
                     focuscolor=farbe, font=(SCHRIFT, 9, "bold"))
        # wie Fotiqueta Schritt 469 (Regel „gesperrt … nie hellblau“): gesperrt grau mit hellgrauer Schrift
        flaeche = [("disabled", GESPERRT_GRUND), ("pressed", gedrueckt), ("active", dunkel)]
        st.map(name, background=flaeche, lightcolor=flaeche, darkcolor=flaeche,
               bordercolor=[("disabled", KNOPF_RAND), ("pressed", gedrueckt), ("active", dunkel), ("focus", AKZENT_DUNKEL)],
               foreground=[("disabled", HELLGRAU), ("active", "white")])
        st.configure("Gross." + name, font=(SCHRIFT, 11, "bold"), padding=(16, 6))
    st.configure("Gross.TButton", font=(SCHRIFT, 11), padding=(16, 6))
    st.configure("Horizontal.TProgressbar", troughcolor=BALKEN_GRUND, background=BALKEN_GRUEN, bordercolor=BALKEN_GRUND,
                 lightcolor=BALKEN_GRUEN, darkcolor=BALKEN_GRUEN, thickness=px(10), borderwidth=0)
    st.layout("Vertical.TScrollbar", [("Vertical.Scrollbar.trough", {"sticky": "ns", "children": [
        ("Vertical.Scrollbar.thumb", {"expand": "1", "sticky": "nswe"})]})])
    st.configure("Vertical.TScrollbar", troughcolor="#e4e8f0", background="#9aa5b8", bordercolor="#e4e8f0",
                 lightcolor="#9aa5b8", darkcolor="#9aa5b8", arrowsize=px(11), width=px(11), gripcount=0)
    auf = [("pressed", AKZENT_DUNKEL), ("active", AKZENT)]
    st.map("Vertical.TScrollbar", background=auf, lightcolor=auf, darkcolor=auf)
    st.configure("Treeview", font=(SCHRIFT, 9), rowheight=px(26), background="white", fieldbackground="white",
                 foreground=TEXT, bordercolor=RAND, lightcolor=RAND, darkcolor=RAND)
    st.configure("Treeview.Heading", font=(SCHRIFT, 9, "bold"), background="#f5f7fb", foreground=GRAU, bordercolor=RAND,
                 relief="flat", padding=(px(6), px(4)))
    st.map("Treeview.Heading", background=[("active", "#f5f7fb")])
    st.map("Treeview", background=[("selected", AKZENT_HELL)], foreground=[("selected", TEXT)])
    st.configure("Gefahr.TButton", foreground=ROT)
    st.map("Gefahr.TButton", foreground=[("disabled", HELLGRAU), ("active", ROT)],
           background=[("disabled", "#f3f4f6"), ("pressed", ROT_HELL), ("active", KNOPF_HOVER)],
           bordercolor=[("disabled", RAND), ("pressed", ROT), ("active", ROT), ("focus", ROT)])
    st.configure("TCombobox", fieldbackground="white", bordercolor=RAND, lightcolor=RAND, darkcolor=RAND, padding=(5, 3),
                 arrowsize=px(13))
    fokus = [("focus", AKZENT), ("active", AKZENT)]
    st.map("TCombobox", bordercolor=fokus, lightcolor=fokus, darkcolor=fokus,
           fieldbackground=[("disabled", "#f6f7f9"), ("readonly", "white")], foreground=[("disabled", HELLGRAU)],
           selectbackground=[("!focus", "white"), ("focus", "white")], selectforeground=[("!focus", TEXT), ("focus", TEXT)])
    root.option_add("*TCombobox*Listbox.font", (SCHRIFT, 9))
    if bild("pfeil"):
        try:
            st.element_create("Fq.Combobox.downarrow", "image", bild("pfeil"), ("disabled", bild("pfeil_aus")),
                              ("active", bild("pfeil_aktiv")), sticky="", padding=(px(6), 0))
        except tk.TclError:
            pass
        st.layout("TCombobox", [("Combobox.field", {"sticky": "nswe", "children": [
            ("Fq.Combobox.downarrow", {"side": "right", "sticky": "ns"}),
            ("Combobox.padding", {"expand": "1", "sticky": "nswe", "children": [("Combobox.textarea", {"sticky": "nswe"})]})]})])
    if bild("leer"):                                 # Häkchen wie in Fotiqueta
        try:
            st.element_create("Fq.Checkbutton.indicator", "image", bild("leer"), ("disabled", "selected", bild("aus_voll")),
                              ("disabled", bild("aus_leer")), ("selected", bild("voll")), sticky="w")
        except tk.TclError:                          # schon vorhanden (zweites Fenster im selben Programm)
            pass
        st.layout("TCheckbutton", [("Checkbutton.padding", {"sticky": "nswe", "children": [
            ("Fq.Checkbutton.indicator", {"side": "left", "sticky": ""}),
            ("Checkbutton.focus", {"side": "left", "sticky": "w", "children": [
                ("Checkbutton.label", {"sticky": "nswe"})]})]})])
    st.configure("TCheckbutton", background=KARTE, foreground=TEXT)
    st.map("TCheckbutton", background=[("disabled", KARTE), ("active", KARTE)], foreground=[("disabled", HELLGRAU)])
    # Liste ohne Aufklapp-Dreieck: Häkchen und Albumname beginnen ganz links
    st.layout("Haken.Treeview.Item", [("Treeitem.padding", {"sticky": "nswe", "children": [
        ("Treeitem.image", {"side": "left", "sticky": ""}), ("Treeitem.text", {"side": "left", "sticky": ""})]})])
    st.configure("Haken.Treeview.Item", padding=(px(6), 0, 0, 0))


class Hinweis:
    """Kleines dunkles Hilfefenster beim Darüberfahren (wie gui_dialoge.Hinweis)."""

    def __init__(self, widget, text):
        self.widget, self.text, self.fenster, self._plan = widget, text, None, None
        widget.bind("<Enter>", self._geplant, add="+")
        for e in ("<Leave>", "<ButtonPress>", "<Destroy>"):
            widget.bind(e, self.verstecke, add="+")

    def _geplant(self, _e=None):
        if self._plan is None and self.text:
            self._plan = self.widget.after(450, self.zeige)

    def zeige(self):
        self._plan = None
        w = self.widget
        if self.fenster or not self.text:
            return
        self.fenster = f = tk.Toplevel(w)
        f.wm_overrideredirect(True)
        f.withdraw()
        tk.Label(f, text=self.text, justify="left", wraplength=px(380), bg=TEXT, fg="white", font=(SCHRIFT, 9), padx=10,
                 pady=7).pack()
        f.update_idletasks()
        haupt = w.winfo_toplevel()                   # im Fenster bleiben, dann liegt es auch nie unter der Taskleiste
        x = min(w.winfo_pointerx() + 14, haupt.winfo_rootx() + haupt.winfo_width() - f.winfo_reqwidth())
        y = w.winfo_rooty() + w.winfo_height() + 4
        if y + f.winfo_reqheight() > haupt.winfo_rooty() + haupt.winfo_height():
            y = w.winfo_rooty() - f.winfo_reqheight() - 4
        f.wm_geometry(f"+{x}+{y}")
        f.deiconify()

    def verstecke(self, _e=None):
        if self._plan is not None:
            try:
                self.widget.after_cancel(self._plan)
            except tk.TclError:
                pass
            self._plan = None
        if self.fenster:
            self.fenster.destroy()
            self.fenster = None


def an(widget, ja):
    """Bedienbar oder ausgegraut"""
    widget.configure(state="normal" if ja else "disabled")


def ordner_oeffnen(pfad):
    if os.name == "nt" and os.path.isdir(pfad):
        os.startfile(pfad)


def frage(eltern, text, grund=KARTE):
    """Kleines „?“ mit Erklärung beim Darüberfahren."""
    f = tk.Label(eltern, text="?", font=(SCHRIFT, 8, "bold"), fg=AKZENT, bg=AKZENT_HELL, width=2, cursor="question_arrow")
    f.hinweis = Hinweis(f, text)
    return f


def marke(eltern, titel, unter, logo="logo", groesse=16, programmname=False):
    """Logo, Name in tiefem Blau und kleiner grauer Untertitel (Kopf jedes Fensters). programmname: Die zweite Zeile ist
    Teil des Namens („Albums“) - fett im selben Blau, etwas kleiner als der Name, davor die Fotokarten aus dem Logo
    (Nutzer 23.12.2026: vorher so breit gezogen wie „Fotiqueta“ und damit größer als der Name, das passte nicht zum Logo)."""
    m = tk.Frame(eltern, bg=KARTE)
    b = bild(logo)
    if b:
        tk.Label(m, image=b, bg=KARTE).pack(side="left")
    t = tk.Frame(m, bg=KARTE)
    t.pack(side="left", padx=(px(8), 0))
    tk.Label(t, text=titel, font=(SCHRIFT, groesse, "bold"), fg=TITEL_BLAU, bg=KARTE).pack(anchor="w")
    m.symbol = None
    if not programmname:
        m.unter = tk.Label(t, text=unter, font=(SCHRIFT, 8), fg=GRAU, bg=KARTE)
        m.unter.pack(anchor="w")
        return m
    # Zeile „Fotokarten + Albums“ genau so breit wie der Name darüber (gemessen - Segoe UI läuft breiter als andere
    # Schriften, Nutzer 23.12.2026: „Albums“ stand rechts vor): Abstand nach Maß, notfalls die Schrift etwas kleiner
    b2, breite = bild("album"), tkfont.Font(t, family=SCHRIFT, size=groesse, weight="bold").measure(titel)
    symbol = b2.width() if b2 else 0
    for g in range(groesse - 2, groesse - 6, -1):
        schrift = tkfont.Font(t, family=SCHRIFT, size=g, weight="bold")
        frei = breite - symbol - schrift.measure(unter)
        if frei >= px(4) or not b2:
            break
    rand = 3                                         # so weit steht der Text eines Labels innen (Rahmen 2 + Abstand 1)
    zeile = tk.Frame(t, bg=KARTE)
    zeile.pack(anchor="w", padx=(rand, 0))
    if b2:
        m.symbol = tk.Label(zeile, image=b2, bg=KARTE, bd=0, padx=0)
        m.symbol.pack(side="left", padx=(0, max(frei, px(4))))
    m.unter = tk.Label(zeile, text=unter, font=schrift, fg=TITEL_BLAU, bg=KARTE, bd=0, padx=0)
    m.unter.schrift = schrift                        # sonst räumt Tk die Schrift weg
    m.unter.pack(side="left")
    m.zeile, m.name_breite = zeile, breite
    return m


def link(eltern, text, befehl, hinweis):
    """Unterstrichener Text wie „Anleitung“ oben rechts in Fotiqueta"""
    l = tk.Label(eltern, text=text, fg=AKZENT, bg=KARTE, cursor="hand2", font=(SCHRIFT, 9, "underline"))
    l.bind("<Button-1>", lambda e: befehl())
    l.hinweis = Hinweis(l, hinweis)
    return l


def schild(label, text, art):
    """Status-Schild im Kopf: ok (grün), fehler (rot), hinweis (gelb), grau (noch nicht geprüft)."""
    fg, bg = {"ok": (GRUEN, GRUEN_HELL), "fehler": (ROT, ROT_HELL), "hinweis": (GELB_SCHRIFT, GELB_HELL),
              "grau": (GRAU, "#eef1f6")}[art]
    label.configure(text="● " + text, fg=fg, bg=bg, font=(SCHRIFT, 8, "bold"), padx=8, pady=3)


def karte(eltern, titel, hilfe=None, untertitel=None):
    """Weiße Karte mit blauer Überschrift (wie „Technik & System“). Inhalt in .innen"""
    k = tk.Frame(eltern, bg=KARTE)
    kopf = tk.Frame(k, bg=KARTE)
    kopf.pack(fill="x", padx=px(14), pady=(px(10), 0))
    k.titel = tk.Label(kopf, text=titel, font=(SCHRIFT, 10, "bold"), fg=AKZENT_DUNKEL, bg=KARTE)
    k.titel.pack(side="left")
    k.frage = None
    if hilfe:
        k.frage = frage(kopf, hilfe)
        k.frage.pack(side="left", padx=px(8))
    if untertitel:
        tk.Label(k, text=untertitel, font=(SCHRIFT, 9), fg=GRAU, bg=KARTE, anchor="w", justify="left").pack(
            fill="x", padx=px(14), pady=(px(4), 0))
    k.innen = tk.Frame(k, bg=KARTE)
    k.innen.pack(fill="both", expand=True, padx=px(14), pady=(px(6), px(10)))
    return k


# Symbole der Windows-Symbolschrift; fehlt sie, das einfache Zeichen
SYMBOLE = {"wolke": ("\ue898", "↑"), "haus": ("\ue896", "↓"), "stecker": ("\ue71b", "☁"), "zahnrad": ("\ue713", "⚙"),
           "zurueck": ("\ue777", "⟲"), "album": ("\ue8b9", "▣")}


def symbol(widget, name, groesse):
    """-> (Zeichen, Schrift)"""
    da = set(tkfont.families(widget))
    schrift = next((f for f in ("Segoe Fluent Icons", "Segoe MDL2 Assets") if f in da), None)
    return (SYMBOLE[name][0], (schrift, groesse)) if schrift else (SYMBOLE[name][1], (SCHRIFT, groesse))


def symbol_bild(name, fassung=""):
    """Selbst gezeichnetes Symbol (docs/symbole_bauen.py): Import, Export, Verbindungen; None = Zeichen aus der Symbolschrift.
    fassung: „“ = Menü, „_weiss“ = gewählter Menüeintrag, „_gross“ = Seitenkopf"""
    return bild(f"sym_{name}{fassung}") if name in ("haus", "wolke", "stecker") else None


def symbol_label(eltern, name, groesse, farbe, grund, fassung=""):
    """Label mit dem gezeichneten Symbol, sonst mit dem Zeichen"""
    b = symbol_bild(name, fassung)
    zeichen, schrift = symbol(eltern, name, groesse)
    # Leerzeichen in der Symbolschrift: So ist die Zeile genauso hoch wie die mit einem Zeichen daraus
    return tk.Label(eltern, image=b, text=" ", font=schrift, compound="center", bg=grund) if b else tk.Label(eltern, text=zeichen, font=schrift, fg=farbe, bg=grund)


def seitenkopf(eltern, symbol_name, titel, untertitel):
    """Symbol, großer Titel und grauer Satz am Anfang jeder Seite."""
    k = tk.Frame(eltern, bg=BG)
    k.columnconfigure(0, minsize=px(38))
    symbol_label(k, symbol_name, 17, TITEL_BLAU, BG, "_gross").grid(row=0, column=0, sticky="w")
    k.titel = tk.Label(k, text=titel, font=(SCHRIFT, 17, "bold"), fg=TITEL_BLAU, bg=BG)
    k.titel.grid(row=0, column=1, sticky="w")
    # Der Satz bricht um, wenn er nicht in eine Zeile passt (Durchsicht 23.12.2026: Auf „Verbindungen“ war er in allen
    # drei Sprachen am Rand abgeschnitten - auch im breiten Fenster)
    k.columnconfigure(1, weight=1)
    k.unter = tk.Label(k, text=untertitel, font=(SCHRIFT, 9), fg=GRAU, bg=BG, justify="left", anchor="w")
    k.unter.grid(row=1, column=1, sticky="ew", pady=(2, 0))
    k.bind("<Configure>", lambda e: e.widget is k and k.unter.configure(wraplength=max(px(200), e.width - px(38) - 4)), add="+")
    return k


class Menue(tk.Frame):
    """Helle Seitenleiste wie in Fotiqueta. seiten = [(Schlüssel, Symbol, Titel, Gruppe)], Gruppe „system“ steht unten."""

    def __init__(self, eltern, seiten, geklickt):
        super().__init__(eltern, bg=SEITE_LINIE, width=px(MENUE_BREITE) + 1)
        self.pack_propagate(False)
        self.teile, self.schilder, self.aktiv = {}, {}, None
        self._reihe = []                         # [(Widget, pack-Angaben, Schlüssel oder None für Überschrift, Gruppe)] oben
        innen = tk.Frame(self, bg=SEITE)
        innen.pack(side="left", fill="both", expand=True, padx=(0, 1))
        unten = tk.Frame(innen, bg=SEITE)
        unten.pack(side="bottom", fill="x", pady=(0, px(14)))
        gruppe_vorher = None
        for schl, symbol_name, titel, gruppe in seiten:
            ziel = unten if gruppe == "system" else innen
            if gruppe != gruppe_vorher:
                if ziel is unten:
                    tk.Frame(ziel, bg=SEITE_LINIE, height=1).pack(fill="x", padx=px(16))
                kopf = tk.Label(ziel, text=sprache.text("haupt", "gruppen", gruppe), font=(SCHRIFT, 8, "bold"), fg=SEITE_TITEL,
                                bg=SEITE, anchor="w")
                angaben = dict(fill="x", padx=px(20), pady=(px(16) if ziel is innen else px(12), px(6)))
                kopf.pack(**angaben)
                if ziel is innen:
                    self._reihe.append((kopf, angaben, None, gruppe))
                gruppe_vorher = gruppe
            z = tk.Frame(ziel, bg=SEITE, cursor="hand2", takefocus=1, highlightthickness=1, highlightbackground=SEITE,
                         highlightcolor=AKZENT)
            z.pack(fill="x", padx=px(12), pady=1)
            if ziel is innen:
                self._reihe.append((z, dict(fill="x", padx=px(12), pady=1), schl, gruppe))
            s = symbol_label(z, symbol_name, 12, TEXT, SEITE)
            s.symbol = symbol_name
            s.pack(side="left", padx=(px(10), px(8)), pady=px(6))
            t = tk.Label(z, text=titel, font=(SCHRIFT, 10), fg=TEXT, bg=SEITE, anchor="w")
            t.pack(side="left", fill="x", expand=True)
            zahl = tk.Label(z, font=(SCHRIFT, 8, "bold"), padx=6)
            for w in (z, s, t, zahl):
                w.bind("<Button-1>", lambda e, k=schl: geklickt(k))
            for w in (z, s, t):
                w.bind("<Enter>", lambda e, k=schl: self._farbe(k, True))
                w.bind("<Leave>", lambda e, k=schl: self._farbe(k))
            for taste in ("<Return>", "<space>"):
                z.bind(taste, lambda e, k=schl: geklickt(k))
            self.teile[schl], self.schilder[schl] = (z, s, t), zahl

    def ausblenden(self, versteckt):
        """Nutzer 21.12.2026: diese Einträge (Schlüssel) nicht zeigen; eine Gruppe ohne sichtbaren Eintrag verliert auch
        ihre Überschrift. Die Reihenfolge bleibt."""
        for w, _a, _s, _g in self._reihe:
            w.pack_forget()
        da = {(g, schl) for _w, _a, schl, g in self._reihe if schl and schl not in versteckt}
        for w, angaben, schl, g in self._reihe:
            if (schl is None and any(g2 == g for g2, _ in da)) or (g, schl) in da:
                w.pack(**angaben)

    def _farbe(self, schl, darueber=False):
        z, s, t = self.teile[schl]
        an = schl == self.aktiv
        bg = SEITE_AKTIV if an else SEITE_HOVER if darueber else SEITE
        for w in (z, s, t):
            w.configure(bg=bg)
        z.configure(highlightbackground=bg)
        b = symbol_bild(s.symbol, "_weiss" if an else "")
        s.configure(**({"image": b} if b else {"fg": "white" if an else TEXT}))
        t.configure(fg="white" if an else TEXT, font=(SCHRIFT, 10, "bold" if an else "normal"))

    def titel(self, schl, text):
        """Titel eines Eintrags ändern (z. B. „Fotos → Google Fotos“ nach dem Wechsel der Verbindung)"""
        self.teile[schl][2].configure(text=text)

    def waehlen(self, schl):
        self.aktiv = schl
        for k in self.teile:
            self._farbe(k)

    def schild(self, schl, text=None, art="zahl"):
        """Kleines Schild neben dem Titel: Zahl (blau), „✓“ (grün), „!“ (gelb), „…“ (Arbeit läuft); None = weg"""
        l = self.schilder[schl]
        if text is None:
            return l.pack_forget()
        fg, bg = {"zahl": (AKZENT, "white"), "gut": (GRUEN, GRUEN_HELL), "hinweis": (GELB_SCHRIFT, GELB_HELL),
                  "arbeit": (AKZENT, AKZENT_HELL)}[art]
        l.configure(text=text, fg=fg, bg=bg)
        l.pack(side="right", padx=(0, px(10)))


class Meldung(tk.Frame):
    """Farbiger Kasten mit Punkt: info (blau), fertig (grün), hinweis (gelb), fehler (rot)."""
    ARTEN = {"info": (AKZENT_HELL, AKZENT, TEXT), "fertig": (GRUEN_HELL, GRUEN, GRUEN),
             "hinweis": (GELB_HELL, GELB, TEXT), "fehler": (ROT_HELL, ROT, ROT)}

    def __init__(self, eltern):
        super().__init__(eltern, padx=px(10), pady=px(7))
        self.punkt = tk.Label(self, text="●", font=(SCHRIFT, 9, "bold"))
        self.punkt.pack(side="left", anchor="n")
        self.text = tk.Label(self, font=(SCHRIFT, 9), justify="left", anchor="w")
        self.text.pack(side="left", fill="x", expand=True, padx=(px(6), 0))
        self.bind("<Configure>", lambda e: self.text.configure(wraplength=max(200, e.width - px(48))))

    def setzen(self, art, text):
        grund, punkt, schrift = self.ARTEN[art]
        self.configure(bg=grund)
        self.punkt.configure(bg=grund, fg=punkt)
        self.text.configure(bg=grund, fg=schrift, text=text)


class Statuswerte(tk.Frame):
    """Reihe kleiner Kästchen „Zahl Bezeichnung“ (wie unter „Fotos taggen“). werte: [(Schlüssel, Titel, Farbe, im Lauf blau)]"""

    def __init__(self, eltern, werte):
        super().__init__(eltern, bg=KARTE)
        self.teile = {}
        for i, (schl, titel, farbe, lauf) in enumerate(werte):
            f = tk.Frame(self, bg=KPI_GRUND, highlightthickness=2, highlightbackground=RAND)
            f.pack(side="left", fill="x", expand=True, padx=(0, 0 if i == len(werte) - 1 else px(8)))
            w = tk.Label(f, text="–", font=(SCHRIFT, 12, "bold"), fg=farbe, bg=KPI_GRUND)
            w.pack(side="left", padx=(px(10), px(6)), pady=px(2))
            t = tk.Label(f, text=titel, font=(SCHRIFT, 8), fg=GRAU, bg=KPI_GRUND)
            t.pack(side="left", pady=px(2))
            self.teile[schl] = (f, w, t, lauf)

    def setzen(self, **werte):
        for schl, text in werte.items():
            self.teile[schl][1].configure(text=text)

    def titel(self, schl, text):
        self.teile[schl][2].configure(text=text)

    def hervorheben(self, an):
        for f, w, t, lauf in self.teile.values():
            if lauf:
                grund = KPI_LAUF_GRUND if an else KPI_GRUND
                f.configure(bg=grund, highlightbackground=KPI_LAUF_RAND if an else RAND)
                w.configure(bg=grund)
                t.configure(bg=grund, fg=TEXT if an else GRAU)


def nach_vorne(fenster):
    """Neue Fenster nie hinter dem Hauptfenster: Windows holt es manchmal kurz danach noch einmal vor (wie in Fotiqueta)"""
    def holen():
        if fenster.winfo_exists():
            fenster.lift()

    def abmelden(e):
        if e.widget is fenster:                      # beim Schließen: sonst „invalid command name …holen“
            for i in ids:
                try:
                    fenster.after_cancel(i)
                except tk.TclError:
                    pass
    holen()
    ids = [fenster.after(ms, holen) for ms in (80, 300)]
    fenster.bind("<Destroy>", abmelden, add="+")


def ordner_kurz(pfad, teile=2):
    """„D:\\NextCloud\\Fotos\\Urlaub“ -> „…\\Fotos\\Urlaub“ (der volle Pfad steht im Hinweis)"""
    stuecke = [t for t in pfad.replace("/", "\\").split("\\") if t]
    return pfad if len(stuecke) <= teile + 1 else "…\\" + "\\".join(stuecke[-teile:])


def ampel_symbol(eltern, stufe):
    """Kreis in der Ampelfarbe wie gui_dialoge._ampel_symbol von Fotiqueta: frage/info blau, gelb und rot mit „!“, grün mit ✓"""
    farbe, zeichen, schrift = {"rot": (ROT, "!", "white"), "gelb": (GELB, "!", TEXT), "gruen": (GRUEN, "✓", "white"),
                               "frage": (AKZENT, "?", "white")}.get(stufe, (AKZENT, "i", "white"))
    d = px(32)
    c = tk.Canvas(eltern, width=d, height=d, highlightthickness=0, bd=0, bg=KARTE)
    c.create_oval(1, 1, d - 1, d - 1, fill=farbe, outline=farbe)
    c.create_text(d / 2, d / 2, text=zeichen, fill=schrift, font=(SCHRIFT, 13 if zeichen == "✓" else 15, "bold"))
    c.ampel = stufe                                  # für Tests
    return c


KOPF_FARBE = {"rot": ROT, "gelb": TEXT, "gruen": GRUEN}


def abschnitte_zeigen(rahmen, abschnitte):
    """Gegliedert wie Fotiqueta (gui_dialoge._abschnitte_zeigen): text normal, punkte = Liste ✓/–, ordner = (gekürzt, voll) fett mit
    Hinweis, sicherung grün, hinweis gelber Kasten, fehler roter Kasten, klein grau."""
    breite = px(470)
    for art, text in abschnitte:
        if art == "ordner":
            anzeige, voll = text
            l = tk.Label(rahmen, text=anzeige, font=(SCHRIFT, 9, "bold"), fg=TEXT, bg=KARTE, anchor="w", justify="left", wraplength=breite)
            l.pack(anchor="w", pady=(px(8), 0))
            l.hinweis = Hinweis(l, voll)
            continue
        if art == "punkte":
            f = tk.Frame(rahmen, bg=KARTE)
            f.pack(anchor="w", pady=(px(8), 0))
            for z, (an, eintrag) in enumerate(text):
                tk.Label(f, text="✓" if an else "–", font=(SCHRIFT, 10, "bold"), fg=GRUEN if an else GRAU, bg=KARTE, width=2,
                         anchor="w").grid(row=z, column=0, sticky="nw")
                tk.Label(f, text=_kurz(eintrag), font=(SCHRIFT, 9), fg=TEXT if an else GRAU, bg=KARTE, justify="left", anchor="w",
                         wraplength=breite - px(30)).grid(row=z, column=1, sticky="w")
            continue
        text = _kurz(text)
        if art in ("hinweis", "fehler"):
            grund, punkt, schrift = (GELB_HELL, GELB, (SCHRIFT, 9)) if art == "hinweis" else (ROT_HELL, ROT, (SCHRIFT, 9, "bold"))
            f = tk.Frame(rahmen, bg=grund, padx=px(10), pady=px(7))
            f.pack(anchor="w", fill="x", pady=(px(10), 0))
            tk.Label(f, text="●", font=schrift, fg=punkt, bg=grund).pack(side="left", anchor="n")
            tk.Label(f, text=text, font=schrift, fg=ROT if art == "fehler" else TEXT, bg=grund, justify="left", anchor="w",
                     wraplength=breite - px(40)).pack(side="left", padx=(px(6), 0))
            continue
        groesse, fg = {"sicherung": (9, GRUEN), "klein": (8, GRAU)}.get(art, (9, TEXT))
        tk.Label(rahmen, text=text, font=(SCHRIFT, groesse), fg=fg, bg=KARTE, justify="left", anchor="w", wraplength=breite).pack(
            anchor="w", pady=(px(8), 0))


def _kurz(text):
    return text[:ABSCHNITT_HOECHSTENS].rstrip() + " …" if len(text) > ABSCHNITT_HOECHSTENS else text


def rueckfrage(eltern, kopf, abschnitte, ja, nein=None, knopf="Primaer.TButton", stufe="frage"):
    """Rückfrage nach dem Muster der Start-Rückfrage von Fotiqueta (gui_dialoge.rueckfrage/waehle_knopf): Überschrift mit
    gezeichnetem Symbol in Ampelfarbe (stufe: frage, info, gruen, gelb, rot), gegliederte Abschnitte (siehe abschnitte_zeigen),
    Knöpfe mit Verb. -> True bei ja. ja=None: nur eine Mitteilung mit dem Knopf „nein“."""
    d = tk.Toplevel(eltern, bg=KARTE)
    d.title(sprache.text("allgemein", "titel"))
    d.transient(eltern)
    d.resizable(False, False)
    erg = {"ja": False}

    def zu(wert):
        erg["ja"] = wert
        d.destroy()
    unten = tk.Frame(d, bg=KARTE)                    # zuerst, damit die Knöpfe auch bei langem Text sichtbar bleiben
    unten.pack(side="bottom", anchor="e", padx=px(18), pady=(px(4), px(14)))
    r = tk.Frame(d, bg=KARTE)
    r.pack(padx=px(18), pady=(px(16), px(4)), fill="x")
    z = tk.Frame(r, bg=KARTE)
    z.pack(anchor="w", pady=(0, px(2)))
    d.symbol = ampel_symbol(z, stufe)
    d.symbol.pack(side="left", padx=(0, px(10)))
    tk.Label(z, text=kopf, font=(SCHRIFT, 11, "bold"), fg=KOPF_FARBE.get(stufe, AKZENT_DUNKEL), bg=KARTE, justify="left",
             wraplength=px(430)).pack(side="left")
    abschnitte_zeigen(r, [a for a in abschnitte if a])
    if ja:
        d.ja = ttk.Button(unten, text=ja, style=knopf, command=lambda: zu(True))
        d.ja.pack(side="left")
    d.nein = ttk.Button(unten, text=nein or sprache.text("allgemein", "abbrechen"), command=lambda: zu(False),
                        style="TButton" if ja else "Primaer.TButton")
    d.nein.pack(side="left", padx=(px(8), 0))
    d.protocol("WM_DELETE_WINDOW", lambda: zu(False))
    d.bind("<Escape>", lambda e: zu(False))
    d.bind("<Return>", lambda e: e.widget.invoke() if isinstance(e.widget, ttk.Button) else None)
    d.update_idletasks()
    x = eltern.winfo_rootx() + max(0, (eltern.winfo_width() - d.winfo_reqwidth()) // 2)
    y = eltern.winfo_rooty() + max(0, (eltern.winfo_height() - d.winfo_reqheight()) // 3)
    hoch = min(d.winfo_reqheight(), d.winfo_screenheight() - px(90))
    y = max(0, min(y, d.winfo_screenheight() - px(80) - hoch))
    d.geometry(f"{d.winfo_reqwidth()}x{hoch}+{x}+{y}")
    eltern.rueckfrage = d                            # für Tests
    nach_vorne(d)
    d.nein.focus_set()
    try:
        d.grab_set()
    except tk.TclError:
        pass
    eltern.wait_window(d)
    return erg["ja"]


def balken_bei_bedarf(balken, vor):
    """yscrollcommand: Der Rollbalken erscheint nur, wenn nicht alles hineinpasst."""
    def setzen(erst, letzt):
        balken.set(erst, letzt)
        if float(erst) <= 0.0 and float(letzt) >= 1.0:
            balken.pack_forget()
        elif not balken.winfo_manager():
            balken.pack(side="right", fill="y", before=vor)
    return setzen
