# Fotiqueta Albums – Release-Notes

## Version 26.12.22

### Das Wichtigste in Kürze

- **Google → Fotos:** Alben aus Google Fotos kommen als Album-Tag in Ihre Fotos. Google lässt keine Programme mehr Alben lesen,
  darum liest Fotiqueta Albums einen Export von takeout.google.com, als Ordner oder ZIP-Datei. In Google ändert sich nichts.
- **Zusammen mit Fotiqueta:** „In Fotiqueta öffnen“ (oben rechts) öffnet den Bilderordner im Tag-Editor von Fotiqueta. In
  Fotiqueta öffnet „Mit Cloud abgleichen …“ im Fenster „Alben“ dieses Programm mit dem Ordner. Übergeben wird nur der Ordner,
  nie Zugangsdaten. Dafür braucht es die gleichzeitig erschienene Fotiqueta-Version 26.12.22.
- **Nicht gleichzeitig schreiben:** Schreibt Fotiqueta gerade Tags in die Fotos, wartet dieses Programm, und umgekehrt.

### Außerdem

- **Menü:** Links stehen jetzt **Export** („Fotos → Nextcloud“) und **Import** („Nextcloud → Fotos“, „Google → Fotos“).
- **Import-Einträge ausblenden:** Was Sie nie brauchen, wählen Sie unter „Technik & System“ ab.
- **Hinweis ohne Verbindung:** Fehlt für einen Abgleich die passende Verbindung, fragt das Programm, ob Sie sie einrichten
  möchten.
- **Je Bilderordner ein Dienst:** Ein Bilderordner gehört zu genau einer Verbindung.
- **Videos** werden beim Abgleich übergangen. Alben bekommen nur Fotos.
- **Gesperrte Knöpfe** sind grau statt hellblau, wie in Fotiqueta.

## Version 26.12.18 (erste Freigabe)

### Das Wichtigste in Kürze

- **Fotos → Nextcloud:** Aus den Album-Tags Ihrer Fotos werden Alben in Nextcloud. Die Fotos werden dort nur verknüpft, nicht
  kopiert, und bleiben am PC unverändert.
- **Nextcloud → Fotos:** Alben, die Sie in Nextcloud oder am Handy angelegt haben, kommen als Album-Tag in die Fotos, so wie
  Fotiqueta sie schreibt.
- **Alben umbenennen:** Ein neuer Name gilt in Nextcloud, in den Fotos und in den Ordner-Angaben von Fotiqueta zugleich.
- **Sicherungen:** Vor jeder Änderung an Fotos wird gesichert. Jeder Lauf lässt sich rückgängig machen, ein Umbenennen auch in
  Nextcloud. Am Ende zeigt ein Fenster, was wieder wie vorher ist.

### Außerdem

- **Mehrere Verbindungen:** Jede Nextcloud bekommt ihren eigenen Bilderordner. Gewechselt wird oben im Kopf.
- **App-Passwort:** Auf Wunsch merkt es sich Windows, verschlüsselt. Es steht in keiner Datei des Programms.
- **Erst prüfen:** „Prüfen“ zeigt vor jeder Übertragung, was passieren würde. Dabei wird nur gelesen.
- **Stoppen und weitermachen:** Eine Übertragung lässt sich jederzeit stoppen. Beim nächsten Mal kommt nichts doppelt.
- **Verknüpfungen:** Desktop und Startmenü per Knopf unter „Technik & System“.
- **Hilfe im Programm:** Anleitung, Neuigkeiten und „Nach Updates suchen“ stehen oben rechts.
- **Ein Fenster:** Das Programm läuft nur einmal. Ein zweiter Start holt das offene Fenster nach vorn.
- **Gemeinsame Sicherungen:** Ohne eigene Wahl nimmt das Programm den Sicherungsordner von Fotiqueta. So sieht jedes
  Programm die Läufe des anderen.
- **Drei Sprachen:** Deutsch, Englisch und Spanisch wie in Fotiqueta. Beim ersten Start gilt die Sprache von Fotiqueta, sonst die
  von Windows.

### Bekannte Grenzen

- **Nextcloud-Version:** Getestet mit Nextcloud 34. Die Alben-Schnittstelle ist nicht offiziell dokumentiert und kann sich mit
  einem Update ändern.
- **Tag entfernt:** Nimmt man einem Foto den Album-Tag, bleibt es im Nextcloud-Album.
- **Erster Start:** Die EXE ist nicht signiert. Windows kann beim ersten Start warnen.
