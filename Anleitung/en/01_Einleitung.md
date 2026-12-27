# Fotiqueta Albums – Introduction

*Part 01 of the manual · back to the [overview](00_Uebersicht.md)*

## What the program is for

Fotiqueta writes albums as a tag into the photos, for example **“Album/City trips”**. That way the albums belong to you: they are
inside every file and travel with every copy – to a backup drive, a new PC or another service. Most people, however, already
have their albums in a service: Nextcloud, Google Photos, OneDrive or iCloud. This program brings them from there into the
photos and, if you like, back into Nextcloud.

The menu on the left has two assistants:

- **Import assistant:** albums from Nextcloud, a Google Photos export or downloaded album ZIPs (OneDrive, iCloud, packed
  yourself …) go into your photos as album tags. Usually the first step.
- **Export assistant:** albums are created in Nextcloud from the album tags of your photos.

Both guide you through five steps: on the left the **Steps** checklist, on the right only the current step.

- **Before writing you always see the plan.** “Create plan” only reads.
- **Photos on your PC only change after a confirmation.** Every photo is backed up first.
- **Nothing is deleted in any service.** In Nextcloud, photos are only linked; Google, OneDrive and iCloud are only read.

![Import assistant, step 1](../../docs/bilder/import_quelle_en.png)

## What you need

- Windows 10 or 11
- Your **picture folder** on the PC (chosen at the top of the program) – the folder Fotiqueta works with too
- Depending on the source:
  - **Nextcloud** with the “Photos” app (tested with Nextcloud 34) and the Nextcloud desktop client. You sign in via the
    browser or with an **app password** (see [Setting up a connection](02_Verbindung.md))
  - **Google Photos:** an export from takeout.google.com (see [Source Google Photos](05_Google_Fotos.md))
  - **OneDrive, iCloud and others:** the albums downloaded as ZIP files (see [OneDrive](06_OneDrive.md),
    [iCloud](07_iCloud.md) and [Your own albums](08_Eigene_Alben.md))

ExifTool is already included with the EXE.

## Start

Unpack the ZIP file into a folder of its own and start **Fotiqueta-Albums.exe**. Please leave the “exiftool” folder next to it.
You create a shortcut on the desktop or in the Start menu under **Technology & system**.

Windows may warn at the first start because the EXE is not signed. Then click “More info” and “Run anyway”.

---

Continue with: [Setting up a connection](02_Verbindung.md)
