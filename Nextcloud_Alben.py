"""Nextcloud-Alben: gleicht Alben zwischen den Album-Tags der Fotos (von Fotiqueta) und Nextcloud ab.

Hauptfenster nach dem Aufbau von Fotiqueta: oben Fotoordner und Nextcloud-Verbindung, links das Menü, rechts die Seite.
Die Seiten stehen in seite_*.py, die Arbeit in uebertragung.py, album_tags.py, album_schreiben.py und nc_schnittstelle.py."""
import os
import queue
import sys
import threading
import time
import tkinter as tk
import tkinter.font as tkfont
import traceback
from tkinter import filedialog, ttk

import aktualisierung
import album_tags as at
import dienst_basis as db
import merker
import nc_schnittstelle as nc
import sicherung
import sprache
import stil as S
import uebergabe
import uebertragung as ue
import verknuepfung
from seite_alben import AlbenSeite
from seite_sicherungen import SicherungenSeite
from seite_system import AUSBLENDBAR, SystemSeite
from seite_umbenennen import UmbenennenSeite
from seite_verbindungen import VerbindungenSeite
from verbindungen import Verbindungen

NAME = "Fotiqueta"                                     # wie im Kopf von Fotiqueta (Wunsch des Nutzers, 17.12.2026)
T = sprache.bereich("haupt")
EXE = os.path.abspath(sys.executable) if getattr(sys, "frozen", False) else None
# Nutzer 22.12.2026: Import und Export als Assistenten (seite_alben.py), je ein Eintrag im Menü. Die Quelle des Imports
# (Nextcloud, Google-Takeout, Album-ZIPs) bzw. die Nextcloud des Exports wählt Schritt 1 - nicht mehr der Menüeintrag.
EINTRAEGE = {"hin": ("hin", "nextcloud"), "zurueck": ("zurueck", None)}
# Nutzer 22.12.2026: Import steht oben, dann Export
SEITEN = (("zurueck", "haus", "import"), ("hin", "wolke", "export"), ("alben", "album", "werkzeuge"),
          ("sicherungen", "zurueck", "werkzeuge"), ("verbindungen", "stecker", "system"), ("system", "zahnrad", "system"))


def unter():
    return sprache.text("allgemein", "name_unter")


class App:
    def __init__(self, root, konten=None, uebergabe_start=None):
        self.root, self.post, self.exe = root, queue.Queue(), EXE
        self._eingang_zeit = 0.0                     # wann zuletzt im Übergabe-Eingang nachgesehen wurde
        self.laeuft, self.arbeitet, self.schliesst, self.version = False, None, False, None
        self.stopp, self._probe, self.schreibt, self._sucht = threading.Event(), 0, False, False
        self.konten = nc.client_konten() if konten is None else konten
        self.verbindungen = Verbindungen(self.konten)
        sprache.dienst_jetzt = self.dienst                                   # {dienst} in Texten ohne eigene Angabe
        gemerkt = merker.lesen().get("exiftool")
        if isinstance(gemerkt, str) and os.path.isfile(gemerkt):
            at.EXIFTOOL = [gemerkt]
        S.einrichten(root)
        px = S.px
        root.title(sprache.text("allgemein", "titel"))
        breit, hoch = min(px(1232), root.winfo_screenwidth() - px(40)), min(px(860), root.winfo_screenheight() - px(90))
        # Größe wie das Fenster von Fotiqueta; mittig und ganz über der Taskleiste (Titelleiste und Taskleiste brauchen zusammen rund 80 Punkte)
        root.geometry(f"{breit}x{hoch}+{(root.winfo_screenwidth() - breit) // 2}+{max(0, (root.winfo_screenheight() - hoch - px(80)) // 2)}")
        root.protocol("WM_DELETE_WINDOW", self.schliessen)
        self.ordner = tk.StringVar(root)
        self._kopf()
        mitte = tk.Frame(root, bg=S.BG)
        mitte.pack(fill="both", expand=True)
        self._zuletzt = {}                           # je Art die zuletzt gewählte Verbindung (für den Wechsel übers Menü)
        if self.verbindungen.aktiv:
            self._zuletzt[self.verbindungen.aktiv["art"]] = self.verbindungen.aktiv_id
        self.menue = S.Menue(mitte, [(k, s, self._menuetitel(k), g) for k, s, g in SEITEN], self.menue_geklickt)
        self.menue.pack(side="left", fill="y")
        self.flaeche = tk.Frame(mitte, bg=S.BG)
        self.flaeche.pack(side="left", fill="both", expand=True)
        self.seiten = {"hin": AlbenSeite(self.flaeche, self, False), "zurueck": AlbenSeite(self.flaeche, self, True)}
        for klasse in (UmbenennenSeite, SicherungenSeite, VerbindungenSeite, SystemSeite):
            self.seiten[klasse.schluessel] = klasse(self.flaeche, self)
        self.seite = None
        self._ordner_laden()
        self.exiftool_pruefen()
        self.verbunden(None)
        self.auffrischen()
        self.menue.ausblenden(self.menue_aus())     # Nutzer 21.12.2026: abgewählte Import-Einträge
        self.zeige("zurueck" if "zurueck" not in self.menue_aus() else "hin")
        liegt = uebergabe.abholen("albums")         # beim Start mitgegeben oder vorher abgelegt (gleicher Inhalt)
        if uebergabe_start or liegt:
            self.root.after(300, lambda: self.uebergabe_anwenden(uebergabe_start or liegt))
        self.verbindung_proben()
        self.seiten["sicherungen"].einlesen()        # Zahl im Menü
        # im Explorer gelöschte Verknüpfung, neuer Lauf in Fotiqueta: beim Zurückkommen stimmt die Anzeige wieder
        root.bind("<FocusIn>", lambda e: e.widget is root and not self.laeuft and self.seite in ("system",)
                  and self.seiten[self.seite].knoepfe(), add="+")
        self._post_id = root.after(80, self._post_holen)

    def _kopf(self):
        px = S.px
        k = tk.Frame(self.root, bg=S.KARTE, highlightthickness=1, highlightbackground=S.RAND, highlightcolor=S.RAND)
        k.pack(fill="x")
        links = tk.Frame(k, bg=S.KARTE, width=px(S.MENUE_BREITE))        # so breit wie das Menü, wie in Fotiqueta
        links.pack(side="left", fill="y")
        links.pack_propagate(False)
        self.marke = S.marke(links, NAME, unter(), programmname=True)
        self.marke.pack(side="left", padx=(px(14), px(4)), pady=px(8))
        m = tk.Frame(k, bg=S.KARTE)
        m.pack(side="left", fill="x", expand=True, padx=(px(24), px(16)), pady=px(8))
        # Wird es eng, geben Ordner- und Verbindungsfeld Platz ab; Schilder, Links und Knopf rechts bleiben ganz sichtbar
        # (Prüfung 30.12.2026: Sie waren im kleinen Fenster und bei breiten Schriften am Rand abgeschnitten)
        m.columnconfigure(1, weight=1, minsize=px(120))
        titel = [ttk.Label(m, text=T("fotoordner")), ttk.Label(m, text=T("nextcloud"))]
        titel[0].grid(row=0, column=0, sticky="w", pady=3)
        ttk.Entry(m, textvariable=self.ordner, font=(S.SCHRIFT, 9), state="readonly").grid(row=0, column=1, sticky="ew", padx=6)
        self.k_ordner = ttk.Button(m, text=sprache.text("allgemein", "durchsuchen"), command=self.ordner_waehlen)
        self.k_ordner.grid(row=0, column=2, sticky="ew", pady=3)
        titel[1].grid(row=1, column=0, sticky="w", pady=3)
        self.auswahl = ttk.Combobox(m, state="readonly", font=(S.SCHRIFT, 9))
        self.auswahl.grid(row=1, column=1, sticky="ew", padx=6)
        self.auswahl.bind("<<ComboboxSelected>>", self._aus_liste)
        for rad in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.auswahl.bind(rad, lambda e: "break")        # das Mausrad soll nicht versehentlich die Nextcloud wechseln
        self.k_verwalten = ttk.Button(m, text=T("verwalten"), command=lambda: self.zeige("verbindungen"))
        self.k_verwalten.grid(row=1, column=2, sticky="ew", pady=3)
        rechts = [tk.Frame(m, bg=S.KARTE) for _ in range(2)]        # je Zeile: links das Schild, rechts Links bzw. Knopf
        for zeile, f in enumerate(rechts):
            f.grid(row=zeile, column=3, sticky="ew", padx=(px(12), 0))
        self.et_schild, self.nc_schild = tk.Label(rechts[0]), tk.Label(rechts[1])
        self.et_schild.pack(side="left")
        self.nc_schild.pack(side="left")
        z = tk.Frame(rechts[0], bg=S.KARTE)
        z.pack(side="right", padx=(px(12), 0))
        for schl, befehl in (("anleitung", lambda: aktualisierung.oeffnen(aktualisierung.dokument(aktualisierung.anleitung()))),
                             ("neuigkeiten", lambda: aktualisierung.oeffnen(aktualisierung.dokument(aktualisierung.neuigkeiten()))),
                             ("updates", self.nach_updates_suchen)):
            S.link(z, T("links", schl), befehl, T("links", schl + "_hinweis")).pack(side="left", padx=(px(12), 0))
        z2 = tk.Frame(rechts[1], bg=S.KARTE)         # Übergabe an Fotiqueta: nur der Bilderordner (uebergabe.py)
        z2.pack(side="right", padx=(px(12), 0))
        # Nutzer 21.12.2026: deutlich sichtbarer Knopf statt Link
        self.k_fotiqueta = ttk.Button(z2, text=T("uebergabe", "oeffnen"), style="Primaer.TButton",
                                      command=self.in_fotiqueta_oeffnen)
        self.k_fotiqueta.pack(side="right")
        self.k_fotiqueta.hinweis = S.Hinweis(self.k_fotiqueta, T("uebergabe", "oeffnen_hinweis"))
        self._mindestbreite(titel, (self.k_ordner, self.k_verwalten), z.winfo_children(), z2.winfo_children())
        self.root.bind("<F1>", lambda e: aktualisierung.oeffnen(aktualisierung.dokument(aktualisierung.anleitung())))

    def _mindestbreite(self, titel, knoepfe, links, knopf):
        """Kleinste Fensterbreite: Der Kopf muss mit dem längsten Text der Schilder ganz hineinpassen (Spanisch ist länger)"""
        px, schrift = S.px, tkfont.Font(self.root, family=S.SCHRIFT, size=8, weight="bold")

        def breit(widgets):
            return sum(w.winfo_reqwidth() for w in widgets if w.winfo_manager()) + len(widgets) * px(12)

        def schild(texte):
            return max(schrift.measure("● " + sprache.fuellen(t, version="34.0.6", dienst="Nextcloud")) for t in texte) + 24
        texte = sprache.eintrag("haupt", "schild")
        exif = {k: t for k, t in texte.items() if k.startswith("exiftool")}
        rechts = max(schild(exif.values()) + breit(links), schild(t for k, t in texte.items() if k not in exif) + breit(knopf))
        noetig = px(S.MENUE_BREITE) + px(24) + px(16) + 4 + max(w.winfo_reqwidth() for w in titel) + px(120) + max(
            w.winfo_reqwidth() for w in knoepfe) + px(12) + rechts
        self.root.minsize(min(max(px(1000), noetig), self.root.winfo_screenwidth() - px(40)), px(600))

    def nach_updates_suchen(self):
        if self._sucht:
            return
        self._sucht = True

        def suchen():
            try:
                return aktualisierung.neueste_version()
            except (OSError, ValueError):
                return None
        self.nebenbei(suchen, lambda erg: self.root.after(1, lambda: self._update_zeigen(erg)))

    def _update_zeigen(self, erg):
        self._sucht = False
        if erg is None:
            return S.rueckfrage(self.root, T("updates", "nicht_erreichbar"), [
                ("text", T("updates", "nicht_erreichbar_text", version=aktualisierung.VERSION))], None, sprache.text("allgemein", "schliessen"),
                stufe="gelb")
        neuer, kopf, text = aktualisierung.update_meldung(erg[0])
        if S.rueckfrage(self.root, kopf, [("text", text)], T("updates", "oeffnen") if neuer else None, sprache.text("allgemein", "schliessen"),
                        stufe="info" if neuer or erg[0] is None else "gruen"):
            aktualisierung.oeffnen(erg[1])
        return None

    # ---- Seiten und Anzeige ------------------------------------------------------------------------------------------
    def menue_geklickt(self, schluessel):
        """Klick im Menü. Fehlt eine Verbindung, sagt das Schritt 1 des Assistenten (Nutzer 22.12.2026: kein Hinweisfenster)."""
        return self.zeige(schluessel)

    def menue_anpassen(self):
        """Nutzer 21.12.2026: Import-Einträge, die in „Technik & System“ abgewählt sind, nicht im Menü zeigen. Steht die
        Seite gerade auf einem davon, geht sie zu „Fotos → Nextcloud“."""
        aus = self.menue_aus()
        self.menue.ausblenden(aus)
        if self.seite and self._menuepunkt(self.seite) in aus and not self.laeuft:
            self.zeige(next((k for k in AUSBLENDBAR if k not in aus), "verbindungen"))

    @staticmethod
    def menue_aus():
        """-> abgewählte Import-Einträge (Menge von Schlüsseln aus AUSBLENDBAR)"""
        gemerkt = merker.lesen().get("menue_aus")
        aus = set(gemerkt if isinstance(gemerkt, list) else ()) & set(AUSBLENDBAR)
        return aus if aus != set(AUSBLENDBAR) else aus - {AUSBLENDBAR[0]}       # mindestens ein Abgleich bleibt

    def zeige(self, schluessel):
        """Seite zeigen. Braucht ein Assistent für seine gewählte Quelle bzw. sein Ziel eine Verbindung (Nextcloud …) und ist
        eine andere aktiv, nimmt er die zuletzt gewählte dieser Art (änderbar in Schritt 1)."""
        s = self.seiten.get(schluessel)
        if hasattr(s, "zugang_art") and not self.laeuft and s.zugang_art() == "verbindung" and self.art() != s.art_jetzt():
            kennung = self._verbindung_der_art(s.art_jetzt())
            if kennung is not None:
                self.verbindung_waehlen(kennung)
        self._seite_zeigen(schluessel)

    def eintrag(self, seite, art=None):
        """Menü-Eintrag einer Seite (früher je Dienst eigene Einträge; jetzt ein Assistent je Richtung)"""
        return seite

    def _seite_zeigen(self, schluessel):
        if self.seite:
            self.seiten[self.seite].pack_forget()
        self.seite = schluessel
        s = self.seiten[schluessel]
        s.pack(fill="both", expand=True)
        self.menue.waehlen(self._menuepunkt(schluessel))
        if hasattr(s, "sichtbar") and self.arbeitet is not s:
            s.sichtbar()

    def _menuepunkt(self, seite):
        return seite

    def _verbindung_der_art(self, art):
        """Zuletzt gewählte Verbindung dieser Art, sonst die erste; None = keine"""
        v = self.verbindungen
        letzte = v.nach_id(self._zuletzt.get(art))
        if letzte and letzte["art"] == art:
            return letzte["id"]
        return next((x["id"] for x in v.liste if x["art"] == art), None)

    def _menuetitel(self, k):
        """„Export-Assistent“, „Import-Assistent“, „Alben“ …"""
        return T("seiten", {"hin": "export_assistent", "zurueck": "import_assistent"}.get(k, k))

    def auffrischen(self):
        """Nach jeder Änderung: Kopf, alle Seiten und die Schilder im Menü."""
        v = self.verbindungen
        self.auswahl.configure(values=v.namen())
        self.auswahl.set(v.aktiv["name"] if v.aktiv else T("keine_verbindung_liste"))
        self.auswahl.configure(state="readonly" if v.liste and not self.laeuft else "disabled")
        S.an(self.k_ordner, not self.laeuft)
        S.an(self.k_fotiqueta, not self.laeuft)
        if self.seite:
            self.menue.waehlen(self._menuepunkt(self.seite))
        for s in self.seiten.values():
            s.auffrischen()
        self._schilder()

    def _schilder(self):
        """Zahlen der Seiten „hin“ und „zurueck“ am Eintrag des aktiven Dienstes, die anderen Abgleich-Einträge leer."""
        werte = {k: self.seiten[k].schild() for k in ("hin", "zurueck")}
        for k in ("hin", "zurueck"):
            self.menue.schild(k, *werte[k])
        v = self.verbindungen
        # „!“ nur, wenn einer vorhandenen Verbindung etwas fehlt (z. B. das Passwort). Ohne jede Verbindung fehlt nichts:
        # Album-ZIPs und Google-Exporte brauchen keine (Nutzer 23.12.2026: „Das gelbe Rufzeichen stört“)
        fehlt = bool(v.liste) and not v.bereit(v.aktiv_id)
        self.menue.schild("verbindungen", *(("!", "hinweis") if fehlt else (None, None)))
        if self.arbeitet:
            self.menue.schild(self._menuepunkt(self.arbeitet.schluessel), "…", "arbeit")
        elif not self.laeuft:
            self.menue.schild("alben")
            self.menue.schild("sicherungen", *self.seiten["sicherungen"].schild())

    # ---- Fotoordner (gehört zur Verbindung; ohne Verbindung - nur Album-ZIPs - merkt ihn das Programm selbst) ----------
    def _ordner_laden(self):
        v = self.verbindungen.aktiv
        o = v["ordner"] if v else merker.lesen().get("bilderordner") or ""
        self.ordner.set(o if o and os.path.isdir(o) else "")

    def _ordner_merken(self):
        """Ohne Verbindung gäbe es sonst keinen Ort für den Bilderordner: Er wäre nach dem nächsten Start vergessen. Gemerkt
        wird jede Wahl - auch mit Verbindung -, damit nach dem Entfernen der letzten Verbindung kein alter Ordner erscheint."""
        merker.merken("bilderordner", self.ordner.get())

    def ordner_waehlen(self):
        client = [am_pc for k in self.konten for am_pc, _dort in k["ordner"]]
        start = self.ordner.get() or next((o for o in client if os.path.isdir(o)), None)
        o = filedialog.askdirectory(parent=self.root, title=T("ordner_waehlen"), initialdir=start, mustexist=True)
        if o:
            belegt = self.verbindungen.ordner_belegt(os.path.normpath(o), self.verbindungen.aktiv_id)
            if belegt:
                return S.rueckfrage(self.root, T("ordner_waehlen"), [("text", T("ordner_belegt", name=belegt["name"]))], None,
                                    sprache.text("allgemein", "schliessen"), stufe="gelb")
            if sicherung.ueberschneidet(sicherung.ordner_finden(), o):       # die Sicherungen gälten sonst als Fotos
                return S.rueckfrage(self.root, T("ordner_waehlen"), [("text", T("ordner_mit_sicherung",
                                    sicherung=sicherung.ordner_finden()))], None, sprache.text("allgemein", "schliessen"), stufe="gelb")
            self.ordner.set(os.path.normpath(o))
            self._ordner_merken()
            if self.verbindungen.aktiv:
                self.verbindungen.aktiv["ordner"] = self.ordner.get()
                self.verbindungen.speichern()
            self._alles_veraltet(T("ordner_gewaehlt"))

    # ---- Übergabe zwischen Fotiqueta und Fotiqueta Albums (uebergabe.py) ---------------------------------------------
    # Nur Bilderordner, Ziel und Albumname gehen hin und her - nie Zugangsdaten (Grenze: Nutzer 19.12.2026).
    def in_fotiqueta_oeffnen(self):
        ordner = self.ordner.get()
        if self.laeuft:
            return
        if not ordner or not os.path.isdir(ordner):
            return S.rueckfrage(self.root, T("uebergabe", "oeffnen"), [("text", T("uebergabe", "kein_ordner"))], None,
                                sprache.text("allgemein", "schliessen"), stufe="gelb")
        exe = uebergabe.programm_finden("fotiqueta", verknuepfung)
        if not exe:
            return S.rueckfrage(self.root, T("uebergabe", "oeffnen"), [("text", T("uebergabe", "fotiqueta_fehlt"))], None,
                                sprache.text("allgemein", "schliessen"), stufe="gelb")
        try:
            uebergabe.senden("albums", "fotiqueta", ordner, ziel="editor", exe=exe)
        except (OSError, uebergabe.UebergabeFehler) as e:
            S.rueckfrage(self.root, T("uebergabe", "oeffnen"), [("text", T("uebergabe", "fehler", grund=str(e)))], None,
                         sprache.text("allgemein", "schliessen"), stufe="rot")

    def uebergabe_anwenden(self, d):
        """Bilderordner von Fotiqueta übernehmen: die Verbindung, zu der er gehört, und die gewünschte Seite zeigen."""
        if self.laeuft or self.schliesst:
            return
        try:
            self.root.deiconify()
            self.root.lift()
            self.root.focus_force()
        except tk.TclError:
            pass
        ordner, ziel = d["ordner"], d.get("ziel") or "zurueck"
        if sicherung.ueberschneidet(sicherung.ordner_finden(), ordner):      # wie bei der Wahl von Hand: nichts ändern
            return S.rueckfrage(self.root, T("uebergabe", "titel"), [("text", T("uebergabe", "sicherung", ordner=ordner,
                                sicherung=sicherung.ordner_finden()))], None, sprache.text("allgemein", "schliessen"), stufe="gelb")
        art = "takeout" if ziel == "google" else "nextcloud"
        seite = "hin" if ziel == "hin" else "zurueck"
        if seite == "zurueck":                       # Import-Assistent: Quelle wie gewünscht vorwählen
            imp = self.seiten["zurueck"]
            imp.quelle_var.set(art)
            imp._quelle_gewaehlt()
        v = self.verbindungen
        gleich = [x for x in v.liste if x["ordner"] and os.path.normcase(os.path.normpath(x["ordner"])) == os.path.normcase(ordner)]
        if gleich:                                   # gehört schon zu einer Verbindung: die nehmen
            x = next((x for x in gleich if x["art"] == art), gleich[0])
            if x["id"] != v.aktiv_id:
                self.verbindung_waehlen(x["id"])
            return self.zeige(self.eintrag(seite, x["art"]))
        belegt = v.ordner_belegt(ordner)
        if belegt:                                   # liegt in oder über dem Ordner einer anderen Verbindung
            return S.rueckfrage(self.root, T("uebergabe", "titel"), [("text", T("uebergabe", "belegt", ordner=ordner,
                                                                                name=belegt["name"]))], None,
                                sprache.text("allgemein", "schliessen"), stufe="gelb")
        kennung = self._verbindung_der_art(art)
        if kennung is None:                          # noch keine Verbindung dieser Art: einrichten, Ordner kommt danach dazu
            self.ordner.set(ordner)
            self._ordner_merken()
            return self.zeige(self.eintrag(seite, art))
        x = v.nach_id(kennung)
        if not S.rueckfrage(self.root, T("uebergabe", "titel"), [
                ("text", T("uebergabe", "frage", ordner=ordner, name=x["name"])),
                ("klein", T("uebergabe", "bisher", ordner=x["ordner"]) if x["ordner"] else T("uebergabe", "bisher_keiner"))],
                T("uebergabe", "ja"), sprache.text("allgemein", "abbrechen")):
            return
        if kennung != v.aktiv_id:
            self.verbindung_waehlen(kennung)
        self.ordner.set(ordner)
        self._ordner_merken()
        v.aktiv["ordner"] = ordner
        v.speichern()
        self._alles_veraltet(T("ordner_gewaehlt"))
        self.zeige(self.eintrag(seite, art))

    def _alles_veraltet(self, grund=None):
        for k in ("hin", "zurueck", "alben"):
            self.seiten[k].veraltet(grund)
        self.auffrischen()

    def fotos_geaendert(self, ausser=None):
        """Fotos oder Alben haben sich geändert: Die Prüfungen der anderen Seiten gelten nicht mehr."""
        for k in ("hin", "zurueck", "alben"):
            if self.seiten[k] is not ausser and self.seiten[k].stand:
                self.seiten[k].veraltet(T("alben_geaendert"))
        self.seiten["sicherungen"].einlesen()        # Zahl im Menü

    # ---- Sicherungsordner ----------------------------------------------------------------------------------------------
    def vorbereiten(self, seite, aufgabe, danach):
        """Vor einer Rückfrage im Hintergrund nachsehen (Netzlaufwerk!), dann danach(Ergebnis) im Hauptthread."""
        def fertig(erg, fehler):
            if fehler:
                return seite.meldung.setzen("hinweis", sprache.text("allgemein", "gestoppt") + "." if fehler == "gestoppt" else fehler)
            return self.root.after(1, lambda: danach(erg))       # erst, wenn die Warteschlange wieder läuft
        self.arbeiten(seite, lambda melden, stopp: aufgabe(), fertig)

    @staticmethod
    def platz_zeile(fotos):
        reicht, satz = sicherung.platz_satz(fotos, sicherung.ordner_finden())
        return "klein" if reicht else "hinweis", satz

    @staticmethod
    def platz_zeilen(fotos, stand, holen):
        """Zeilen für die Rückfrage: Platz für die Sicherung der Fotos am PC und - beim Import mit Auspacken - für die
        Fotos, die erst ausgepackt werden (holen). Reicht es dort nicht, steht zusätzlich „stopp“ in der Liste."""
        zeilen = [App.platz_zeile(fotos)] if not holen else []      # mit Auspacken: ein Satz für beides zusammen
        reicht, satz = ue.platz_auspacken(stand, holen, sicherung.ordner_finden(), fotos)
        if satz:
            zeilen.append(("klein" if reicht else "hinweis", satz))
        return zeilen + ([] if reicht else ["stopp"])

    def sicherungsordner_waehlen(self):
        """-> Fehlertext, "" = gewählt, None = abgebrochen"""
        o = filedialog.askdirectory(parent=self.root, title=T("sicherung_waehlen"), mustexist=True,
                                    initialdir=next((x for x in (sicherung.ordner_finden(), os.path.expanduser("~")) if os.path.isdir(x)), None))
        if not o:
            return None
        o = os.path.normpath(o)
        for fotos in {self.ordner.get(), *(v["ordner"] for v in self.verbindungen.liste)} - {""}:
            if (os.path.normcase(o) + os.sep).startswith(os.path.normcase(fotos).rstrip("\\/") + os.sep):
                return T("sicherung_im_fotoordner")
            if sicherung.ueberschneidet(o, fotos):   # umgekehrt: Der Bilderordner läge im Sicherungsordner
                return T("sicherung_ueber_fotoordner")
        if ue.asch.im_abgleich(os.path.join(o, "x")):
            return T("sicherung_in_nextcloud")
        return "" if merker.merken("sicherungsordner", o) else T("nicht_gespeichert")

    # ---- Verbindung --------------------------------------------------------------------------------------------------
    def _aus_liste(self, _e=None):
        self.auswahl.selection_clear()
        v = next((v for v in self.verbindungen.liste if v["name"] == self.auswahl.get()), None)
        if v and v["id"] != self.verbindungen.aktiv_id:
            self.verbindung_waehlen(v["id"])

    def verbindung_waehlen(self, kennung):
        v = self.verbindungen.nach_id(kennung)
        if v:
            self._zuletzt[v["art"]] = kennung
        self.verbindungen.aktiv_id = kennung
        self.verbindungen.speichern()
        self.verbindung_geaendert()

    def verbindung_geaendert(self, version=None):
        """Andere oder geänderte Verbindung: alte Prüfungen gelten nicht mehr. version = gerade schon erfolgreich angemeldet"""
        self._probe += 1                             # eine noch laufende Probe gilt der alten Verbindung
        ordner = self.ordner.get()
        if self.verbindungen.aktiv and not self.verbindungen.aktiv["ordner"] and version and ordner \
                and not self.verbindungen.ordner_belegt(ordner, self.verbindungen.aktiv_id):
            self.verbindungen.aktiv["ordner"] = ordner       # zuerst Ordner gewählt, dann erst die Verbindung angelegt
            self.verbindungen.speichern()
        self._ordner_laden()
        self.verbunden(version)
        v = self.verbindungen.aktiv
        self._alles_veraltet(T("verbindung_name", name=v["name"]) if v else T("keine_verbindung"))
        if version is None:
            self.verbindung_proben()

    def verbunden(self, version, fehler=False):
        """Schild im Kopf: gilt für die gewählte Verbindung."""
        self.version = version
        v = self.verbindungen
        if version and self.nur_lesen():
            S.schild(self.nc_schild, T("schild", self.art()), "ok")      # „Takeout-Export bereit“, „Album-ZIPs bereit“
        elif version:
            # das Schild gehört zur Verbindung: ihr Dienst, nicht die im Import-Assistenten gewählte Quelle („iCloud“)
            S.schild(self.nc_schild, T("schild", "verbunden", version=version, dienst=ue.dienst_name(self.art())), "ok")
        elif fehler:
            S.schild(self.nc_schild, T("schild", self.art() + "_fehler" if self.nur_lesen() else "fehler"), "fehler")
        elif v.bereit(v.aktiv_id):
            S.schild(self.nc_schild, T("schild", "noch_nicht"), "grau")
        else:
            S.schild(self.nc_schild, T("schild", "passwort_fehlt" if v.aktiv else "nicht_eingerichtet"), "hinweis")

    def verbunden_melden(self, version):
        """Aus dem Hintergrund, sobald die Anmeldung geklappt hat"""
        self.post.put(("verbunden", version))

    def verbindung_proben(self):
        """Beim Start und beim Wechsel im Hintergrund anmelden, damit das Schild stimmt. Ein Wechsel macht ältere Proben ungültig."""
        self._probe += 1
        zugang, nr, art = self.zugangsdaten(), self._probe, self.art()
        if not zugang:
            return
        S.schild(self.nc_schild, T("schild", "verbindet"), "grau")

        def lauf():
            try:
                self.post.put(("probe", nr, ue.verbinden(*zugang, art)[1]))
            except Exception:                        # die genaue Meldung kommt beim Prüfen
                self.post.put(("probe", nr, None))
        threading.Thread(target=lauf, daemon=True).start()

    def zugangsdaten(self):
        """(Server, Benutzer, App-Passwort) der aktiven Verbindung, bei Takeout (Export, "", ""); None = es fehlt etwas"""
        v = self.verbindungen.aktiv
        if not v or not self.verbindungen.bereit(v["id"]):
            return None
        return v["server"], v["benutzer"], self.verbindungen.passwort(v["id"])

    def zugang_nextcloud(self):
        """Wie zugangsdaten(), aber immer einer Nextcloud: Umbenannte Alben lassen sich auch zurücknehmen, wenn gerade eine
        Verbindung zu einem anderen Dienst gewählt ist. None = keine da oder das App-Passwort fehlt"""
        if self.art() == "nextcloud":
            return self.zugangsdaten()
        k = self._verbindung_der_art("nextcloud")
        if not k or not self.verbindungen.bereit(k):
            return None
        v = self.verbindungen.nach_id(k)
        return v["server"], v["benutzer"], self.verbindungen.passwort(k)

    def art(self):
        """Art des Dienstes der aktiven Verbindung: „nextcloud“, „zipalben“ oder „takeout“"""
        v = self.verbindungen.aktiv
        return v["art"] if v else "nextcloud"

    def dienst(self, kurz=False):
        """Name des Dienstes für die Oberfläche (Nextcloud, Google Fotos, Album-ZIPs). Im Import-Assistenten die dort gewählte
        Quelle, sonst der Dienst der aktiven Verbindung; kurz fürs schmale Menü (Google)."""
        imp = getattr(self, "seiten", {}).get("zurueck")
        art = imp.art_jetzt() if imp is not None and (getattr(self, "seite", None) == "zurueck" or self.arbeitet is imp) \
            else self.art()
        return T("dienste_kurz", art) if kurz else ue.dienst_name(art)

    def nur_lesen(self):
        return ue.dienste.nur_lesen(self.art())

    def zugang(self):
        """(Server, Benutzer, App-Passwort) oder None; dann steht auf der passenden Seite, was fehlt."""
        if not (at.EXIFTOOL or at.exiftool_finden()):
            self.zeige("system")
            self.seiten["system"].hinweis.configure(text=T("exiftool_fehlt"), fg=S.ROT)
            return None
        zugang = self.zugangsdaten()
        if not zugang:
            self.zeige("verbindungen")
            self.seiten["verbindungen"].passwort_fehlt()
        return zugang

    def exiftool_pruefen(self):
        S.schild(self.et_schild, T("schild", "exiftool_pruefen"), "grau")
        threading.Thread(target=lambda: self.post.put(("exiftool", at.version())), daemon=True).start()

    def nebenbei(self, aufgabe, danach):
        """Kurzes Lesen im Hintergrund, ohne die Knöpfe zu sperren; danach(ergebnis) im Hauptthread"""
        def lauf():
            try:
                erg = aufgabe()
            except Exception:
                erg = None
            self.post.put(("nebenbei", danach, erg))
        threading.Thread(target=lauf, daemon=True).start()

    # ---- Arbeit im Hintergrund: der Thread legt nur etwas in die Warteschlange, gezeichnet wird im Hauptthread ---------
    def arbeiten(self, seite, aufgabe, fertig, schreibt=False):
        """aufgabe(melden, stopp) läuft im Hintergrund, danach fertig(ergebnis, fehler). Es läuft immer nur eine.
        schreibt=True: ändert Fotos, darf auch beim Schließen nicht mittendrin enden."""
        if self.laeuft:
            return
        self.laeuft, self.arbeitet, self.schreibt = True, seite, schreibt
        self.stopp.clear()
        if hasattr(seite, "beginnt"):
            seite.beginnt()
        self.auffrischen()

        def lauf():
            erg, fehler = None, None
            try:
                erg = aufgabe(lambda text, i=0, n=0: self.post.put(("stand", text, i, n)), self.stopp.is_set)
            except at.Gestoppt:
                fehler = "gestoppt"
            except (db.DienstFehler, at.TagFehler, sicherung.SicherungFehler, ue.oa.AngabenFehler) as e:
                fehler = str(e)
            except Exception as e:                   # Programmfehler: ohne Einzelheiten, die Daten enthalten könnten
                ort = traceback.extract_tb(e.__traceback__)[-1]
                fehler = ue.Programmfehler(T("programmfehler", art=type(e).__name__, datei=os.path.basename(ort.filename),
                                                       zeile=str(ort.lineno)))
            self.post.put(("fertig", fertig, erg, fehler))
        threading.Thread(target=lauf, daemon=True).start()

    def _dialog_offen(self):
        """Ist gerade eine Rückfrage offen (oder hält sonst ein Fenster die Eingabe fest)? Dann wartet eine Übergabe von
        Fotiqueta im Eingang, bis sie zu ist: Sie verwürfe sonst den Plan, zu dem die offene Rückfrage gehört, und legte
        eine zweite Rückfrage darüber (Durchsicht 23.12.2026)."""
        d = getattr(self.root, "rueckfrage", None)   # setzt stil.rueckfrage
        try:
            if d is not None and d.winfo_exists():
                return True
            halter = self.root.grab_current()
        except (KeyError, tk.TclError):              # z. B. die aufgeklappte Liste einer Auswahl: Tk kennt sie nur dem Namen nach
            return True
        return halter is not None and halter is not self.root

    def _post_holen(self):
        # Übergabe von Fotiqueta (offenes Fenster): nur, wenn nichts läuft und keine Rückfrage offen ist
        if not self.laeuft and time.monotonic() - self._eingang_zeit > 1 and not self._dialog_offen():
            self._eingang_zeit = time.monotonic()
            if os.path.exists(uebergabe.eingang("albums")):
                d = uebergabe.abholen("albums")
                if d:
                    self.uebergabe_anwenden(d)
        self._letzter = None
        while True:
            try:
                p = self.post.get_nowait()
            except queue.Empty:
                break
            try:
                if self._zustellen(p) == "zu":
                    return self._zerstoeren()
            except Exception:                        # ein Anzeigefehler darf das Fenster nicht lahmlegen
                self.root.report_callback_exception(*sys.exc_info())
        if self._letzter and not self.stopp.is_set() and hasattr(self.arbeitet, "fortschritt_zeigen"):
            self.arbeitet.fortschritt_zeigen(*self._letzter)
        self._post_id = self.root.after(80, self._post_holen)

    def _zustellen(self, p):
        """Eine Nachricht aus dem Hintergrund. -> „zu“, wenn das Fenster jetzt schließen soll"""
        if p[0] == "stand":
            self._letzter = p[1:]
        elif p[0] == "verbunden":
            self.verbunden(p[1])
        elif p[0] == "probe":
            if p[1] == self._probe and (p[2] or not self.version):
                self.verbunden(p[2], not p[2])
        elif p[0] == "nebenbei":
            p[1](p[2])
        elif p[0] == "exiftool":
            S.schild(self.et_schild, T("schild", "exiftool", version=p[1]) if p[1] else T("schild", "exiftool_fehlt"), "ok" if p[1] else "fehler")
        else:
            self._letzter, self.laeuft = None, False
            if self.schliesst:
                return "zu"
            self.arbeitet = None
            try:
                p[1](p[2], p[3])
            finally:
                self.auffrischen()
        return None

    def stoppen(self):
        self.stopp.set()
        if hasattr(self.arbeitet, "wird_gestoppt"):
            self.arbeitet.wird_gestoppt()
        self.auffrischen()

    def schliessen(self):
        """Läuft noch etwas, erst sauber stoppen, dann schließen."""
        if not self.laeuft or self.schliesst and not self.schreibt:
            return self._zerstoeren()
        self.schliesst = True
        self.stoppen()

    def _zerstoeren(self):
        """Die wiederkehrende Abfrage abmelden, sonst meldet Tk beim Schließen „invalid command name …_post_holen“"""
        try:
            self.root.after_cancel(self._post_id)
        except (tk.TclError, AttributeError, ValueError):
            pass
        self.root.destroy()


MUTEX = "Local\\Fotiqueta-Albums.Nextcloud-Alben"    # gilt für EXE und Start aus dem Quellcode
_SPERRE = []                                         # Griff des Mutex: offen halten, solange das Programm läuft


def schon_offen(name=MUTEX):
    """Läuft das Programm schon? Zwei Fenster könnten dieselben Fotos zugleich schreiben. Benanntes Windows-Mutex: Windows
    gibt es frei, sobald der Prozess endet - auch nach einem Absturz. Außerhalb von Windows: False."""
    if os.name != "nt":
        return False
    import ctypes
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateMutexW.restype = ctypes.c_void_p
    h = k32.CreateMutexW(None, False, name)
    if not h:
        return False                                 # im Zweifel starten
    if ctypes.get_last_error() == 183:               # ERROR_ALREADY_EXISTS
        k32.CloseHandle(ctypes.c_void_p(h))
        return True
    _SPERRE.append(h)
    return False


def vorhandenes_fenster_zeigen(titel):
    """Das schon offene Fenster nach vorn holen (wie Fotiqueta). True, wenn gefunden."""
    try:
        import ctypes
        u32 = ctypes.windll.user32
        h = u32.FindWindowW(None, titel)
        if not h:
            return False
        if u32.IsIconic(h):
            u32.ShowWindow(h, 9)                     # SW_RESTORE
        u32.SetForegroundWindow(h)
        return True
    except (OSError, AttributeError):
        return False


def main():
    if EXE and sys.argv[1:] == ["--verknuepfungen"]:            # ruft EXE_erstellen.bat nach dem Bauen auf
        gut = verknuepfung.nach_dem_bau(EXE, not merker.lesen().get("verknuepfungen"))
        merker.merken("verknuepfungen", True)
        sys.exit(0 if gut else 1)
    if os.name == "nt":
        import ctypes
        aufrufe = [lambda: ctypes.windll.shcore.SetProcessDpiAwareness(1)]                 # scharfe Schrift bei 125/150 %
        if not EXE:                                  # ohne EXE zeigte die Taskleiste sonst das Python-Symbol
            aufrufe.append(lambda: ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Nextcloud-Alben"))
        for aufruf in aufrufe:
            try:
                aufruf()
            except (OSError, AttributeError):
                pass
    sprache.beim_start(merker.lesen().get(sprache.EINSTELLUNG))
    start = uebergabe.argumente(sys.argv[1:], "albums", "fotiqueta")     # von Fotiqueta: --ordner, --ziel (nur lokal)
    if schon_offen():                                # eine Übergabe liegt dann schon im Eingang des offenen Fensters
        if not vorhandenes_fenster_zeigen(sprache.text("allgemein", "titel")) and os.name == "nt":
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, sprache.text("allgemein", "laeuft_schon"), sprache.text("allgemein", "titel"),
                                             0x40 | 0x10000 | 0x40000)       # Info, Vordergrund, oben (wie Fotiqueta)
        sys.exit(0)
    if EXE:
        verknuepfung.alte_ersetzen(EXE)              # „Fotiqueta Alben“ heißt seit 18.12.2026 „Fotiqueta Albums“
    root = tk.Tk()
    App(root, uebergabe_start=start)
    root.mainloop()


if __name__ == "__main__":
    main()
