# Fotiqueta Albums – Einleitung

*Teil 01 der Anleitung · zurück zur [Übersicht](00_Uebersicht.md)*

## Wozu das Programm da ist

Fotiqueta schreibt Alben als Tag in die Fotos, zum Beispiel **„Album/Städtereisen“**. Damit gehören die Alben Ihnen: Sie
stecken in jeder Datei und wandern mit jeder Kopie mit – auf eine Sicherungsplatte, einen neuen PC oder zu einem anderen
Dienst. Die meisten haben ihre Alben aber schon in einem Dienst: Nextcloud, Google Fotos, OneDrive oder iCloud. Dieses Programm
holt sie von dort in die Fotos und bringt sie bei Bedarf wieder in Nextcloud.

Links im Menü stehen zwei Assistenten:

- **Import-Assistent:** Alben aus Nextcloud, einem Google-Fotos-Export oder heruntergeladenen Album-ZIPs (OneDrive, iCloud,
  selbst gepackt …) kommen als Album-Tag in Ihre Fotos. Meist der erste Schritt.
- **Export-Assistent:** Aus den Album-Tags Ihrer Fotos entstehen Alben in Nextcloud.

Beide führen in fünf Schritten durch: links steht der **Ablauf** als Checkliste, rechts immer nur der aktuelle Schritt.

- **Vor dem Schreiben sehen Sie immer den Plan.** „Plan erstellen“ liest nur.
- **Fotos am PC ändern sich nur nach einer Rückfrage.** Jedes Foto wird vorher gesichert.
- **In Diensten wird nichts gelöscht.** In Nextcloud werden Fotos nur verknüpft, Google, OneDrive und iCloud werden nur gelesen.

![Import-Assistent, Schritt 1](../../docs/bilder/import_quelle.png)

## Was Sie brauchen

- Windows 10 oder 11
- Ihren **Bilderordner** am PC (oben im Programm gewählt) – der Ordner, mit dem auch Fotiqueta arbeitet
- Je nach Quelle:
  - **Nextcloud** mit der App „Fotos“ (getestet mit Nextcloud 34) und den Nextcloud-Client am PC. Angemeldet wird im
    Browser oder mit einem **App-Passwort** (siehe [Verbindung einrichten](02_Verbindung.md))
  - **Google Fotos:** einen Export von takeout.google.com (siehe [Quelle Google Fotos](05_Google_Fotos.md))
  - **OneDrive, iCloud und andere:** die Alben als ZIP-Datei heruntergeladen (siehe [OneDrive](06_OneDrive.md),
    [iCloud](07_iCloud.md) und [Eigene Alben](08_Eigene_Alben.md))

ExifTool ist bei der EXE schon dabei.

## Start

Die ZIP-Datei in einen eigenen Ordner entpacken und **Fotiqueta-Albums.exe** starten. Den Ordner „exiftool“ bitte daneben liegen
lassen. Eine Verknüpfung auf dem Desktop oder im Startmenü legen Sie unter **Technik & System** an.

Windows kann beim ersten Start warnen, weil die EXE nicht signiert ist. Dann auf „Weitere Informationen“ und „Trotzdem ausführen“
klicken.

---

Weiter mit: [Verbindung einrichten](02_Verbindung.md)
