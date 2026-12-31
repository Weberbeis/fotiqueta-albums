"""Bilder für die Anleitung in allen Sprachen: zeigt das echte Programm mit ERFUNDENEN Alben. Liest keine Fotos, keine Verbindungen und
kein Passwort, fragt keinen Server. Start unter Windows mit docs\\Screenshots_erstellen.bat, dauert etwa 30 Sekunden. Braucht Pillow.
Dateinamen wie in Fotiqueta: seite_alben.png (Deutsch), seite_alben_en.png, seite_alben_es.png."""
import os
import subprocess
import sys
import tempfile
import time
import tkinter as tk

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
import merker                                        # noqa: E402
import sprache                                       # noqa: E402
import tresor                                        # noqa: E402

TMP = tempfile.mkdtemp(prefix="fotiqueta_alben_bilder_")
merker.DATEI = os.path.join(TMP, "einstellungen.json")
FACH = {}
tresor.verfuegbar = lambda: True
tresor.lesen = lambda ziel=tresor.ZIEL: FACH.get(ziel)
tresor.merken = lambda s, b, p, ziel=tresor.ZIEL: FACH.__setitem__(ziel, (s, b, p))
tresor.vergessen = lambda ziel=tresor.ZIEL: FACH.pop(ziel, None)

import Nextcloud_Alben as n                          # noqa: E402

ORDNER, SICHERUNG = r"D:\Nextcloud\Fotos", r"C:\Users\<Benutzer>\Fotiqueta_Sicherung"
DOWNLOADS = r"C:\Users\<Benutzer>\Downloads"
DEMO = {"de": {"alben": ("Städtereisen", "Unser Garten", "Wanderungen", "Weihnachten 2025", "Italien/Italien 2024", "Sommerfest"),
              "handy": "Vom Handy", "neu": "Wanderungen Alpen", "alt": "Wandern", "verbindungen": ("Zuhause", "Verein"), "google": ("Urlaub am Meer", "Geburtstag", "Familienfest")},
        "en": {"alben": ("City trips", "Our garden", "Hikes", "Christmas 2025", "Italy/Italy 2024", "Summer party"),
               "handy": "From my phone", "neu": "Alpine hikes", "alt": "Hiking", "verbindungen": ("Home", "Club"), "google": ("Seaside holiday", "Birthday", "Family party")},
        "es": {"alben": ("Viajes urbanos", "Nuestro jardín", "Excursiones", "Navidad 2025", "Italia/Italia 2024", "Fiesta de verano"),
               "handy": "Desde el móvil", "neu": "Excursiones Alpes", "alt": "Senderismo", "verbindungen": ("Casa", "Asociación"), "google": ("Vacaciones en el mar", "Cumpleaños", "Fiesta familiar")}}
ZAHLEN = ((214, 214), (86, 86), (341, 120), (58, 0), (173, 173), (42, 40))
n.ue.verbinden = lambda *a: (None, "34.0.6", [])
_EXIFTOOL = n.at.version() or "13.68"                     # die echte Version; einmal gefragt, dann steht sie fest
n.at.version = lambda: _EXIFTOOL
n.sicherung.ordner_finden = lambda standard=False: SICHERUNG
n.sicherung.anderer_als_fotiqueta = lambda: None          # kein Hinweis mit echtem Pfad des PCs in den Bildern
n.sicherung.laeufe = lambda basis: []


def album(schl, fotos, da, zurueck=False, fehlt=0):
    neu = fotos - da - fehlt
    f = [os.path.join(ORDNER, schl.split("/")[-1], f"IMG_{i:04}.jpg") for i in range(fotos)]
    return {"name": schl.split("/")[-1], "schluessel": schl, "lang": False, "unklar": False, "fotos": f, "gibt_es": da > 0 or zurueck,
            "gesamt": fotos if zurueck else da, "da": da, "neu": [(x, None, i) for i, x in enumerate(f[:neu])],
            "fehlt": [(x, "noch nicht in Nextcloud") for x in f[neu:neu + fehlt]], "fehler": [], "dazu": 0, "fertig": False,
            "gewaehlt": neu > 0 and not zurueck}


def stand(alben, **mehr):
    return dict({"wolke": None, "version": "34.0.6", "ordner": ORDNER, "alben": alben, "fotos": 4210, "online": [], "unlesbar": [],
                 "ohne": 3296, "mit": 914, "nur_dort": {"Vom Handy": 27}}, **mehr)


def schwarz_weg(b):
    """Schwarze Streifen rechts und unten (außerhalb des Fensters) abschneiden"""
    g = b.convert("L")
    w, h = g.size
    px = g.load()
    while h > 1 and sum(px[x, h - 1] < 12 for x in range(0, w, 4)) > w // 8:
        h -= 1
    while w > 1 and sum(px[w - 1, y] < 12 for y in range(0, h, 4)) > h // 8:
        w -= 1
    return b.crop((0, 0, w, h))


ENDUNG = ""
WARTEN = 75                                          # Sekunden vor dem Start, damit niemand mehr am PC arbeitet (wie Fotiqueta)
HINTERGRUND = None                                   # einfarbige Fläche hinter dem Fenster: nichts Fremdes am Rand


def hintergrund(root):
    global HINTERGRUND
    try:
        da = HINTERGRUND is not None and HINTERGRUND.winfo_exists()
    except tk.TclError:                              # gehörte zum Fenster der vorigen Sprache
        da = False
    if not da:
        HINTERGRUND = tk.Toplevel(root, bg="#e9ebef")
        HINTERGRUND.overrideredirect(True)
        HINTERGRUND.geometry(f"{root.winfo_screenwidth()}x{root.winfo_screenheight()}+0+0")
    HINTERGRUND.deiconify()
    HINTERGRUND.attributes("-topmost", True)
    HINTERGRUND.lift()


def aufnehmen(fenster, name):
    """Nur dieses Fenster, vor einer einfarbigen Fläche (wie die Funktion foto in Fotiquetas screenshots.py)"""
    hintergrund(fenster.winfo_toplevel() if fenster.winfo_toplevel() is not fenster else fenster)
    fenster.attributes("-topmost", True)
    fenster.lift()
    for _ in range(12):
        fenster.update()
        time.sleep(0.05)
    datei = os.path.join(HIER, "bilder", name + ENDUNG + ".png")
    try:
        _aufnehmen(fenster, datei)
    finally:
        fenster.attributes("-topmost", False)
        HINTERGRUND.withdraw()


def _aufnehmen(fenster, datei):
    if os.name != "nt":
        return subprocess.run(["import", "-window", "root", datei], check=True)
    import ctypes
    from ctypes import wintypes
    from PIL import ImageGrab
    hwnd = ctypes.windll.user32.GetAncestor(wintypes.HWND(fenster.winfo_id()), 2)
    aussen, sichtbar = wintypes.RECT(), wintypes.RECT()
    ctypes.windll.user32.GetWindowRect(wintypes.HWND(hwnd), ctypes.byref(aussen))
    ctypes.windll.dwmapi.DwmGetWindowAttribute(wintypes.HWND(hwnd), 9, ctypes.byref(sichtbar), ctypes.sizeof(sichtbar))
    s = sichtbar
    try:
        b = ImageGrab.grab(window=hwnd).crop((s.left - aussen.left, s.top - aussen.top, s.right - aussen.left, s.bottom - aussen.top))
    except TypeError:                                # ältere Pillow-Fassung
        b = ImageGrab.grab((s.left, s.top, s.right, s.bottom))
    schwarz_weg(b.convert("RGB")).save(datei)
    return None


def warten(root, sekunden):
    ende = time.time() + sekunden
    while time.time() < ende:
        root.update()
        time.sleep(0.02)


def dialog(root, name, oeffnen):
    def holen():
        d = getattr(root, "rueckfrage", None)
        if d is None or not d.winfo_exists():
            return root.after(60, holen)
        aufnehmen(d, name)
        return d.nein.invoke()
    root.after(200, holen)
    oeffnen()
    warten(root, 1.2)


def eine_sprache(code):
    global ENDUNG
    ENDUNG = "" if code == "de" else "_" + code
    sprache.setzen(code)
    demo = DEMO[code]
    alben_demo = [(name, *z) for name, z in zip(demo["alben"], ZAHLEN)]
    FACH.clear()
    if os.path.exists(merker.DATEI):
        os.remove(merker.DATEI)
    root = tk.Tk()
    app = n.App(root, konten=[])
    app.verbindungen.aufnehmen(None, demo["verbindungen"][0], "https://cloud.example.com", "anna", "abcde-fghij-klmno", True)
    app.verbindungen.aufnehmen(None, demo["verbindungen"][1], "https://wolke.verein.example", "anna.foto", "abcde-fghij-klmno", False)
    app.ordner.set(ORDNER)
    app._ordner_laden = lambda: None
    app.verbunden("34.0.6")
    app.auffrischen()
    warten(root, 1)
    s = app.seiten
    # Import-Assistent, Schritt 1: Album-ZIPs aus „Downloads“ (seit dem Umbau zu Assistenten, Nutzer 22.12.2026)
    imp = s["zurueck"]
    imp.quelle_var.set("onedrive")
    imp.quelle_art = "onedrive"
    imp.pfade["onedrive"] = "\n".join(os.path.join(DOWNLOADS, a + ".zip") for a in demo["google"])
    app.zeige("zurueck")
    imp.gehe("quelle")
    aufnehmen(root, "import_quelle")
    # dieselbe Seite je Quelle: zu jedem Anbieter gehört in der Anleitung ein eigener Abschnitt (Nutzer 23.12.2026)
    for art, bild_name, pfad in (("takeout", "import_google", os.path.join(DOWNLOADS, "takeout-20261222T101500Z-001.zip")),
                                 ("icloud", "import_icloud", os.path.join(DOWNLOADS, demo["google"][0] + ".zip")),
                                 ("eigene", "import_eigene", os.path.join(DOWNLOADS, "Alben"))):
        imp.pfade[art] = pfad
        imp.quelle_var.set(art)
        imp._quelle_gewaehlt()
        aufnehmen(root, bild_name)
    imp.quelle_var.set("onedrive")
    imp._quelle_gewaehlt()
    # Schritt 3: Alben auswählen
    z = [album(a, f, 0, True) for a, f in zip(demo["google"], (64, 118, 23))] + [album(demo["alben"][2], 341, 341, True)]
    for a in z:
        a["gewaehlt"], a["fertig"] = a is not z[-1], not a["neu"]
    imp.stand = stand(z, zurueck=True, nur_dort={})
    imp._plan_melden()
    imp.gehe("auswahl")
    app._schilder()
    aufnehmen(root, "import_auswahl")
    # Export-Assistent, Schritt 3
    s["hin"].stand = stand([album(*a, fehlt=2 if a is alben_demo[-1] else 0) for a in alben_demo], nur_dort={demo["handy"]: 27})
    s["hin"]._plan_melden()
    app.zeige("hin")
    s["hin"].gehe("auswahl")
    app._schilder()
    aufnehmen(root, "export_auswahl")
    app.zeige("alben")
    i = next(i for i, a in enumerate(s["alben"].alben) if a["name"] == demo["alben"][2])
    s["alben"].liste.selection_set(str(i))
    warten(root, 0.3)
    s["alben"].name.set(demo["neu"])
    aufnehmen(root, "seite_alben")
    n.ue.oa.betroffen = lambda *a: []
    app.platz_zeile = lambda fotos: ("klein", sprache.text("sicherungen", "platz", "braucht_frei", groesse=n.sicherung.groesse_text(int(1.31 * 1024 ** 3)),
                                                            frei=n.sicherung.groesse_text(int(310.4 * 1024 ** 3))))
    dialog(root, "fenster_umbenennen", s["alben"].umbenennen)

    def lauf(kennung, vorgang, fotos, gb, zurueck="", spaeter=()):
        return {"id": kennung, "vorgang": vorgang, "bild_ordner": ORDNER, "fotos": [{"original": f"{i}.jpg"} for i in range(fotos)],
                "groesse": int(gb * 1024 ** 3), "zurueckgenommen": zurueck, "spaeter": dict(spaeter), "ordner": "", "kopf": {}}
    app.zeige("sicherungen")
    warten(root, 0.5)
    s["sicherungen"]._zeigen(SICHERUNG, ([
        lauf("2026-12-17_18-42-10", f"„{demo['alt']}“ in „{demo['alben'][2]}“ umbenannt", 341, 1.31), lauf("2026-12-16_20-05-31", "Nextcloud → Fotos", 27, .09),
        lauf("2026-12-14_09-12-00", "Nextcloud → Fotos", 58, .21, "2026-12-14 09:30:00")], True, int(310.4 * 1024 ** 3)))
    s["sicherungen"].liste.selection_set("2026-12-17_18-42-10")
    aufnehmen(root, "seite_sicherungen")
    app.zeige("verbindungen")
    warten(root, 0.3)
    aufnehmen(root, "seite_verbindungen")
    t = s["system"]
    app.zeige("system")
    t.auffrischen = t.knoepfe
    t.exiftool.set(r"C:\Programme\Fotiqueta-Albums\exiftool\exiftool.exe")
    t.einstellungen.set(r"C:\Users\<Benutzer>\AppData\Roaming\Nextcloud-Alben")
    app.exe = r"C:\Programme\Fotiqueta-Albums\Fotiqueta-Albums.exe"
    n.verknuepfung.vorhanden = lambda name, ziel: name == "Desktop"
    t.hinweis.configure(text="")
    t.version.pack_forget()                          # keine Versionsnummer in Bildern (Doku-Regel wie Fotiqueta)
    t.knoepfe()
    aufnehmen(root, "seite_technik")
    app._zerstoeren()


def main():
    os.makedirs(os.path.join(HIER, "bilder"), exist_ok=True)
    if os.name == "nt":
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    if os.name == "nt":
        print(f"Start in {WARTEN} Sekunden. Bitte den PC solange und während der Aufnahmen nicht bedienen.", flush=True)
        time.sleep(WARTEN)
    for code in sys.argv[1:] or sprache.verfuegbar():
        eine_sprache(code)
    print("Fertig:", os.path.join(HIER, "bilder"))


if __name__ == "__main__":
    main()
