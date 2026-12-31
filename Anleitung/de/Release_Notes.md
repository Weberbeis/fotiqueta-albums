# Fotiqueta Albums – Release-Notes

## Version 27.01.01

### Das Wichtigste in Kürze

- **Papierkorb im Bilderordner:** Ist der Bilderordner ein ganzes Laufwerk oder eine digiKam-Sammlung, bleiben gelöschte Fotos
  im Papierkorb jetzt außen vor. Vorher standen sie mit im Plan und konnten Album-Tags bekommen. Auch versteckte Ordner und
  Systemordner werden übergangen, wie in Fotiqueta.
- **Umlaute in alten Bildbeschreibungen:** Manche älteren Programme haben Beschreibung und Ort ohne Angabe des Zeichensatzes in
  die Fotos geschrieben. Umlaute darin bleiben jetzt erhalten, wenn ein Album-Tag dazukommt. Vorher konnten sie danach unlesbar
  sein. Das unveränderte Foto liegt in jedem Fall in der Sicherung.

### Außerdem

- **Gesperrte Fotos beim Import:** Lassen sich Fotos gerade nicht lesen, weil ein anderes Programm sie benutzt, geht der Plan
  trotzdem weiter. Vorher brach er ab.
- **Lange Pfade:** Der Import-Assistent erkennt jetzt auch Fotos wieder, deren Pfad länger als 260 Zeichen ist. Vorher galten
  sie als fehlend und konnten ein zweites Mal ausgepackt werden. Dasselbe gilt für Google-Exporte und Album-Ordner, die so tief
  liegen. Auch die Ordner-Angaben von Fotiqueta werden beim Umbenennen eines Albums in so tiefen Ordnern gefunden.
- **Kopfzeile in kleinen Fenstern:** „Anleitung“, „Neuigkeiten“, „Nach Updates suchen“ und **In Fotiqueta öffnen** sind immer
  ganz zu sehen. Wird es eng, geben die Felder für Bilderordner und Verbindung Platz ab.
- **Nie zugleich mit Fotiqueta schreiben:** Kann Windows nicht feststellen, ob Fotiqueta gerade in die Fotos schreibt, ändert
  das Programm nichts und sagt es Ihnen. Vorher schrieb es in seltenen Fällen trotzdem.
- **Weitere Fälle beim Import:** Eine ZIP-Datei, die sich nicht öffnen lässt, hält den Plan nicht mehr auf. Ist ein Laufwerk
  einmal nicht angeschlossen, bleibt gemerkt, welche Fotos dort schon zugeordnet sind. Ein Album wie „... am Meer“ kommt in den
  Ordner „_... am Meer“, denn Ordner mit einem Punkt am Anfang gelten als versteckt.
- **Umbenennen bei schlechter Verbindung:** Fällt die Verbindung aus, gleich nachdem Nextcloud das Album umbenannt hat, bekommen
  auch die Fotos den neuen Namen. Vorher behielten sie den alten.
- **Nextcloud-Adresse mit Umlaut:** Umlaute in der Adresse werden jetzt so umgeschrieben, wie es auch der Browser macht. Vorher
  wurde die Anmeldung im Browser damit abgelehnt.

## Version 26.12.27

### Das Wichtigste in Kürze

- **Im Browser anmelden:** Unter „Verbindungen“ genügt jetzt die Adresse Ihrer Nextcloud. Sie melden sich im Browser an – dort
  füllt Ihr Passwortmanager aus, und auch die Anmeldung in zwei Schritten funktioniert –, und Nextcloud gibt dem Programm ein
  eigenes App-Passwort. Ihr Nextcloud-Passwort sieht das Programm nie. Der bisherige Weg mit einem selbst erstellten
  App-Passwort bleibt.
- **Sicherungsordner und Bilderordner getrennt:** Liegen die beiden ineinander, lehnt das Programm das jetzt ab – bei der Wahl
  der Ordner, bei einem Ordner aus Fotiqueta, vor jedem Plan und vor dem Schreiben. Vorher konnten Sicherungskopien wie Fotos
  behandelt werden und selbst Album-Tags bekommen. Wählen Sie in diesem Fall unter „Sicherungen“ einen anderen
  Sicherungsordner.

### Außerdem

- **Konto hat schon eine Verbindung:** Nach der Anmeldung im Browser bekommt die vorhandene Verbindung das neue App-Passwort;
  es entsteht keine zweite.
- **Sicherung:** Sicherungskopien und zurückgespielte Fotos werden fest auf die Festplatte geschrieben, bevor sie an ihren
  Platz kommen – das schützt bei einem Stromausfall. Ein Lauf lässt sich jetzt auch dann ganz zurücknehmen, wenn eine nicht
  mehr gebrauchte Sicherung nicht ausgetragen werden konnte, zum Beispiel bei voller Festplatte.
- **Antworten von Nextcloud:** Das Programm liest je Antwort höchstens 64 MB und keine Antworten mit eigenen Zeichendefinitionen
  (DTD). Für Ihre Alben ändert sich dadurch nichts.
- **Seite „Verbindungen“:** Der Einleitungssatz ist ganz zu lesen. In kleinen Fenstern bleiben Meldung und Knöpfe sichtbar; die
  Liste der Verbindungen zeigt dann weniger Zeilen.
- **Abgelehnte Anmeldung:** Die Meldung nennt jetzt auch den Weg über den Browser.
- **Neue Symbole:** Der Import zeigt ein Haus, in das ein Pfeil hineingeht – er bringt Ihre Alben nach Hause. Der Export
  zeigt einen Pfeil in die Wolke, „Verbindungen“ einen Stecker.
- **Alben umbenennen:** Schreibt Fotiqueta gerade in die Fotos, wartet das Programm jetzt vor der ersten Änderung. Wer beim
  Warten „Stoppen“ klickt, lässt alles, wie es war; vorher konnte das Album in Nextcloud schon umbenannt sein, die Fotos aber
  noch nicht.
- **Album-ZIPs mit Passwort:** Fotos aus ZIP-Dateien mit Passwort oder mit einem Packverfahren, das das Programm nicht
  auspacken kann, werden übergangen; der Plan nennt Datei und Anzahl. Bei einer beschädigten ZIP-Datei steht der Grund je
  Foto unter „Ausgelassene ansehen“. Vorher erschien dafür nur „Programmfehler“.
- **Album-ZIPs vom Mac:** Umlaute und Akzente in den Namen der Fotos stimmen jetzt.
- **Auspacken:** Liegt am geplanten Platz inzwischen eine andere Datei, bekommt sie keinen Album-Tag. Ein neuer Plan wählt
  einen freien Namen.
- **„Weitermachen“ nach „Stoppen“:** Im letzten Schritt der Assistenten setzt der Knopf „Weitermachen“ denselben Plan fort. Die
  Meldung nennt jetzt auch Fotos, die schon ausgepackt sind.
- **Rückgängig:** Solange das Programm dabei auf Fotiqueta wartet, gibt es „Stoppen“; geändert ist dann noch nichts. Ein
  umbenanntes Album lässt sich auch zurücknehmen, wenn gerade eine Verbindung zu Google gewählt ist.
- **Google-Export im Bilderordner:** Liegt der ausgepackte Export im Bilderordner, lehnt das Programm ihn jetzt ab. Die Fotos
  würden sonst mit sich selbst verglichen.
- **Voller Temp-Ordner:** Der Plan bricht jetzt mit einer Meldung ab. Vorher konnte ein Foto übergangen und später doppelt
  ausgepackt werden.
- **Lange Pfade:** Fotos in Ordnern mit mehr als 260 Zeichen im Pfad werden jetzt gefunden.
- **Kleinigkeiten:** Ein Ordner aus Fotiqueta wartet, solange eine Rückfrage offen ist. „Ausgelassene ansehen“ zeigt auch
  Fotos, die auf ein anderes Laufwerk ausgepackt wurden.
- **Anleitung:** Die Teile „Verbindung einrichten“ und „Hilfe“ beschreiben die Anmeldung im Browser. Die Teile
  „Import-Assistent“, „Google Fotos“, „Eigene Alben“, „Export-Assistent“, „Alben umbenennen“, „Zusammenarbeit mit
  Fotiqueta“, „Sicherungen“ und „Hilfe“ nennen die neuen Regeln und Meldungen.

## Version 26.12.23

### Das Wichtigste in Kürze

- **Import-Assistent und Export-Assistent:** Statt eines Menüeintrags je Dienst führen jetzt zwei Assistenten Schritt für
  Schritt: Quelle wählen, Plan erstellen, Alben auswählen, schreiben, fertig. Links steht immer, wo Sie gerade sind. Der
  Import-Assistent ist die Startseite.
- **Alben aus OneDrive, iCloud und jedem anderen Dienst:** Laden Sie ein Album als ZIP-Datei herunter und geben Sie der Datei
  den Namen des Albums – das Programm schreibt den Album-Tag in Ihre Fotos. Unter „Eigene Alben“ stellen Sie Alben auch selbst
  als ZIP-Datei oder Ordner zusammen. Eine Verbindung braucht es dafür nicht.
- **Fehlende Fotos kommen mit:** Fotos aus der ZIP, die noch nicht in Ihrem Bilderordner liegen, werden in einen Ordner Ihrer
  Wahl ausgepackt, je Album ein Unterordner, und bekommen dort den Album-Tag. Fotos, die Sie schon haben, bekommen nur den Tag –
  es entstehen keine Doppelten.
- **Anleitung zu jeder Quelle:** Schritt 1 zeigt für Nextcloud, Google Fotos, OneDrive, iCloud und Eigene Alben, was zu tun ist,
  und öffnet auf Wunsch die Seite des Anbieters im Browser. Die Anleitung besteht jetzt aus einzelnen Teilen mit einer
  Übersicht; zu jeder Quelle gibt es einen eigenen.

### Außerdem

- **Von Fotiqueta umbenannte Fotos** erkennt der Import an Aufnahmezeit, Kamera und Bildinhalt wieder. Ist ein Foto nicht sicher
  dasselbe, wird es weder getaggt noch ausgepackt, sondern im Plan genannt.
- **Google-Export ohne Verbindung:** Den Export von takeout.google.com wählen Sie direkt im Import-Assistenten.
- **Einzelne ZIP-Dateien:** Wer einzelne ZIP-Dateien wählt, hat die Alben schon gewählt – der Schritt „Alben auswählen“ entfällt.
- **Vor dem Auspacken** prüft das Programm, ob der Platz reicht. Ausgepackte Fotos behalten das Dateidatum aus der ZIP.
- **HEIC und andere Dateiarten,** die keinen Album-Tag bekommen können, nennt der Plan beim Namen.
- **Verbindungen:** Neu einrichten lässt sich nur noch Nextcloud. Früher gespeicherte Google-Verbindungen bleiben erhalten.
- **Bilderordner:** Er bleibt auch ohne Verbindung gemerkt.
- **Kopf und Menü:** „Albums“ steht mit den Fotokarten aus dem Logo unter „Fotiqueta“. Ohne Verbindung zeigt das Menü kein „!“
  mehr, und statt eines Hinweisfensters bietet Schritt 1 die Einrichtung an.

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
