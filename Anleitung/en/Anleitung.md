# Fotiqueta Albums – Manual

*Companion to [Fotiqueta](https://github.com/Weberbeis/fotiqueta), also works on its own*

## What the program is for

Fotiqueta writes albums as a tag into the photos, for example **“Album/City trips”**. Nextcloud does not read these tags. This
program syncs both: the tags become albums in your Nextcloud, and albums from Nextcloud come into the photos as tags.
Albums from **Google Photos** come into the photos through a Google Takeout export.

In the menu on the left, **Export** holds “Photos → Nextcloud”, and **Import** holds “Nextcloud → Photos” and
“Google → Photos”.

- **In Nextcloud, photos are only linked.** No copies are made, nothing is uploaded and nothing is deleted.
- **Photos on your PC only change after a confirmation.** Every photo is backed up first.
- **“Check” only reads.** You always see first what would happen.

![Page “Photos → Nextcloud” after checking](../../docs/bilder/seite_fotos_nextcloud_en.png)

## What you need

- Windows 10 or 11
- Nextcloud with the “Photos” app (tested with Nextcloud 34)
- The Nextcloud desktop client on your PC. The picture folder is inside its folder, and the photos are fully uploaded.
- An **app password** just for Fotiqueta Albums. How to create it is explained under “Setting up a connection”.
- For Google Photos instead of Nextcloud: an **export from takeout.google.com**, as an unpacked folder or a ZIP file.

ExifTool is already included with the EXE.

## Start

Unpack the ZIP file into a folder of its own and start **Fotiqueta-Albums.exe**. Please leave the “exiftool” folder next to it.
You create a shortcut on the desktop or in the Start menu under **Technology & system**.

Windows may warn at the first start because the EXE is not signed. Then click “More info” and “Run anyway”.

## Setting up a connection

> **Important:** Never sign in to the program with your normal Nextcloud password – and certainly not with an administrator
> password. Fotiqueta Albums needs its own app password. You can revoke it in Nextcloud at any time, on its own, without
> changing your password.

**First create an app password in Nextcloud:**

1. Open Nextcloud in your browser with the user account that owns the photos. Not with an administrator account.
2. Click your profile picture at the top right, then **Personal settings › Security**.
3. At the bottom, under “Devices & sessions”, enter “Fotiqueta Albums” as the app name and click **Create new app password**.
4. Nextcloud shows the user name and password only once. Keep the window open until both are entered in the program.

**Then in the program:**

1. Open **Connections**. Enter server, user name and app password.
2. Click **Check and save**. Nothing is saved until the sign-in has worked.
3. At the top, choose the folder with your photos under **Picture folder**.

![Page “Connections”](../../docs/bilder/seite_verbindungen_en.png)

| Element | Effect |
|---|---|
| **Remember app password** | Windows stores the app password encrypted, bound to your Windows account. It is not in any file of the program. Without the tick it only applies until you close the program. |
| **Use** | Switches to the selected connection. Each connection has its own picture folder. You can also switch at the top of the window. |
| **Remove …** | Only deletes the details in this program. Albums and photos in Nextcloud stay. |

Your normal Nextcloud password is never needed. The user name is the one Nextcloud shows with the app password.

**Google Photos (Takeout export):** Google no longer lets programs read your albums. So Fotiqueta Albums reads an export:

1. On takeout.google.com select only **Google Photos** and create the export. Google sends a link by e-mail.
2. In the program, open **Connections** and choose “Google Photos (Takeout export)” as the **Service**.
3. Under **Takeout export**, enter the unpacked folder (**Folder …**) or the ZIP file (**ZIP file …**). If the export consists
   of several ZIP files, put them all into one folder and choose the folder.
4. Click **Check and save**. The export is only read. Nothing changes in Google.

**One service per picture folder:** a picture folder belongs to exactly one connection. For Google albums, use a folder of
its own.

If you click a sync entry in the menu for which there is no matching connection yet, the program asks whether you want to set
it up now.

## Photos → Nextcloud

Creates albums in Nextcloud from the album tags. The photos on your PC are only read.

1. Click **Check**. The list shows every album with the number of photos.
2. Deselect albums if needed: one click on the row is enough.
3. Click **Transfer**. With **Stop** you can interrupt at any time and continue later. Nothing is added twice.

| Column | Meaning |
|---|---|
| **Photos** | Photos on the PC with this album tag |
| **already in** | These photos are already in the Nextcloud album. |
| **new** | Are added when transferring. |
| **skipped** | Cannot be transferred, usually because they are not uploaded yet. **Show skipped …** gives the reason. |

- **Album name:** Nextcloud has no sub-albums. “Italy › Italy 2024” becomes “Italy 2024”. If the same name exists under two parent
  albums, the program uses the long name.
- **Tag removed:** If you take a photo out of an album in Fotiqueta, it stays in the Nextcloud album. Please remove it there yourself.

## Nextcloud → Photos

For albums you created in Nextcloud or on your phone: the program writes the tag “Album/Name” into the photos on your PC, just like
Fotiqueta. Tags are only added, none are removed, and the file date stays the same.

![Page “Nextcloud → Photos”](../../docs/bilder/seite_nextcloud_fotos_en.png)

1. Click **Check** and select the albums.
2. Click **Write into photos …**. The confirmation shows the number of photos and the space for the backup.
3. Afterwards every photo is verified. The Nextcloud client uploads the changed photos again.

If Fotiqueta is writing to the photos, the program waits until Fotiqueta has finished. The same applies the other way round.

## Google → Photos

Takes the albums from your Google Takeout export into the photos on your PC as the tag “Album/Name”. It works like “Nextcloud →
Photos”: first **Check**, then select albums and **Write into photos …**. Every photo is backed up first.

![Page “Google → Photos”](../../docs/bilder/seite_google_fotos_en.png)

- The program finds the photos on your PC by name, size, content or capture time. Photos it cannot match with certainty are
  listed under **Show skipped …** with the reason.
- **Albums only:** the year folders in the export (“Photos from 2024”) are not albums and are skipped.
- Nothing changes in Google. New albums at Google only arrive with a new export.

## Renaming albums

The **Albums** page shows all albums from the photos and from Nextcloud. Both are renamed together so that the names match.

![Page “Albums”](../../docs/bilder/seite_alben_en.png)

1. Click **Read albums**, then click the album in the list.
2. Enter the new name below and click **Rename …**.
3. The confirmation shows what changes.

![Confirmation before renaming](../../docs/bilder/fenster_umbenennen_en.png)

If the album is in Fotiqueta's folder details, the name is changed there as well. Only photos in the chosen picture folder are changed.

## Working with Fotiqueta

The two programs can pass a picture folder to each other:

- **Open in Fotiqueta** (blue button at the top right): Fotiqueta opens the picture folder in the tag editor. If the folder is
  already open there, Fotiqueta reads it again.
- In Fotiqueta, the **Sync with cloud …** button in the “Albums” window opens this program with the folder and the chosen
  direction. If the folder belongs to a connection, that connection is selected. Otherwise the program asks whether the
  connection should work with it.

Only the folder is passed on, never credentials. Only Fotiqueta Albums talks to Nextcloud and Google.

## Backups and undo

Before every change to photos the program makes a backup. Without a backup it does not write.

![Page “Backups”](../../docs/bilder/seite_sicherungen_en.png)

| Element | Effect |
|---|---|
| **Undo …** | Restores all photos of the run as they were before. After a renaming, the album in Nextcloud also gets its old name back. At the end, a window shows everything that is as it was before. |
| **Delete …** | Moves the backup to the Recycle Bin. The photos stay; the run can then no longer be undone. |
| **Backup folder** | Unless you choose one, the same as in Fotiqueta. The folder must not be inside the picture folder or inside the Nextcloud folder. If Fotiqueta uses a different one, a yellow note appears at the top. |

- Changes that other programs have written into these photos since then are lost when undoing.
- Please undo a renaming only here, not in Fotiqueta.
- If both programs use the same backup folder, Fotiqueta shows these runs under “Backups” as kind “Nextcloud-Alben”.
  Fotiqueta then only resets the photos, not the folder details and not the album in Nextcloud.

## Technology & system

![Page “Technology & system”](../../docs/bilder/seite_technik_en.png)

Here you find the paths, the buttons for the desktop shortcut and the Start menu, and the version.

**Show in the menu under “Import”:** uncheck what you never need, for example “Google → Photos”. The entry only disappears from
the menu; the connections stay.

**Language:** The program is available in German, English and Spanish. At the first start it uses Fotiqueta's language, otherwise
the Windows language. You can change it here; it takes effect after a restart. New album tags get the branch of the language
(“Album”, in Spanish “Álbum”), as in Fotiqueta. Both are recognised.

At the top right of the program there are three links:

| Link | Effect |
|---|---|
| **Manual** | Opens this manual, also with the F1 key. |
| **What's new** | Opens the release notes. |
| **Check for updates** | Asks GitHub for the latest version. This only happens when clicked. Nothing about your photos or your Nextcloud is sent. The program does not update itself. |

## When something does not work

| Message | What to do |
|---|---|
| **app password missing** or sign-in refused | Create a new app password in Nextcloud and enter it under “Connections”. |
| **not in Nextcloud yet** | Wait until the Nextcloud client is done, then check again. |
| **online only** | The photo is only on the server. Download it in Explorer with “Always keep on this device”. |
| **not in the chosen folder** | Choose the folder that contains all photos as the picture folder. |
| **export cannot be read** | Check under “Connections” that the Takeout export is still there. Download a damaged ZIP file from Google again. |

## Good to know

- After a major Nextcloud update, test with a small album first. The albums interface is not officially documented and may change.
- Nextcloud does not add photos that others share with you to your albums.
- **Videos** are skipped when syncing. Albums only get photos.
- Independent program, not part of Fotiqueta and not affiliated with Nextcloud GmbH. “Nextcloud” is a trademark of
  Nextcloud GmbH.
