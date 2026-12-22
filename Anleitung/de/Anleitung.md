# Fotiqueta Albums – Anleitung

*Ergänzung zu [Fotiqueta](https://github.com/Weberbeis/fotiqueta), läuft auch ohne*

## Wozu das Programm da ist

Fotiqueta schreibt Alben als Tag in die Fotos, zum Beispiel **„Album/Städtereisen“**. Nextcloud liest diese Tags nicht. Dieses
Programm gleicht beides ab: Aus den Tags werden Alben in Ihrer Nextcloud, und Alben aus Nextcloud kommen als Tag in die Fotos.
Alben aus **Google Fotos** übernimmt es über einen Google-Takeout-Export in die Fotos.

Links im Menü stehen unter **Export** die Richtung „Fotos → Nextcloud“ und unter **Import** „Nextcloud → Fotos“ und
„Google → Fotos“.

- **In Nextcloud werden Fotos nur verknüpft.** Es entstehen keine Kopien, nichts wird hochgeladen und nichts gelöscht.
- **Fotos am PC ändern sich nur nach einer Rückfrage.** Jedes Foto wird vorher gesichert.
- **„Prüfen“ liest nur.** Sie sehen immer zuerst, was passieren würde.

![Seite „Fotos → Nextcloud“ nach dem Prüfen](../../docs/bilder/seite_fotos_nextcloud.png)

## Was Sie brauchen

- Windows 10 oder 11
- Nextcloud mit der App „Fotos“ (getestet mit Nextcloud 34)
- Den Nextcloud-Client am PC. Der Bilderordner liegt in seinem Ordner, und die Fotos sind fertig hochgeladen.
- Ein **App-Passwort** nur für Fotiqueta Albums. Wie Sie es erstellen, steht unter „Verbindung einrichten“.
- Für Google Fotos statt Nextcloud: einen **Export von takeout.google.com**, als entpackten Ordner oder ZIP-Datei.

ExifTool ist bei der EXE schon dabei.

## Start

Die ZIP-Datei in einen eigenen Ordner entpacken und **Fotiqueta-Albums.exe** starten. Den Ordner „exiftool“ bitte daneben liegen
lassen. Eine Verknüpfung auf dem Desktop oder im Startmenü legen Sie unter **Technik & System** an.

Windows kann beim ersten Start warnen, weil die EXE nicht signiert ist. Dann auf „Weitere Informationen“ und „Trotzdem ausführen“
klicken.

## Verbindung einrichten

> **Wichtig:** Melden Sie sich im Programm nie mit Ihrem normalen Nextcloud-Passwort an – und schon gar nicht mit einem
> Administrator-Kennwort. Fotiqueta Albums braucht ein eigenes App-Passwort. Das können Sie in Nextcloud jederzeit einzeln
> widerrufen, ohne Ihr Passwort zu ändern.

**Zuerst in Nextcloud ein App-Passwort erstellen:**

1. Nextcloud im Browser mit dem Benutzerkonto öffnen, dem die Fotos gehören. Nicht mit einem Administrator-Konto.
2. Rechts oben auf Ihr Profilbild klicken, dann **Persönliche Einstellungen › Sicherheit**.
3. Ganz unten bei „Geräte & Sitzungen“ als App-Namen „Fotiqueta Albums“ eintragen und **Neues App-Passwort erstellen**
   klicken.
4. Nextcloud zeigt Benutzername und Passwort nur einmal an. Lassen Sie das Fenster offen, bis beides im Programm eingetragen ist.

**Dann im Programm:**

1. **Verbindungen** öffnen. Server, Benutzername und App-Passwort eintragen.
2. **Prüfen und speichern** klicken. Gespeichert wird erst, wenn die Anmeldung geklappt hat.
3. Oben bei **Bilderordner** den Ordner mit Ihren Fotos wählen.

![Seite „Verbindungen“](../../docs/bilder/seite_verbindungen.png)

| Element | Wirkung |
|---|---|
| **App-Passwort merken** | Windows speichert das App-Passwort verschlüsselt, gebunden an Ihr Windows-Konto. Es steht in keiner Datei des Programms. Ohne Häkchen gilt es nur, bis Sie das Programm schließen. |
| **Verwenden** | Wechselt zur markierten Verbindung. Jede Verbindung hat ihren eigenen Bilderordner. Wechseln geht auch oben im Kopf. |
| **Entfernen …** | Löscht nur die Angaben in diesem Programm. Alben und Fotos in Nextcloud bleiben. |

Ihr normales Nextcloud-Passwort wird nie gebraucht. Der Benutzername ist der, den Nextcloud beim App-Passwort anzeigt.

**Google Fotos (Takeout-Export):** Google lässt keine Programme mehr Ihre Alben lesen. Darum liest Fotiqueta Albums einen Export:

1. Unter takeout.google.com nur **Google Fotos** auswählen und den Export anlegen. Google schickt einen Link per E-Mail.
2. Im Programm unter **Verbindungen** bei **Dienst** „Google Fotos (Takeout-Export)“ wählen.
3. Bei **Takeout-Export** den entpackten Ordner (**Ordner …**) oder die ZIP-Datei (**ZIP-Datei …**) angeben. Besteht der Export
   aus mehreren ZIP-Dateien, alle in einen Ordner legen und den Ordner wählen.
4. **Prüfen und speichern** klicken. Der Export wird nur gelesen. In Google ändert sich nichts.

**Je Bilderordner ein Dienst:** Ein Bilderordner gehört zu genau einer Verbindung. Für Google-Alben nehmen Sie also einen
eigenen Ordner.

Klicken Sie im Menü auf einen Abgleich, für den es noch keine passende Verbindung gibt, fragt das Programm, ob Sie sie jetzt
einrichten möchten.

## Fotos → Nextcloud

Legt aus den Album-Tags Alben in Nextcloud an. Die Fotos am PC werden dabei nur gelesen.

1. **Prüfen** klicken. Die Liste zeigt jedes Album mit der Zahl der Fotos.
2. Bei Bedarf Alben abwählen: Ein Klick auf die Zeile genügt.
3. **Übertragen** klicken. Mit **Stoppen** können Sie jederzeit unterbrechen und später weitermachen. Nichts kommt doppelt.

| Spalte | Bedeutung |
|---|---|
| **Fotos** | Fotos am PC mit diesem Album-Tag |
| **schon drin** | Diese Fotos sind schon im Nextcloud-Album. |
| **neu** | Kommen beim Übertragen dazu. |
| **ausgelassen** | Lassen sich nicht übertragen, meist weil sie noch nicht hochgeladen sind. **Ausgelassene ansehen …** nennt den Grund. |

- **Albumname:** Nextcloud kennt keine Unteralben. Aus „Italien › Italien 2024“ wird „Italien 2024“. Gibt es denselben Namen unter
  zwei Oberalben, nimmt das Programm den langen Namen.
- **Tag entfernt:** Nehmen Sie ein Foto in Fotiqueta aus einem Album, bleibt es im Nextcloud-Album. Dort bitte selbst herausnehmen.

## Nextcloud → Fotos

Für Alben, die Sie in Nextcloud oder am Handy angelegt haben: Das Programm schreibt den Tag „Album/Name“ in die Fotos am PC, genau
wie Fotiqueta. Es kommen nur Tags dazu, keine fallen weg, und das Dateidatum bleibt.

![Seite „Nextcloud → Fotos“](../../docs/bilder/seite_nextcloud_fotos.png)

1. **Prüfen** klicken und die Alben auswählen.
2. **In die Fotos schreiben …** klicken. Die Rückfrage nennt die Zahl der Fotos und den Platz für die Sicherung.
3. Danach wird jedes Foto kontrolliert. Der Nextcloud-Client lädt die geänderten Fotos neu hoch.

Schreibt Fotiqueta gerade in die Fotos, wartet das Programm, bis Fotiqueta fertig ist. Umgekehrt genauso.

## Google → Fotos

Übernimmt die Alben aus Ihrem Google-Takeout-Export als Tag „Album/Name“ in die Fotos am PC. Es funktioniert wie „Nextcloud →
Fotos“: erst **Prüfen**, dann Alben auswählen und **In die Fotos schreiben …**. Jedes Foto wird vorher gesichert.

![Seite „Google → Fotos“](../../docs/bilder/seite_google_fotos.png)

- Das Programm findet die Fotos am PC über den Namen, die Größe, den Inhalt oder die Aufnahmezeit. Fotos, die es nicht sicher
  zuordnen kann, zeigt **Ausgelassene ansehen …** mit dem Grund.
- **Nur Alben:** Die Jahresordner im Export („Photos from 2024“) sind keine Alben und werden übergangen.
- In Google ändert sich nichts. Neue Alben bei Google kommen erst mit einem neuen Export dazu.

## Alben umbenennen

Die Seite **Alben** zeigt alle Alben aus den Fotos und aus Nextcloud. Umbenannt wird beides zugleich, damit die Namen zusammenpassen.

![Seite „Alben“](../../docs/bilder/seite_alben.png)

1. **Alben einlesen** klicken, dann das Album in der Liste anklicken.
2. Unten den neuen Namen eingeben und **Umbenennen …** klicken.
3. Die Rückfrage zeigt, was sich ändert.

![Rückfrage vor dem Umbenennen](../../docs/bilder/fenster_umbenennen.png)

Steht das Album in den Ordner-Angaben von Fotiqueta, wird der Name auch dort angepasst. Geändert werden nur Fotos im gewählten
Bilderordner.

## Zusammenarbeit mit Fotiqueta

Beide Programme können sich einen Bilderordner zuspielen:

- **In Fotiqueta öffnen** (blauer Knopf oben rechts): Fotiqueta öffnet den Bilderordner im Tag-Editor. Ist der Ordner dort schon
  offen, liest Fotiqueta ihn neu ein.
- In Fotiqueta öffnet im Fenster „Alben“ der Knopf **Mit Cloud abgleichen …** dieses Programm mit dem Ordner und der gewählten
  Richtung. Gehört der Ordner zu einer Verbindung, wird sie gewählt. Sonst fragt das Programm, ob die Verbindung damit arbeiten soll.

Übergeben wird nur der Ordner, nie Zugangsdaten. Mit Nextcloud und Google spricht nur Fotiqueta Albums.

## Sicherungen und Rückgängig

Vor jeder Änderung an Fotos legt das Programm eine Sicherung an. Ohne Sicherung schreibt es nicht.

![Seite „Sicherungen“](../../docs/bilder/seite_sicherungen.png)

| Element | Wirkung |
|---|---|
| **Rückgängig machen …** | Stellt alle Fotos des Laufs so wieder her, wie sie vorher waren. Nach einem Umbenennen bekommt auch das Album in Nextcloud den alten Namen zurück. Am Ende zeigt ein Fenster, was alles wieder wie vorher ist. |
| **Löschen …** | Legt die Sicherung in den Papierkorb. Die Fotos bleiben, der Lauf lässt sich dann nicht mehr zurücknehmen. |
| **Sicherungsordner** | Ohne eigene Wahl derselbe wie in Fotiqueta. Der Ordner darf nicht im Bilderordner und nicht im Nextcloud-Ordner liegen. Nimmt Fotiqueta einen anderen, steht oben ein gelber Hinweis. |

- Änderungen, die andere Programme seitdem in diese Fotos geschrieben haben, gehen beim Zurücknehmen verloren.
- Ein Umbenennen bitte nur hier zurücknehmen, nicht in Fotiqueta.
- Benutzen beide Programme denselben Sicherungsordner, zeigt Fotiqueta diese Läufe unter „Sicherungen“ als Art
  „Nextcloud-Alben“. Fotiqueta setzt dabei nur die Fotos zurück, nicht die Ordner-Angaben und nicht das Album in Nextcloud.

## Technik & System

![Seite „Technik & System“](../../docs/bilder/seite_technik.png)

Hier stehen die Pfade, die Knöpfe für Desktop-Verknüpfung und Startmenü und die Version.

**Im Menü unter „Import“ zeigen:** Was Sie nie brauchen, etwa „Google → Fotos“, wählen Sie hier ab. Der Eintrag verschwindet
nur aus dem Menü, die Verbindungen bleiben.

**Sprache:** Das Programm gibt es auf Deutsch, Englisch und Spanisch. Beim ersten Start nimmt es die Sprache von Fotiqueta, sonst
die von Windows. Ändern lässt sie sich hier; sie gilt nach einem Neustart. Neue Album-Tags bekommen den Zweig der Sprache
(„Album“, auf Spanisch „Álbum“), wie in Fotiqueta. Erkannt werden beide.

Oben rechts im Programm finden Sie drei Links:

| Link | Wirkung |
|---|---|
| **Anleitung** | Öffnet diese Anleitung, auch mit der Taste F1. |
| **Neuigkeiten** | Öffnet die Release-Notes. |
| **Nach Updates suchen** | Fragt auf GitHub nach der neuesten Version. Das passiert nur auf Klick. Übertragen wird nichts über Ihre Fotos oder Ihre Nextcloud. Das Programm aktualisiert sich nicht selbst. |

## Wenn etwas nicht klappt

| Meldung | Was tun |
|---|---|
| **App-Passwort fehlt** oder Anmeldung abgelehnt | In Nextcloud ein neues App-Passwort erstellen und unter „Verbindungen“ eintragen. |
| **noch nicht in Nextcloud** | Warten, bis der Nextcloud-Client fertig ist, dann noch einmal prüfen. |
| **nur online** | Das Foto liegt nur auf dem Server. Im Explorer mit „Immer auf diesem Gerät behalten“ herunterladen. |
| **nicht im gewählten Ordner** | Als Bilderordner den Ordner wählen, der alle Fotos enthält. |
| **Export nicht lesbar** | Unter „Verbindungen“ prüfen, ob der Takeout-Export noch dort liegt. Eine beschädigte ZIP-Datei bei Google neu herunterladen. |

## Gut zu wissen

- Nach einem großen Nextcloud-Update zuerst mit einem kleinen Album testen. Die Alben-Schnittstelle ist nicht offiziell dokumentiert
  und kann sich ändern.
- Fotos, die andere mit Ihnen teilen, nimmt Nextcloud nicht in Ihre Alben auf.
- **Videos** werden beim Abgleich übergangen. Alben bekommen nur Fotos.
- Eigenständiges Programm, nicht Teil von Fotiqueta und nicht mit der Nextcloud GmbH verbunden. „Nextcloud“ ist eine Marke der
  Nextcloud GmbH.
