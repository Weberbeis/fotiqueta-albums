"""Nextcloud-Alben: Seite „Sicherungen“ nach dem Vorbild von Fotiqueta - Änderungen dieses Programms an Fotos (Album-Tags,
Umbenennen) ansehen, zurücknehmen, löschen; Sicherungsordner wählen."""
import os
import re
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk

import merker
import sicherung
import sprache
import stil as S
import uebertragung as ue

T = sprache.bereich("sicherungen")
W = sprache.anzahl


def zeit_text(text):
    m = re.match(r"(\d{4})-(\d\d)-(\d\d)[_ ](\d\d)[-:](\d\d)", text)
    return sprache.datum_zeit(m[1], m[2], m[3], m[4], m[5]) if m else text


def vorgang_text(x):
    """Im Lauf steht der Vorgang immer deutsch (das Format der Läufe bleibt, wie es ist); angezeigt wird er in der Programmsprache"""
    n = x["kopf"].get("nextcloud") if isinstance(x.get("kopf"), dict) else None
    m = re.fullmatch(r"„(.*)“ in „(.*)“ umbenannt", x["vorgang"])
    if isinstance(n, dict) and n.get("alt") and n.get("neu"):
        return T("vorgang", "umbenannt", alt=n["alt"], neu=n["neu"])
    if m:
        return T("vorgang", "umbenannt", alt=m[1], neu=m[2])
    gespeichert = {"Nextcloud → Fotos": "zurueck", "Album-ZIPs → Fotos": "zurueck_zipalben", "Google Fotos → Fotos": "zurueck_takeout"}      # uebertragung.VORGANG_ZURUECK
    return T("vorgang", gespeichert[x["vorgang"]]) if x["vorgang"] in gespeichert else x["vorgang"]


class SicherungenSeite(tk.Frame):
    schluessel = "sicherungen"

    def __init__(self, eltern, app):
        super().__init__(eltern, bg=S.BG)
        self.app, self.laeufe, self._nr = app, [], 0
        px = S.px
        S.seitenkopf(self, "zurueck", T("titel"), T("unter")).pack(
            fill="x", padx=px(28), pady=(px(16), px(8)))
        k = S.karte(self, T("einstellungen"))
        k.pack(fill="x", padx=px(24), pady=(0, px(6)))
        z = tk.Frame(k.innen, bg=S.KARTE)
        z.pack(fill="x")
        tk.Label(z, text=T("immer"), font=(S.SCHRIFT, 9), fg=S.GRUEN, bg=S.KARTE).pack(side="left", padx=(0, px(16)))
        ttk.Label(z, text=T("ordner")).pack(side="left")
        self.k_standard = ttk.Button(z, text=T("standard"), command=self.ordner_standard)
        self.k_standard.pack(side="right")
        self.k_ordner = ttk.Button(z, text=sprache.text("allgemein", "durchsuchen"), command=self.ordner_waehlen)
        self.k_ordner.pack(side="right", padx=px(6))
        self.ordner = tk.StringVar(self)
        ttk.Entry(z, textvariable=self.ordner, state="readonly", font=(S.SCHRIFT, 9)).pack(side="left", fill="x", expand=True, padx=px(8))

        k = S.karte(self, T("karte"), T("hilfe"))
        k.pack(fill="both", expand=True, padx=px(24), pady=(0, px(16)))
        self.wartet = False                          # gerade warten wir auf Fotiqueta (Schreibsperre)
        self.meldung = S.Meldung(k.innen)
        self.meldung.pack(fill="x", pady=(0, px(8)))
        self.info = tk.Label(k.innen, font=(S.SCHRIFT, 9), fg=S.GRAU, bg=S.KARTE, anchor="w")
        self.info.pack(side="bottom", fill="x", pady=(px(6), 0))
        r = tk.Frame(k.innen, bg=S.KARTE)
        r.pack(side="bottom", fill="x", pady=(px(8), 0))
        self.k_zurueck = ttk.Button(r, text=T("zurueck"), command=self.zuruecknehmen, style="Primaer.TButton")
        self.k_loeschen = ttk.Button(r, text=T("loeschen"), command=self.loeschen, style="Gefahr.TButton")
        self.k_alle = ttk.Button(r, text=T("alle"), command=self.alle_umschalten, width=max(17, len(T("alle")) + 2, len(T("keine")) + 2))
        self.k_neu = ttk.Button(r, text=T("neu"), command=self.sichtbar)
        self.k_oeffnen = ttk.Button(r, text=T("oeffnen"), command=lambda: S.ordner_oeffnen(sicherung.ordner_finden()))
        for b in (self.k_zurueck, self.k_loeschen, self.k_alle, self.k_neu, self.k_oeffnen):
            b.pack(side="left", padx=(0, px(6)))
        self.k_stopp = ttk.Button(r, text=sprache.text("allgemein", "stoppen"), command=app.stoppen, style="Stopp.TButton")
        self.liste = t = ttk.Treeview(k.innen, columns=("zeit", "vorgang", "ordner", "fotos", "groesse", "stand"), show="headings", height=3,
                                      selectmode="extended")
        kopf = tkfont.Font(self, family=S.SCHRIFT, size=9, weight="bold")
        for s, b in (("zeit", 125), ("vorgang", 290), ("ordner", 100), ("fotos", 65), ("groesse", 85), ("stand", 225)):
            rechts = s in ("fotos", "groesse")
            titel = T("spalten", s)
            breit = max(px(b), kopf.measure(titel) + px(18))    # Überschrift nie abgeschnitten (Spanisch ist länger)
            t.heading(s, text=titel, anchor="e" if rechts else "w")
            t.column(s, width=breit, minwidth=min(breit, px(150)), anchor="e" if rechts else "w", stretch=s in ("vorgang", "ordner", "stand"))
        t.tag_configure("weg", foreground=S.HELLGRAU)
        t.tag_configure("hinweis", foreground=S.GELB_SCHRIFT)
        rollen = ttk.Scrollbar(k.innen, orient="vertical", command=t.yview)
        t.configure(yscrollcommand=S.balken_bei_bedarf(rollen, t))
        t.pack(side="left", fill="both", expand=True)
        t.bind("<<TreeviewSelect>>", lambda e: self.knoepfe())
        t.bind("<Button-1>", self._klick)
        t.bind("<Control-a>", lambda e: (t.selection_set(t.get_children()), "break")[1])

    # ---- Liste -----------------------------------------------------------------------------------------------------
    def sichtbar(self):
        self._ordner_hinweis() or self.meldung.setzen("info", T("info"))
        self.einlesen()

    def _ordner_hinweis(self):
        """Gelb, wenn Fotiqueta einen anderen Sicherungsordner nimmt: Dann sieht keines die Läufe des anderen."""
        anderer = sicherung.anderer_als_fotiqueta()
        if anderer:
            self.meldung.setzen("hinweis", T("anderer_ordner", ordner=anderer))
        return bool(anderer)

    def einlesen(self):
        """Im Hintergrund, denn der Ordner kann auf einem Netzlaufwerk liegen. Nur die letzte Anfrage zählt."""
        self._nr += 1
        nr, ordner = self._nr, sicherung.ordner_finden()
        self.ordner.set(ordner)
        self.app.nebenbei(lambda: (sicherung.laeufe(ordner), os.path.isdir(ordner), sicherung.freier_platz(ordner)),
                          lambda erg: self._zeigen(ordner, erg) if nr == self._nr else None)

    def _zeigen(self, ordner, erg):
        self.laeufe, gibt_es, frei = erg or ([], False, None)
        self.liste.delete(*self.liste.get_children())
        for x in self.laeufe:
            if x["zurueckgenommen"]:
                stand, art = T("stand", "zurueckgenommen", zeit=zeit_text(x["zurueckgenommen"])), "weg"
            elif x["spaeter"]:
                arten = set(x["spaeter"].values())
                stand = T("stand", "zuerst" if arten == {sicherung.ART} else "zuerst_unlesbar" if arten == {sicherung.UNLESBAR}
                          else "zuerst_fotiqueta")
                art = "hinweis"
            else:
                stand, art = T("stand", "moeglich"), ""
            self.liste.insert("", "end", iid=x["id"], tags=(art,), values=(
                zeit_text(x["id"]), vorgang_text(x), x["bild_ordner"], ue.tausend(len(x["fotos"])), sicherung.groesse_text(x["groesse"]), stand))
        text = (T("belegt", laeufe=W("lauf", len(self.laeufe)), groesse=sicherung.groesse_text(sum(x["groesse"] for x in self.laeufe)))
                + (T("frei", groesse=sicherung.groesse_text(frei)) if frei is not None else "") + T("im_ordner", ordner=ordner)
                if gibt_es else T("gibt_es_nicht", ordner=ordner))
        self.info.configure(text=text)
        self.knoepfe()
        self.app._schilder()

    def schild(self):
        n = sum(not x["zurueckgenommen"] for x in self.laeufe)
        return (ue.tausend(n), "zahl") if n else (None, None)

    def _klick(self, e):
        """Einfacher Klick schaltet die Markierung um, mit Umschalt/Strg wie in Windows üblich (wie Fotiqueta)."""
        iid = self.liste.identify_row(e.y)
        if e.state & 0x0005 or not iid or self.liste.identify_region(e.x, e.y) != "cell":
            return None
        self.liste.selection_toggle(iid)
        self.liste.focus(iid)
        return "break"

    def alle_umschalten(self):
        alle = self.liste.get_children()
        self.liste.selection_set(() if len(self.liste.selection()) == len(alle) else alle)

    def _wahl(self):
        w = set(self.liste.selection())
        return [x for x in self.laeufe if x["id"] in w]

    def knoepfe(self):
        frei, wahl = not self.app.laeuft, self._wahl()
        S.an(self.k_zurueck, frei and any(not x["zurueckgenommen"] for x in wahl))
        S.an(self.k_loeschen, frei and wahl)
        S.an(self.k_alle, frei and self.laeufe)
        self.k_alle.configure(text=T("keine") if wahl and len(wahl) == len(self.laeufe) else T("alle"))
        S.an(self.k_neu, frei)
        # „Stoppen“ gibt es nur, solange auf Fotiqueta gewartet wird: Ein begonnenes Zurücknehmen läuft immer ganz durch
        S.an(self.k_stopp, not self.app.stopp.is_set())
        if self.wartet and not self.k_stopp.winfo_manager():
            self.k_stopp.pack(side="left", padx=(0, S.px(6)), before=self.k_zurueck)
        elif not self.wartet:
            self.k_stopp.pack_forget()
        S.an(self.k_ordner, frei)
        S.an(self.k_standard, frei and sicherung.ordner_finden() != sicherung.ordner_finden(standard=True))
        S.an(self.k_oeffnen, os.path.isdir(sicherung.ordner_finden()))

    auffrischen = knoepfe

    def fortschritt_zeigen(self, text, i, n):
        wartet = text == ue.T("melden", "warten_fotiqueta")
        if wartet != self.wartet:
            self.wartet = wartet
            self.knoepfe()
        self.info.configure(text=sprache.text("allgemein", "von", text=text, i=i, n=n) if n else text)

    # ---- Sicherungsordner -------------------------------------------------------------------------------------------
    def ordner_waehlen(self):
        self._ordner_gewechselt(self.app.sicherungsordner_waehlen())

    def ordner_standard(self):
        self._ordner_gewechselt("" if merker.merken("sicherungsordner", "") else sprache.text("haupt", "nicht_gespeichert"))

    def _ordner_gewechselt(self, fehler):
        if fehler is None:
            return
        self.einlesen()
        self.knoepfe()
        if fehler or not self._ordner_hinweis():
            self.meldung.setzen("fehler" if fehler else "fertig", fehler or T("neuer_ordner"))

    # ---- Aktionen --------------------------------------------------------------------------------------------------
    def zuruecknehmen(self):
        wahl = [x for x in self._wahl() if not x["zurueckgenommen"]]
        ids = {x["id"] for x in wahl}
        fehlt = {k: art for x in wahl for k, art in x["spaeter"].items() if k not in ids}
        if fehlt:
            return self.meldung.setzen("hinweis", T("zuerst_neuere", laeufe=", ".join(
                f"{zeit_text(k)} ({sicherung.art_text(art)})" for k, art in sorted(fehlt.items())[:4]) + (" …" if len(fehlt) > 4 else "")))
        namen = ue.umbenannte_alben(wahl)
        fotos = {os.path.normcase(d["original"]) for x in wahl for d in x["fotos"]}
        if not S.rueckfrage(self.app.root, T("frage", "kopf", fotos=W("foto", len(fotos))), [
                ("text", "\n".join(f"{zeit_text(x['id'])}  {vorgang_text(x)}" for x in wahl[:5]) + ("\n…" if len(wahl) > 5 else "")),
                ("hinweis", T("frage", "andere")),
                ("text", (T("frage", "nextcloud", namen=", ".join(T("frage", "paar", neu=neu, alt=alt) for neu, alt in namen[:5])
                                                           + (" …" if len(namen) > 5 else "")) if namen else T("frage", "nextcloud_bleibt"))
                 + " " + T("frage", "hochladen"))], T("frage", "ja")):
            return
        basis, zugang, bericht = sicherung.ordner_finden(), self.app.zugang_nextcloud(), {}
        self.app.arbeiten(self, lambda melden, stopp: ue.zuruecknehmen(basis, ids, zugang, melden, bericht, stopp),
                          lambda erg, fehler: self._zurueckgenommen(erg, fehler, bericht), schreibt=True)

    def _zurueckgenommen(self, erg, fehler, bericht=None):
        self.wartet = False
        if fehler == "gestoppt":                     # beim Warten auf Fotiqueta: Es wurde noch nichts geändert
            self.einlesen()
            return self.meldung.setzen("hinweis", T("gestoppt_vorher"))
        self.app.fotos_geaendert()
        self.einlesen()
        if fehler:
            text = fehler + ("" if isinstance(fehler, ue.Programmfehler) else " " + T("nichts_geaendert"))
            self.meldung.setzen("fehler", text)
            return self.abschluss(T("ende", "kopf_fehler"), "rot", [("fehler", text)])
        n, fotos, fehl, hinweise = erg
        bericht = bericht or {}
        if fehl and fehl[0][0] == "Lauf":            # ein späterer markierter Lauf ging nicht, frühere sind schon zurück
            text, art = T("teils_laeufe", n=n, grund=str(fehl[0][1]).rstrip(".")), "fehler"
        elif fehl and fehl[0][0] == "Nextcloud":
            text, art = T("nc_fehlt", grund=str(fehl[0][1]).rstrip(".")), "fehler"
        elif fehl:
            text, art = T("teilweise", fotos=W("foto", len(fotos)), fehl=len(fehl), datei=os.path.basename(fehl[0][0]),
                          grund=str(fehl[0][1]).rstrip(".")), "fehler"
        else:
            text, art = " ".join([T("fertig", anzahl=len(fotos)), *hinweise]), "hinweis" if hinweise else "fertig"
        self.meldung.setzen(art, text)
        # Abschlussfenster wie in Fotiqueta: grün = fertig, gelb = mit Hinweis, rot = nicht alles ging
        punkte = [(True, T("ende", "fotos", anzahl=len(fotos))) if fotos else (False, T("ende", "keine_fotos"))]
        punkte += [(True, T("ende", "album", neu=neu, alt=alt)) for neu, alt in bericht.get("alben", [])]
        if bericht.get("angaben"):
            punkte.append((True, T("ende", "angaben", anzahl=bericht["angaben"])))
        abschnitte = [("punkte", punkte)]
        if art == "fehler":
            abschnitte.append(("fehler", text))
        elif hinweise:
            abschnitte.append(("hinweis", " ".join(hinweise)))
        abschnitte.append(("klein", T("ende", "laeufe", anzahl=n) + (" " + T("frage", "hochladen") if fotos else "")))
        self.abschluss(T("ende", "kopf_teil" if art == "fehler" else "kopf"), {"fehler": "rot", "hinweis": "gelb"}.get(art, "gruen"), abschnitte)

    def abschluss(self, kopf, stufe, abschnitte):
        S.rueckfrage(self.app.root, kopf, abschnitte, None, sprache.text("allgemein", "schliessen"), stufe=stufe)

    def loeschen(self):
        wahl = self._wahl()
        offen = sum(not x["zurueckgenommen"] for x in wahl)
        zeilen = [("text", T("loeschen_frage", "zusammen", groesse=sicherung.groesse_text(sum(x["groesse"] for x in wahl))))]
        if offen:
            zeilen.append(("hinweis", T("loeschen_frage", "offen", anzahl=offen)))
        if not S.rueckfrage(self.app.root, T("loeschen_frage", "kopf", sicherungen=W("sicherung", len(wahl))), zeilen, T("loeschen_frage", "ja"),
                            knopf="Gefahr.TButton", stufe="rot" if offen else "gelb"):
            return
        basis, ids = sicherung.ordner_finden(), [x["id"] for x in wahl]
        self.app.arbeiten(self, lambda melden, stopp: sicherung.loeschen(basis, ids), lambda n, fehler: self._geloescht(n, len(ids), fehler))

    def _geloescht(self, n, von, fehler):
        self.einlesen()
        if fehler:
            return self.meldung.setzen("fehler", fehler)
        if n < von:
            return self.meldung.setzen("hinweis", T("teils_geloescht", n=n, von=von))
        self.meldung.setzen("fertig", T("geloescht", anzahl=n))
