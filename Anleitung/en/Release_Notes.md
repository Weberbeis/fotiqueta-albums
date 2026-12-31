# Fotiqueta Albums – Release notes

## Version 27.01.01

### The most important points

- **Recycle bin inside the picture folder:** if the picture folder is a whole drive or a digiKam collection, deleted photos in the
  recycle bin are now left out. Before, they appeared in the plan and could get album tags. Hidden folders and system folders
  are skipped, too, as in Fotiqueta.
- **Accented letters in old photo descriptions:** some older programs wrote the description and place into the photos without
  stating the character set. Accented letters in them are now kept when an album tag is added. Before, they could become
  unreadable. The unchanged photo is in the backup in any case.

### Also

- **Locked photos during import:** if photos cannot be read at the moment because another program is using them, the plan
  carries on. Before, it stopped.
- **Long paths:** the import assistant now also recognises photos whose path is longer than 260 characters. Before, they counted
  as missing and could be unpacked a second time. The same goes for Google exports and album folders that lie that deep. When
  you rename an album, Fotiqueta's folder details are now found in such deep folders, too.
- **Header in small windows:** “Manual”, “What's new”, “Check for updates” and **Open in Fotiqueta** can always be seen in full.
  When space is tight, the fields for the picture folder and the connection give way.
- **Never writing at the same time as Fotiqueta:** if Windows cannot tell whether Fotiqueta is writing to the photos, the
  program changes nothing and tells you so. Before, in rare cases it wrote anyway.
- **Other cases during import:** a ZIP file that cannot be opened no longer holds up the plan. If a drive is not connected for a
  while, the program still remembers which photos on it have already been matched. An album such as “... by the sea” goes into
  the folder “_... by the sea”, because folders starting with a dot count as hidden.
- **Renaming with a poor connection:** if the connection fails right after Nextcloud has renamed the album, the photos now get
  the new name, too. Before, they kept the old one.
- **Nextcloud address with accented letters:** accented letters in the address are now rewritten the way the browser does it.
  Before, signing in via the browser was refused with such an address.

## Version 26.12.27

### The most important points

- **Sign in via the browser:** under “Connections” the address of your Nextcloud is now enough. You sign in in the browser –
  where your password manager fills in and two-step sign-in works, too – and Nextcloud gives the program an app password of
  its own. The program never sees your Nextcloud password. The previous way with an app password you create yourself remains.
- **Backup folder and picture folder kept apart:** if the two lie inside one another, the program now refuses – when you
  choose the folders, for a folder sent by Fotiqueta, before every plan and before writing. Before, backup copies could be
  treated like photos and get album tags themselves. In that case choose a different backup folder under “Backups”.

### Also

- **Account already has a connection:** after signing in via the browser, the existing connection gets the new app password;
  no second one is created.
- **Backup:** backup copies and restored photos are written firmly to the disk before they are put in place – this protects
  against a power failure. A run can now also be undone completely if a backup that was no longer needed could not be
  struck from the record, for example when the disk was full.
- **Answers from Nextcloud:** the program reads at most 64 MB per answer and no answers with their own character definitions
  (DTD). Nothing changes for your albums.
- **“Connections” page:** the introductory sentence can be read in full. In small windows the message and the buttons stay
  visible; the list of connections then shows fewer rows.
- **Sign-in refused:** the message now also names the way via the browser.
- **New symbols:** the import shows an arrow going into a house – it brings your albums home. The export shows an arrow
  going into the cloud, “Connections” a plug.
- **Renaming albums:** if Fotiqueta is writing to the photos, the program now waits before the first change. Clicking “Stop”
  while it waits leaves everything as it was; before, the album in Nextcloud could already be renamed while the photos were
  not yet.
- **Album ZIPs with a password:** photos from ZIP files with a password, or packed with a method the program cannot unpack,
  are skipped; the plan names the file and the number. For a damaged ZIP file the reason is given per photo under “Show
  skipped”. Before, only “Program error” appeared.
- **Album ZIPs from a Mac:** umlauts and accents in the photo names are now correct.
- **Unpacking:** if another file now lies at the planned place, it gets no album tag. A new plan picks a free name.
- **“Continue” after “Stop”:** in the last step of the assistants the “Continue” button carries on with the same plan. The
  message now also names photos that have already been unpacked.
- **Undo:** while the program waits for Fotiqueta there is now a “Stop” button; nothing has been changed at that point. A
  renamed album can also be undone while a connection to Google is selected.
- **Google export in the picture folder:** if the unpacked export is inside the picture folder, the program now refuses it.
  Otherwise the photos would be compared with themselves.
- **Full Temp folder:** creating the plan now stops with a message. Before, a photo could be skipped and later unpacked twice.
- **Long paths:** photos in folders with more than 260 characters in the path are now found.
- **Small things:** a folder sent by Fotiqueta waits while a confirmation is open. “Show skipped” also lists photos that
  were unpacked to another drive.
- **Manual:** the parts “Setting up a connection” and “Help” describe signing in via the browser. The parts “Import
  assistant”, “Google Photos”, “Your own albums”, “Export assistant”, “Renaming albums”, “Working with Fotiqueta”,
  “Backups” and “Help” name the new rules and messages.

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
