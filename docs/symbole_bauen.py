"""Fotiqueta Albums: eigene Symbole für Menü und Seitenkopf zeichnen -> bilder/sym_*.png in allen Größen (stil.GROESSEN).

Import = Pfeil durch die Tür ins Haus („nach Hause bringen“), Export = Pfeil in die Wolke, Verbindungen = Stecker
(Nutzer 27.12.2026). Braucht cairosvg (pip install cairosvg); nur nötig, wenn sich ein Symbol ändert."""
import os
import sys

import cairosvg

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, WURZEL)
import stil as S  # noqa: E402

LINIEN = {
    "haus": "M2.5 11.3L12 3.5L21.5 11.3M5 18V20.5H19V9.4M.8 14.5H14M10.6 11.1L14 14.5L10.6 17.9",
    "wolke": "M7.5 17.5H6.8a4.3 4.3 0 0 1-.6-8.55A6 6 0 0 1 17.7 8.6a4.5 4.5 0 0 1-.5 8.9H16.5M12 22.5V11.5M8.8 14.7L12 11.5L15.2 14.7",
    "stecker": "M9 2.5v5M15 2.5v5M6.5 7.5h11v4a5.5 5.5 0 0 1-11 0zM12 17v4.5"}
FASSUNGEN = {"": (16, S.TEXT), "_weiss": (16, "#ffffff"), "_gross": (24, S.TITEL_BLAU)}      # Menü, gewählt, Seitenkopf

for name, linie in LINIEN.items():
    for zusatz, (seite, farbe) in FASSUNGEN.items():
        for stufe in S.GROESSEN:
            n = round(seite * stufe / 100)
            svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{n}" height="{n}" viewBox="0 0 24 24"><path d="{linie}" fill="none" '
                   f'stroke="{farbe}" stroke-width="{1.5 if zusatz == "_gross" else 1.7}" stroke-linecap="round" stroke-linejoin="round"/></svg>')
            cairosvg.svg2png(bytestring=svg.encode(), write_to=os.path.join(WURZEL, "bilder", f"sym_{name}{zusatz}_{stufe}.png"))
