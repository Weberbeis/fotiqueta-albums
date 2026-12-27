# Fotiqueta Albums – Verbindung einrichten

*Teil 02 der Anleitung · zurück zur [Übersicht](00_Uebersicht.md)*

> **Wichtig:** Tragen Sie im Programm nie Ihr normales Nextcloud-Passwort ein – und schon gar nicht ein
> Administrator-Kennwort. Fotiqueta Albums arbeitet mit einem eigenen App-Passwort. Das können Sie in Nextcloud jederzeit
> einzeln widerrufen, ohne Ihr Passwort zu ändern.

**Am einfachsten: im Browser anmelden**

1. **Verbindungen** öffnen und bei **Server** die Adresse Ihrer Nextcloud eintragen.
2. **Im Browser anmelden …** klicken. Ihr Browser öffnet die Anmeldeseite Ihrer Nextcloud.
3. Dort wie gewohnt anmelden und den Zugriff erlauben. Ihr Passwortmanager füllt im Browser aus, und auch eine Anmeldung in
   zwei Schritten funktioniert. Nicht mit einem Administrator-Konto anmelden, sondern mit dem Konto, dem die Fotos gehören.
4. Zurück im Programm sind Benutzername und App-Passwort eingetragen. Die Verbindung wird geprüft und gespeichert.
5. Oben bei **Bilderordner** den Ordner mit Ihren Fotos wählen.

Nextcloud legt dabei selbst ein App-Passwort für das Programm an. Sie finden es in Nextcloud unter **Persönliche
Einstellungen › Sicherheit** als „Fotiqueta Albums“ mit dem Namen Ihres PCs. Ihr Nextcloud-Passwort sieht das Programm nie.
Setzen Sie vorher das Häkchen bei **App-Passwort merken** – sonst ist beim nächsten Start eine neue Anmeldung im Browser
nötig. Gibt es für das Konto schon eine Verbindung, bekommt sie das neue App-Passwort.

Das Programm wartet höchstens 20 Minuten auf Ihre Bestätigung; mit **Stoppen** brechen Sie ab. Schließen Sie danach die
Anmeldeseite im Browser: Wer dort später noch den Zugriff erlaubt, erzeugt in Nextcloud ein App-Passwort, das niemand benutzt.

**Oder: das App-Passwort selbst erstellen**

1. Nextcloud im Browser mit dem Benutzerkonto öffnen, dem die Fotos gehören. Nicht mit einem Administrator-Konto.
2. Rechts oben auf Ihr Profilbild klicken, dann **Persönliche Einstellungen › Sicherheit**.
3. Ganz unten bei „Geräte & Sitzungen“ als App-Namen „Fotiqueta Albums“ eintragen und **Neues App-Passwort erstellen**
   klicken.
4. Nextcloud zeigt Benutzername und Passwort nur einmal an. Lassen Sie das Fenster offen, bis beides im Programm eingetragen ist.

Dann im Programm:

1. **Verbindungen** öffnen. Server, Benutzername und App-Passwort eintragen.
2. **Prüfen und speichern** klicken. Gespeichert wird erst, wenn die Anmeldung geklappt hat.
3. Oben bei **Bilderordner** den Ordner mit Ihren Fotos wählen.

![Seite „Verbindungen“](../../docs/bilder/seite_verbindungen.png)

| Element | Wirkung |
|---|---|
| **Im Browser anmelden …** | Öffnet die Anmeldeseite Ihrer Nextcloud im Browser und trägt danach Benutzername und App-Passwort ein. Geöffnet wird nur die Adresse des eingetragenen Servers. |
| **App-Passwort merken** | Windows speichert das App-Passwort verschlüsselt, gebunden an Ihr Windows-Konto. Es steht in keiner Datei des Programms. Ohne Häkchen gilt es nur, bis Sie das Programm schließen. |
| **Verwenden** | Wechselt zur markierten Verbindung. Jede Verbindung hat ihren eigenen Bilderordner. Wechseln geht auch oben im Kopf. |
| **Entfernen …** | Löscht nur die Angaben in diesem Programm. Alben und Fotos in Nextcloud bleiben. |

Ihr normales Nextcloud-Passwort wird im Programm nie gebraucht. Der Benutzername ist der, den Nextcloud beim App-Passwort
anzeigt. Nach der Anmeldung im Browser trägt das Programm ihn selbst ein; er kann auch eine Kennung aus Buchstaben und Ziffern
sein – das ist richtig so.

Eine Verbindung brauchen nur **Nextcloud**-Abgleiche. Google-Exporte und Album-ZIPs wählen Sie direkt im Import-Assistenten.

**Je Bilderordner eine Verbindung:** Ein Bilderordner gehört zu genau einer Verbindung.

---

Weiter mit: [Import-Assistent](03_Import-Assistent.md)
