# Fotiqueta Albums – Import assistant

*Part 03 of the manual · back to the [overview](00_Uebersicht.md)*

Brings albums into the photos on your PC as the tag “Album/Name”, just like Fotiqueta. Tags are only added, none are removed, and
the file date stays the same.

| Step | What happens |
|---|---|
| **1 Choose source** | Where the albums come from: **Nextcloud** (saved connection), **Google Photos** (Takeout export), **OneDrive**, **iCloud** or **Your own albums** (ZIP files or folders). After choosing, it shows how to get the albums; below it you choose the file. |
| **2 Create plan** | Reads the albums and looks for the matching photos in the picture folder. Nothing changes. |
| **3 Select albums** | Tick or untick. Grey = nothing to do, yellow = photos missing (**Show skipped …** gives the reason). |
| **4 Write album tags** | **Write into photos …** – after the confirmation every photo is backed up, gets the tag and is verified. |
| **5 Done** | The result. **Undo …** leads to the backups, **New run** starts again. |

![Import assistant, step 3](../../docs/bilder/import_auswahl_en.png)

With **Back** or a click in the steps list you can go back at any time. If you change the source, the plan no longer applies and
is created again. If Fotiqueta is writing to the photos, the program waits until Fotiqueta has finished.

Each source has a part of its own with all steps:

- [Source Nextcloud](04_Nextcloud.md) – Bring albums from Nextcloud or your phone into the photos.
- [Source Google Photos](05_Google_Fotos.md) – Request an export from Google (Takeout), download it and read it in.
- [Source OneDrive](06_OneDrive.md) – Download an album as ZIP, rename it and read it in.
- [Source iCloud](07_iCloud.md) – Select an album on icloud.com, download, rename and read it in.
- [Source Your own albums](08_Eigene_Alben.md) – Put albums together yourself as ZIP or folder – for any other service.

## What happens to the photos from the ZIP

This applies to OneDrive, iCloud and your own albums:

- **Photos already in the picture folder** only get the album tag – no duplicates.
- **Photos still missing** are unpacked, when writing, into the folder under **Missing photos to:**, one subfolder per album,
  and get the album tag there. Suggestion: “Album import” in the picture folder; another folder or drive is possible. Unpacked
  photos keep the file date from the ZIP. Before starting, the program checks whether there is enough space.
- **The ZIP file is only read** and may stay in “Downloads”. Afterwards you can delete it.
- You can click **Stop** at any time. In the last step **Continue** carries on with the same plan.
- **ZIP files with a password** cannot be read by the program. Such photos are skipped, and the plan names the file. In
  that case pack the photos again without a password.
- **Fotiqueta does not need the ZIP:** it reads the albums from the tags in the photos. To Fotiqueta the unpacked photos are
  new photos that you can rename there as usual and sort with “Build folder structure” – the album tag travels along.

## How the program finds your photos

A photo from a source counts as the same as one in the picture folder if

1. the bytes are the same (exactly the same file), or
2. name and size are the same, or
3. – for album ZIPs – **capture time and camera model** are the same. This is needed when Fotiqueta has renamed the photo and
   written tags into it: “IMG_2186.JPG” became “IMG_20261104_114245.jpg”; name and bytes no longer match, capture time and
   camera do. Only photos whose name contains this time are read for this – which is fast. For Google, the capture time from
   the export is used accordingly.

If more than one photo fits (burst shots within the same second), the program compares the image content. If it stays
unclear, it does not decide: the photo is reported as skipped and is not unpacked either – better one too few than a wrong one
or a duplicate. The same photo twice in a ZIP (iCloud: “IMG_2186-1.JPG”) counts once. **Videos** are skipped.

---

Continue with: [Source Nextcloud](04_Nextcloud.md)
