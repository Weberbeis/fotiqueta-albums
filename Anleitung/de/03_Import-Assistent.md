# Fotiqueta Albums – Import-Assistent

*Teil 03 der Anleitung · zurück zur [Übersicht](00_Uebersicht.md)*

Holt Alben als Tag „Album/Name“ in die Fotos am PC, genau wie Fotiqueta. Es kommen nur Tags dazu, keine fallen weg, und das
Dateidatum bleibt.

| Schritt | Was passiert |
|---|---|
| **1 Quelle wählen** | Woher die Alben kommen: **Nextcloud** (gespeicherte Verbindung), **Google Fotos** (Takeout-Export), **OneDrive**, **iCloud** oder **Eigene Alben** (ZIP-Dateien oder Ordner). Nach der Wahl steht dort, wie Sie die Alben bekommen; darunter wählen Sie die Datei. |
| **2 Plan erstellen** | Liest die Alben und sucht die passenden Fotos im Bilderordner. Es ändert sich nichts. |
| **3 Alben auswählen** | Haken setzen oder entfernen. Grau = nichts zu tun, gelb = Fotos fehlen (**Ausgelassene ansehen …** nennt den Grund). |
| **4 Album-Tags schreiben** | **In die Fotos schreiben …** – nach der Rückfrage wird jedes Foto gesichert, bekommt den Tag und wird kontrolliert. |
| **5 Fertig** | Ergebnis. **Rückgängig machen …** führt zu den Sicherungen, **Neuer Durchgang** beginnt von vorn. |

![Import-Assistent, Schritt 3](../../docs/bilder/import_auswahl.png)

Mit **Zurück** oder einem Klick im Ablauf gehen Sie jederzeit einen Schritt zurück. Ändern Sie die Quelle, gilt der Plan nicht
mehr und wird neu erstellt. Schreibt Fotiqueta gerade in die Fotos, wartet das Programm, bis Fotiqueta fertig ist.

Zu jeder Quelle gibt es einen eigenen Teil mit allen Schritten:

- [Quelle Nextcloud](04_Nextcloud.md) – Alben aus Nextcloud oder vom Handy in die Fotos holen.
- [Quelle Google Fotos](05_Google_Fotos.md) – Export bei Google anfordern (Takeout), herunterladen und einlesen.
- [Quelle OneDrive](06_OneDrive.md) – Album als ZIP herunterladen, umbenennen und einlesen.
- [Quelle iCloud](07_iCloud.md) – Album auf icloud.com markieren, herunterladen, umbenennen und einlesen.
- [Quelle Eigene Alben](08_Eigene_Alben.md) – Alben selbst als ZIP oder Ordner zusammenstellen – für jeden anderen Dienst.

## Was mit den Fotos aus der ZIP geschieht

Das gilt für OneDrive, iCloud und Eigene Alben:

- **Fotos, die schon im Bilderordner liegen,** bekommen nur den Album-Tag – es entstehen keine Doppelten.
- **Fotos, die noch fehlen,** werden beim Schreiben in den Ordner bei **Fehlende Fotos nach:** ausgepackt, je Album ein
  Unterordner, und bekommen dort den Album-Tag. Vorschlag: „Album-Import“ im Bilderordner; ein anderer Ordner oder ein anderes
  Laufwerk ist möglich. Ausgepackte Fotos behalten das Dateidatum aus der ZIP. Vor dem Start prüft das Programm, ob der Platz
  reicht.
- **Die ZIP-Datei wird nur gelesen** und darf in „Downloads“ bleiben. Danach können Sie sie löschen.
- **Stoppen** können Sie jederzeit. Im letzten Schritt setzt **Weitermachen** denselben Plan fort.
- **ZIP-Dateien mit Passwort** kann das Programm nicht lesen. Solche Fotos werden übergangen, und der Plan nennt die Datei.
  Packen Sie die Fotos dann ohne Passwort neu.
- **Fotiqueta braucht die ZIP nicht:** Es liest die Alben aus den Tags in den Fotos. Die ausgepackten Fotos sind für Fotiqueta
  neue Fotos, die Sie dort wie gewohnt umbenennen und mit „Ordnerstruktur bauen“ einsortieren können – der Album-Tag wandert
  mit.

## Wie das Programm Ihre Fotos findet

Ein Foto aus einer Quelle gilt als dasselbe wie eines im Bilderordner, wenn

1. die Bytes gleich sind (exakt dieselbe Datei), oder
2. Name und Größe gleich sind, oder
3. – bei Album-ZIPs – **Aufnahmezeit und Kameramodell** gleich sind. Das braucht es, wenn Fotiqueta das Foto umbenannt und Tags
   hineingeschrieben hat: Aus „IMG_2186.JPG“ wurde „IMG_20261104_114245.jpg“, Name und Bytes stimmen nicht mehr, Aufnahmezeit
   und Kamera aber schon. Gelesen werden dafür nur Fotos, deren Name diese Zeit enthält – das geht schnell. Bei Google gilt
   entsprechend die Aufnahmezeit aus dem Export.

Passt mehr als ein Foto (Serienbilder in derselben Sekunde), vergleicht das Programm den Bildinhalt. Bleibt es unklar,
entscheidet es nicht: Das Foto wird als ausgelassen gemeldet und auch nicht ausgepackt – lieber eines zu wenig als ein falsches
oder ein doppeltes. Dasselbe Foto zweimal in einer ZIP (iCloud: „IMG_2186-1.JPG“) zählt einmal. **Videos** werden übergangen.

---

Weiter mit: [Quelle Nextcloud](04_Nextcloud.md)
