# Fotiqueta Albums – Release notes

## Version 26.12.23

### The most important points

- **Import assistant and export assistant:** instead of one menu entry per service, two assistants now lead you step by step:
  choose the source, create the plan, choose albums, write, done. The left side always shows where you are. The import
  assistant is the start page.
- **Albums from OneDrive, iCloud and any other service:** download an album as a ZIP file and give the file the name of the
  album – the program writes the album tag into your photos. Under “Your own albums” you can also put albums together
  yourself as a ZIP file or folder. No connection is needed for this.
- **Missing photos come along:** photos from the ZIP that are not yet in your picture folder are unpacked into a folder of your
  choice, one subfolder per album, and get the album tag there. Photos you already have only get the tag – no duplicates.
- **Instructions for every source:** step 1 shows what to do for Nextcloud, Google Photos, OneDrive, iCloud and your own
  albums, and opens the provider's page in the browser if you wish. The manual now consists of separate parts with an
  overview; each source has a part of its own.

### Also

- **Photos renamed by Fotiqueta** are recognised by capture time, camera and image content. If a photo is not certainly the
  same, it is neither tagged nor unpacked but listed in the plan.
- **Google export without a connection:** you choose the export from takeout.google.com directly in the import assistant.
- **Single ZIP files:** if you choose single ZIP files, you have already chosen the albums – the step “Choose albums” is skipped.
- **Before unpacking,** the program checks whether there is enough space. Unpacked photos keep the file date from the ZIP.
- **HEIC and other file types** that cannot get an album tag are named in the plan.
- **Connections:** only Nextcloud can be set up anew. Google connections saved earlier are kept.
- **Picture folder:** it is remembered even without a connection.
- **Header and menu:** “Albums” stands below “Fotiqueta” with the photo cards from the logo. Without a connection the menu no
  longer shows a “!”, and instead of a hint window, step 1 offers the setup.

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
