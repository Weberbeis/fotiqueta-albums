"""Fotiqueta Albums: Anleitung\\<Sprache>\\00_Uebersicht.md und die Teile 01_… -> je ein PDF mit Microsoft Edge (headless), Aussehen wie Fotiqueta.

CSS, Markdown-Umwandlung und Link-Korrektur sind KOPIERT aus Desktop\\Foto_tagger_Werkzeuge\\pdf_bauen.py (Stand 18.12.2026, nicht
importiert). Dazu: Bilder als Zeile „![Unterschrift](../../docs/bilder/x.png)“ mit Bildunterschrift; Fußtext = Titel; keine Version.
Start: docs\\PDFs_bauen.bat (Windows, braucht Edge und Pillow). Danach dürfen im PDF kein „file:“ und kein Benutzerpfad stehen."""
import base64
import html
import io
import os
import re
import subprocess
import sys
import tempfile

from PIL import Image

HIER = os.path.dirname(os.path.abspath(__file__))
PROJEKT = os.path.dirname(HIER)
SCREENSHOTS = {}                                     # Bilder stehen bei uns direkt im Markdown
EDGE = next((p for p in (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                         r"C:\Program Files\Microsoft\Edge\Application\msedge.exe") if os.path.isfile(p)), None)

CSS = """
@page { size: A4; margin: 16mm 15mm 16mm 15mm; }
body { font-family: Arial, Helvetica, sans-serif; font-size: 9pt; color: #222; line-height: 1.36; }
h1 { color: #1E4E8C; font-size: 22pt; margin: 0 0 2pt 0; }
h1 + p { color: #666; font-size: 11.5pt; margin-top: 0; }
h2 { color: #1E4E8C; font-size: 14pt; margin: 16pt 0 5pt 0; page-break-after: avoid; }
h3 { color: #222; font-size: 11pt; margin: 10pt 0 4pt 0; page-break-after: avoid; }
p { margin: 4pt 0 6pt 0; }
table { border-collapse: collapse; width: 100%; margin: 6pt 0 10pt 0; font-size: 8.3pt; page-break-inside: auto; }
tr { page-break-inside: avoid; }
th { background: #1E4E8C; color: #fff; text-align: left; padding: 5pt 6pt; font-weight: bold; }
td { padding: 4pt 6pt; border-bottom: 1px solid #d5dbe5; vertical-align: top; }
tr:nth-child(even) td { background: #eef2f8; }
blockquote { margin: 8pt 0; padding: 6pt 10pt; background: #e8eef7; border-left: 4px solid #1E4E8C; font-size: 9.2pt; }
blockquote p { margin: 2pt 0; }
code { font-family: Consolas, monospace; font-size: 8.8pt; background: #f2f2f2; padding: 0 2pt; }
pre { background: #f2f2f2; padding: 6pt 8pt; font-family: Consolas, monospace; font-size: 8.8pt; white-space: pre-wrap; }
pre code { background: none; padding: 0; }
ul, ol { margin: 3pt 0 6pt 0; padding-left: 18pt; }
li { margin: 1.5pt 0; }
hr { display: none; }
figure { margin: 8pt 0 12pt 0; text-align: center; page-break-inside: avoid; }
figure img { max-width: 100%; max-height: 205mm; border: 1px solid #c8ced8; }
figcaption { color: #666; font-size: 8.5pt; margin-top: 3pt; }
a { color: #1E4E8C; text-decoration: underline; }
.fuss { color: #888; font-size: 8pt; margin-top: 18pt; border-top: 1px solid #ddd; padding-top: 4pt; }
"""


def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"`([^`]+)`", lambda m: f"<code>{m.group(1)}</code>", t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![\w*])\*([^*\s][^*]*?)\*(?![\w*])", r"<em>\1</em>", t)
    t = re.sub(r"\[([^\]]+)\]\(#[^)]*\)", r"\1", t)            # interne Links -> Text
    t = re.sub(r"\[([^\]]+)\]\((https://[^)\s]+)\)", r'<a href="\2">\1</a>', t)      # Links auf Projektseiten
    # Links zwischen den Teilen: x.md -> x.pdf (danach in relative PDF-Links umgeschrieben, siehe links_relativ)
    # auch über Ordner hinweg („en/00_Uebersicht.md“, „../00_Uebersicht.md“)
    t = re.sub(r"\[([^\]]+)\]\(((?:\.\./|[\w-]+/)*[\w.-]+)\.md\)", r'<a href="\2.pdf">\1</a>', t)
    return t


def md_zu_html(text, mit_bildern, bilder=None):
    bilder = SCREENSHOTS if bilder is None else bilder
    zeilen = text.splitlines()
    aus, i = [], 0
    while i < len(zeilen):
        z = zeilen[i]
        s = z.strip()
        if not s or s == "---":
            i += 1
            continue
        if s == "<!-- Seitenumbruch -->":            # Doku-Runde 201: neue Seite im PDF (auf GitHub unsichtbar)
            aus.append('<div style="page-break-after: always"></div>')
            i += 1
            continue
        if s.startswith("```"):
            i += 1
            block = []
            while i < len(zeilen) and not zeilen[i].strip().startswith("```"):
                block.append(html.escape(zeilen[i]))
                i += 1
            aus.append("<pre><code>" + "\n".join(block) + "</code></pre>")
            i += 1
            continue
        m = re.match(r"(#{1,4})\s+(.*)", s)
        if m:
            n, titel = len(m.group(1)), m.group(2)
            aus.append(f"<h{n}>{inline(titel)}</h{n}>")
            if mit_bildern:
                for k, (datei, cap) in bilder.items():
                    if titel.startswith(k):
                        aus.append(bild_html(datei, cap))
            i += 1
            continue
        if s.startswith("|"):
            rows = []
            while i < len(zeilen) and zeilen[i].strip().startswith("|"):
                rows.append([c.strip() for c in zeilen[i].strip().strip("|").split("|")])
                i += 1
            kopf, rest = rows[0], [r for r in rows[1:] if not all(re.fullmatch(r":?-+:?", c) for c in r)]
            t = ["<table><thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in kopf) + "</tr></thead><tbody>"]
            for r in rest:
                t.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>")
            aus.append("".join(t) + "</tbody></table>")
            continue
        if s.startswith(">"):
            block = []
            while i < len(zeilen) and zeilen[i].strip().startswith(">"):
                block.append(zeilen[i].strip()[1:].strip())
                i += 1
            absaetze = " ".join(block).split("  ")
            aus.append("<blockquote><p>" + inline(" ".join(block)) + "</p></blockquote>")
            continue
        if re.match(r"(\d+\.|-)\s", s):
            geordnet = bool(re.match(r"\d+\.", s))
            tag = "ol" if geordnet else "ul"
            items, stapel = [], []
            basis = len(z) - len(z.lstrip())
            while i < len(zeilen):
                zz = zeilen[i]
                ss = zz.strip()
                if not ss:
                    break
                ein = len(zz) - len(zz.lstrip())
                mm = re.match(r"(\d+\.|-)\s+(.*)", ss)
                if mm and ein == basis:
                    items.append([mm.group(2), []])
                elif mm and ein > basis and items:
                    items[-1][1].append(mm.group(2))
                elif items:
                    if items[-1][1]:
                        items[-1][1][-1] += " " + ss
                    else:
                        items[-1][0] += " " + ss
                else:
                    break
                i += 1
            h = [f"<{tag}>"]
            for text_, unter in items:
                h.append("<li>" + inline(text_))
                if unter:
                    h.append("<ul>" + "".join(f"<li>{inline(u)}</li>" for u in unter) + "</ul>")
                h.append("</li>")
            aus.append("".join(h) + f"</{tag}>")
            continue
        absatz = [s]
        i += 1
        while i < len(zeilen) and zeilen[i].strip() and not re.match(r"(#|\||>|```|-\s|\d+\.\s|---)", zeilen[i].strip()):
            absatz.append(zeilen[i].strip())
            i += 1
        aus.append("<p>" + inline(" ".join(absatz)) + "</p>")
    return "\n".join(aus)


def links_relativ(pfad, wurzel=None, html_ordner=None):
    """Edge schreibt Links als absolute „file:///…/x.pdf“ (mit dem Temp-Pfad dieses Rechners). Umschreiben in
    relative Verweise auf das Nachbar-PDF (GoToR, Seite 1) - funktioniert in jedem Ordner, verrät keinen Pfad.
    Auch über Sprachordner hinweg („../00_Uebersicht.pdf“, „en/00_Uebersicht.pdf“): das HTML liegt
    dafür im Temp-Ordner unter demselben Unterordner wie das Markdown (wurzel/en/doku.html).
    Danach die Querverweistabelle (xref) neu berechnen, weil sich die Längen ändern."""
    from urllib.parse import unquote
    b = open(pfad, "rb").read()
    muster = re.compile(rb"/S\s*/URI\s*/URI\s*\((file:[^)]*?\.pdf)\)")
    teile, deltas, pos = [], [], 0
    for m in muster.finditer(b):
        uri = unquote(m.group(1).decode("latin-1"))
        ziel = re.sub(r"^file:/+", "", uri).replace("/", os.sep)
        if wurzel and html_ordner and os.path.normcase(ziel).startswith(os.path.normcase(wurzel)):
            rel = os.path.relpath(ziel, html_ordner).replace(os.sep, "/")
        else:
            rel = os.path.basename(ziel)
        neu = b"/S /GoToR /F (" + rel.encode("ascii") + b") /D [0 /Fit]"
        teile += [b[pos:m.start()], neu]
        deltas.append((m.start(), len(neu) - (m.end() - m.start())))
        pos = m.end()
    if not deltas:
        return 0
    teile.append(b[pos:])
    neu_b = b"".join(teile)

    def verschiebe(o):
        return o + sum(d for p, d in deltas if p < o)
    # klassische xref-Tabelle (so schreibt sie Edge): Einträge „oooooooooo ggggg n“ neu setzen
    xm = list(re.finditer(rb"\nxref\s*\n(\d+) (\d+)\s*\n", neu_b))[-1]
    start, anzahl = int(xm.group(1)), int(xm.group(2))
    p = xm.end()
    eintraege = []
    for i in range(anzahl):
        e = neu_b[p:p + 20]
        o, g, art = int(e[:10]), e[11:16], e[17:18]
        eintraege.append(b"%010d %s %s \n" % (verschiebe(o) if art == b"n" else o, g, art))
        p += 20
    sx = re.search(rb"startxref\s*\n(\d+)", neu_b[p:])
    xref_neu = verschiebe(int(re.findall(rb"startxref\s*\n(\d+)", b)[-1]))
    neu_b = (neu_b[:xm.end()] + b"".join(eintraege) + neu_b[p:p + sx.start()]
             + b"startxref\n%d" % xref_neu + neu_b[p + sx.end():])
    open(pfad, "wb").write(neu_b)
    return len(deltas)




def bild_html(pfad, unterschrift):
    img = Image.open(pfad).convert("RGB")
    puffer = io.BytesIO()
    img.save(puffer, "PNG", optimize=True)
    b64 = base64.b64encode(puffer.getvalue()).decode()
    # Kleine Fenster (z. B. Rückfrage) nicht auf volle Breite aufblasen, sonst sieht man Pixel:
    # Hauptfenster (~1.840 px) = 100 %, kleinere Bilder anteilig, etwas größer (Faktor ~1,3) damit lesbar
    breite = min(100, round(img.width / 14))
    return f'<figure><img style="width:{breite}%" src="data:image/png;base64,{b64}"><figcaption>{html.escape(unterschrift)}</figcaption></figure>'


def bilder_einsetzen(text, ordner):
    """Zeilen „![Unterschrift](pfad.png)“ -> Platzhalter, nach der Umwandlung durch das Bild ersetzt"""
    bilder = []

    def ersetzen(m):
        bilder.append(bild_html(os.path.normpath(os.path.join(ordner, m.group(2))), m.group(1)))
        return f"\nBILD{len(bilder) - 1}ENDE\n"
    return re.sub(r"^!\[([^\]]*)\]\(([^)]+)\)\s*$", ersetzen, text, flags=re.M), bilder


def teile(sprache):
    """Die Teile der Anleitung einer Sprache: 00_Uebersicht.md, 01_….md … (nicht die Release-Notes, nicht der Verweis Anleitung.md)"""
    ordner = os.path.join(PROJEKT, "Anleitung", sprache)
    return sorted(n[:-3] for n in os.listdir(ordner) if re.fullmatch(r"\d\d_[\w-]+\.md", n))


def baue(sprache):
    """Jeder Teil wird ein eigenes PDF; Verweise „x.md“ zwischen den Teilen zeigen danach auf „x.pdf“ im selben Ordner."""
    ordner = os.path.join(PROJEKT, "Anleitung", sprache)
    wurzel = tempfile.mkdtemp()
    html_ordner = os.path.join(wurzel, sprache)
    os.makedirs(html_ordner, exist_ok=True)
    benutzer = os.path.basename(os.path.expanduser("~")).encode("utf-8")
    for name in teile(sprache):
        text = open(os.path.join(ordner, name + ".md"), encoding="utf-8-sig").read()
        titel = re.search(r"^# (.+)$", text, re.M).group(1).strip()
        text, bilder = bilder_einsetzen(text, ordner)
        body = md_zu_html(text, False)
        for i, b in enumerate(bilder):
            body = body.replace(f"<p>BILD{i}ENDE</p>", b).replace(f"BILD{i}ENDE", b)
        doc = (f"<!doctype html><html lang='{sprache}'><head><meta charset='utf-8'><title>{html.escape(titel)}</title>"
               f"<style>{CSS}</style></head><body>{body}<div class='fuss'>{html.escape(titel)}</div></body></html>")
        tmp = os.path.join(html_ordner, name + ".html")
        open(tmp, "w", encoding="utf-8").write(doc)
        ziel = os.path.join(ordner, name + ".pdf")
        profil = tempfile.mkdtemp()
        subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={profil}",
                        f"--print-to-pdf={ziel}", "file:///" + tmp.replace("\\", "/")], check=True, timeout=180, capture_output=True)
        links_relativ(ziel, wurzel, html_ordner)
        roh = open(ziel, "rb").read()
        print(sprache, name, round(len(roh) / 1024), "KB", "ACHTUNG file:" if b"file:" in roh else "",
              "ACHTUNG Benutzername" if benutzer in roh else "")
    alt = os.path.join(ordner, "Anleitung.pdf")              # die frühere Gesamtanleitung
    if os.path.exists(alt):
        os.remove(alt)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if not EDGE:
        sys.exit("Microsoft Edge nicht gefunden.")
    for s in sys.argv[1:] or ("de", "en", "es"):
        baue(s)
