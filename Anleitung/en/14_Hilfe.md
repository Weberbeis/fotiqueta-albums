# Fotiqueta Albums – Help

*Part 14 of the manual · back to the [overview](00_Uebersicht.md)*

## When something does not work

| Message | What to do |
|---|---|
| **app password missing** or sign-in refused | Click **Sign in via browser …** under “Connections” – or create a new app password in Nextcloud and enter it there. |
| **This Nextcloud does not offer signing in via the browser** | Check that “Server” holds the address of your Nextcloud. Otherwise create the app password yourself, see [Setting up a connection](02_Verbindung.md). |
| **For signing in, Nextcloud names a different address** | The Nextcloud is set up for a different address from the one entered. Enter the address your browser shows for Nextcloud – or create the app password yourself. |
| **Signing in via the browser was not confirmed within 20 minutes** | Close the sign-in page in the browser and click **Sign in via browser …** again. After signing in, grant access in the browser. |
| **not in Nextcloud yet** | Wait until the Nextcloud client is done, then check again. |
| **online only** | The photo is only on the server. Download it in Explorer with “Always keep on this device”. |
| **not in the chosen folder** | Choose the folder that contains all photos as the picture folder. |
| **export cannot be read** / **ZIP file not readable** | Check that the file is still there. Download a damaged ZIP file again. |
| **is protected by a password** | The photos of this ZIP file were skipped. Pack the photos again without a password and create the plan again. |
| **packed with a method the program cannot unpack** | Pack the photos again as a ZIP file (in Explorer: right-click › **Compress to** › **ZIP file**) and create the plan again. |
| **could not be unpacked** | The ZIP file is damaged or could not be read. Download it again and create the plan again. |
| **another file now lies at the planned place** | Create the plan again. The photo then gets a free name; the other file stays unchanged. |
| **Skipped because the album name is missing** | Rename the ZIP file to the album's name (“Seaside holiday.zip”). |
| **same capture time, but not certainly the same image** | The PC has a photo with the same capture time, but the image cannot be matched with certainty. Set the album tag for this photo by hand in Fotiqueta. |
| **File type HEIC gets no album tag** | Only JPG, PNG and WebP are tagged. iPhone originals in HEIC format stay in the ZIP; when downloading, icloud.com also offers a compatible JPG version besides the original. |
| **Not enough space to unpack** | Under “Missing photos to:” choose a folder on a drive with more space, or free up space. |
| **The picture folder and the backup folder lie inside one another** | Under “Backups” choose a backup folder that is not inside the picture folder and does not contain it. Otherwise the backup copies would be treated like photos. |
| **The unpacked Google export is inside the picture folder** | Move the export to a separate folder, e.g. “Downloads”, and choose it there again. |
| **The folder for temporary files (Temp) cannot be written to** | Free up space on the Windows drive, then create the plan again. |
| **Windows cannot tell at the moment whether Fotiqueta is writing to the photos** | Close both programs, start them again and retry. |
| **Stopped before anything was changed** | While renaming, the program was waiting for Fotiqueta. Wait until Fotiqueta has finished writing, then rename again. |
| **must not be inside the picture folder** | Do not put album ZIPs into the picture folder – they are best left in “Downloads”. |

## Good to know

- After a major Nextcloud update, test with a small album first. The albums interface is not officially documented and may change.
- Every sign-in via the browser creates an entry “Fotiqueta Albums” with the name of your PC in Nextcloud under **Personal
  settings › Security**. Remove entries you no longer need there – the program deletes nothing in Nextcloud.
- Nextcloud does not add photos that others share with you to your albums.
- **Videos** are skipped when syncing. Albums only get photos.
- The manual and the program's pages name other providers' services only to show where albums can come from.
- Independent program, not part of Fotiqueta and not affiliated with Nextcloud GmbH. “Nextcloud” is a trademark of
  Nextcloud GmbH.
