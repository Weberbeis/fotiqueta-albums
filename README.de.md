[English](README.md) · **Deutsch** · [Español](README.es.md)

# Fotiqueta Albums

Gleicht die Album-Tags in Ihren Fotos mit den Alben in Ihrer Nextcloud ab und übernimmt Alben aus Google Fotos. Ergänzung zu
[Fotiqueta](https://github.com/Weberbeis/fotiqueta), läuft aber auch ohne.

> Eigenständiges Programm, nicht Teil von Fotiqueta und nicht mit der Nextcloud GmbH verbunden. „Nextcloud“ ist eine Marke der Nextcloud GmbH.

**[Anleitung](Anleitung/de/Anleitung.md)** · [Neuigkeiten](Anleitung/de/Release_Notes.md) · [Herunterladen](https://github.com/Weberbeis/fotiqueta-albums/releases)

![Fotos → Nextcloud](docs/bilder/seite_fotos_nextcloud.png)

## Was es kann

- **Fotos → Nextcloud:** Legt aus Album-Tags wie `Album/Städtereisen` Alben in Nextcloud an. Die Fotos werden nur verknüpft, nicht
  kopiert, und am PC nicht verändert.
- **Nextcloud → Fotos:** Schreibt Alben, die es nur in Nextcloud gibt, als Album-Tag in die Fotos.
- **Google → Fotos:** Übernimmt Alben aus einem Google-Takeout-Export als Album-Tag in die Fotos. Es wird nur gelesen.
- **Mit Fotiqueta zusammen:** Beide Programme spielen sich einen Bilderordner zu. Zugangsdaten bleiben in Fotiqueta Albums.
- **Alben:** Alle Alben ansehen und umbenennen, in Nextcloud und in den Fotos zugleich.
- **Sicherungen:** Vor jeder Änderung an Fotos wird gesichert. Jeder Lauf lässt sich rückgängig machen.
- **Mehrere Verbindungen**, jede mit eigenem Bilderordner.
- **Drei Sprachen** wie Fotiqueta: Deutsch, Englisch, Spanisch.

## Voraussetzungen

- Windows 10 oder 11, für den Start aus dem Quellcode Python 3.14
- [ExifTool](https://exiftool.org)
- Nextcloud mit der App „Fotos“ (getestet mit Version 34)
- Der Bilderordner liegt im Ordner des Nextcloud-Clients, die Fotos sind hochgeladen.

## Start

1. In Nextcloud unter *Persönliche Einstellungen › Sicherheit* ein eigenes App-Passwort für Fotiqueta Albums erstellen – mit dem
   Konto, dem die Fotos gehören. Nie das normale Passwort oder ein Administrator-Kennwort ins Programm eintragen.
2. `Nextcloud_Alben_starten.bat` starten oder mit `EXE_erstellen.bat` eine EXE bauen.
3. Unter *Verbindungen* Server, Benutzername und App-Passwort eintragen, oben den Bilderordner wählen, dann **Prüfen**. Dabei wird nur
   gelesen.

## Sicherheit

- Kein automatischer Kontakt zu anderen Servern. Nur „Nach Updates suchen“ fragt auf Klick bei GitHub nach der neuesten Version.
- Nur `https`. Auf dem Server wird nichts gelöscht und nichts hochgeladen.
- Das App-Passwort steht in keiner Datei des Programms. Auf Wunsch merkt es sich Windows verschlüsselt.
- Die Alben-Schnittstelle von Nextcloud ist nicht offiziell dokumentiert und kann sich mit einem Update ändern.

## Lizenz

[MIT](LICENSE)
