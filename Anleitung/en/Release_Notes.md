# Fotiqueta Albums – Release notes

## Version 26.12.22

### The most important points

- **Google → Photos:** albums from Google Photos come into your photos as album tags. Google no longer lets programs read
  albums, so Fotiqueta Albums reads an export from takeout.google.com, as a folder or a ZIP file. Nothing changes in Google.
- **Together with Fotiqueta:** “Open in Fotiqueta” (top right) opens the picture folder in Fotiqueta's tag editor. In Fotiqueta,
  “Sync with cloud …” in the “Albums” window opens this program with the folder. Only the folder is passed on, never
  credentials. This needs Fotiqueta version 26.12.22, released at the same time.
- **No writing at the same time:** if Fotiqueta is writing tags to the photos, this program waits, and the other way round.

### Also

- **Menu:** the left side now shows **Export** (“Photos → Nextcloud”) and **Import** (“Nextcloud → Photos”, “Google → Photos”).
- **Hide import entries:** uncheck what you never need under “Technology & system”.
- **Hint without a connection:** if a sync has no matching connection yet, the program asks whether you want to set it up.
- **One service per picture folder:** a picture folder belongs to exactly one connection.
- **Videos** are skipped when syncing. Albums only get photos.
- **Disabled buttons** are grey instead of light blue, as in Fotiqueta.

## Version 26.12.18 (first release)

### The most important points

- **Photos → Nextcloud:** the album tags of your photos become albums in Nextcloud. The photos are only linked there, not copied,
  and stay unchanged on your PC.
- **Nextcloud → Photos:** albums you created in Nextcloud or on your phone come into the photos as album tags, just as
  Fotiqueta writes them.
- **Rename albums:** a new name applies in Nextcloud, in the photos and in Fotiqueta's folder details at the same time.
- **Backups:** every photo is backed up before each change. Every run can be undone, a renaming also in Nextcloud. At the end, a window shows what is as it was before.

### Also

- **Several connections:** each Nextcloud gets its own picture folder. You switch at the top of the window.
- **App password:** on request Windows remembers it, encrypted. It is not in any file of the program.
- **Check first:** “Check” shows before every transfer what would happen. This only reads.
- **Stop and continue:** a transfer can be stopped at any time. Next time nothing is added twice.
- **Shortcuts:** desktop and Start menu at the click of a button under “Technology & system”.
- **Help in the program:** Manual, What's new and “Check for updates” are at the top right.
- **One window:** the program runs only once. Starting it again brings the open window to the front.
- **Shared backups:** unless you choose one, the program uses Fotiqueta's backup folder. So each program sees the runs of
  the other.
- **Three languages:** German, English and Spanish as in Fotiqueta. At the first start Fotiqueta's language applies, otherwise
  the Windows language.

### Known limits

- **Nextcloud version:** tested with Nextcloud 34. The albums interface is not officially documented and may change with an
  update.
- **Tag removed:** if a photo loses its album tag, it stays in the Nextcloud album.
- **First start:** the EXE is not signed. Windows may warn at the first start.
