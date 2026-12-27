# Fotiqueta Albums – Backups and undo

*Part 12 of the manual · back to the [overview](00_Uebersicht.md)*

Before every change to photos the program makes a backup. Without a backup it does not write.

![Page “Backups”](../../docs/bilder/seite_sicherungen_en.png)

| Element | Effect |
|---|---|
| **Undo …** | Restores all photos of the run as they were before. After a renaming, the album in Nextcloud also gets its old name back. At the end, a window shows everything that is as it was before. |
| **Delete …** | Moves the backup to the Recycle Bin. The photos stay; the run can then no longer be undone. |
| **Backup folder** | Unless you choose one, the same as in Fotiqueta. The backup folder and the picture folder must not lie inside one another – the backup copies would otherwise be treated like photos – and the backup folder must not be inside the Nextcloud folder. If Fotiqueta uses a different one, a yellow note appears at the top. |

- Changes that other programs have written into these photos since then are lost when undoing.
- Please undo a renaming only here, not in Fotiqueta.
- If both programs use the same backup folder, Fotiqueta shows these runs under “Backups” as kind “Nextcloud-Alben”.
  Fotiqueta then only resets the photos, not the folder details and not the album in Nextcloud.

If Fotiqueta is writing to the photos, the program waits before undoing. **Stop** ends the wait; nothing has been changed then.

---

Continue with: [Technology & system](13_Technik.md)
