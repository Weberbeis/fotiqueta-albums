**English** · [Deutsch](README.de.md) · [Español](README.es.md)

# Fotiqueta Albums

Brings your albums from Nextcloud, Google Photos, OneDrive, iCloud and other services into the photos as album tags – so they belong to you – and creates them in Nextcloud if you like. A companion to
[Fotiqueta](https://github.com/Weberbeis/fotiqueta) that also works on its own. Available in English, German and Spanish.

> Independent program, not part of Fotiqueta and not affiliated with Nextcloud GmbH. "Nextcloud" is a trademark of Nextcloud GmbH.

**[Manual](Anleitung/en/00_Uebersicht.md)** · [What's new](Anleitung/en/Release_Notes.md) · [Download](https://github.com/Weberbeis/fotiqueta-albums/releases)

![Import assistant](docs/bilder/import_quelle_en.png)

## Features

- **Import assistant:** albums from Nextcloud, a Google Takeout export or album ZIPs (e.g. downloaded from OneDrive or iCloud, or
  packed yourself) go into the photos as album tags such as `Album/City trips`. Missing photos are unpacked into a folder of your
  choice. Photos renamed by Fotiqueta are found too.
- **Export assistant:** creates Nextcloud albums from the album tags. Photos are only linked, not copied, and stay unchanged on
  your PC.
- **Together with Fotiqueta:** the two programs pass a picture folder to each other. Credentials stay in Fotiqueta Albums.
- **Albums:** list and rename albums, in Nextcloud and in the photos at the same time.
- **Backups:** photos are backed up before every change. Each run can be undone.
- **Several connections**, each with its own picture folder. You sign in via the browser – with your password manager and
  two-step sign-in – or with an app password.
- **Three languages** like Fotiqueta: English, German, Spanish.

## Requirements

- Windows 10 or 11; Python 3.14 to run from source
- [ExifTool](https://exiftool.org)
- Only for syncing with Nextcloud: Nextcloud with the Photos app (tested with version 34); the picture folder is inside the
  folder of the Nextcloud desktop client, and the photos are uploaded. Google exports and album ZIPs need no service.

## Getting started

1. Run `Nextcloud_Alben_starten.bat`, or build an EXE with `EXE_erstellen.bat`.
2. Choose the picture folder at the top. For Google exports and album ZIPs you can start right away in the **import assistant**.
3. For Nextcloud, enter the server address under *Connections* and click **Sign in via browser …**: Nextcloud gives the program an
   app password of its own, and your password manager fills in in the browser. Or create an app password yourself under *Personal
   settings › Security* and enter it. Never enter your normal password or an administrator password in the program.

## Security

- No automatic contact with other servers. Only "Check for updates" asks GitHub for the latest version when clicked.
- `https` only. Nothing is deleted on or uploaded to the server.
- The app password is never stored in a file of this program. On request, Windows remembers it in encrypted form.
- With “Sign in via browser” the program never sees your Nextcloud password: Nextcloud creates an app password of its own,
  which you can revoke there at any time. Only the address of the server you entered is opened and queried; the name of
  your PC is sent as the name of the entry.
- Nextcloud's album interface is not officially documented and may change with an update.

## License

[MIT](LICENSE)
