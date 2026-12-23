# Fotiqueta Albums – Setting up a connection

*Part 02 of the manual · back to the [overview](00_Uebersicht.md)*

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

Only **Nextcloud** needs a connection. Google exports and album ZIPs are chosen directly in the import assistant.

**One connection per picture folder:** a picture folder belongs to exactly one connection.

---

Continue with: [Import assistant](03_Import-Assistent.md)
