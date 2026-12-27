# Fotiqueta Albums – Setting up a connection

*Part 02 of the manual · back to the [overview](00_Uebersicht.md)*

> **Important:** Never enter your normal Nextcloud password in the program – and certainly not an administrator password.
> Fotiqueta Albums works with an app password of its own. You can revoke it in Nextcloud at any time, on its own, without
> changing your password.

**The easiest way: sign in via the browser**

1. Open **Connections** and enter the address of your Nextcloud under **Server**.
2. Click **Sign in via browser …**. Your browser opens the sign-in page of your Nextcloud.
3. Sign in there as usual and grant access. Your password manager fills in in the browser, and two-step sign-in works, too.
   Do not sign in with an administrator account, but with the account that owns the photos.
4. Back in the program, user name and app password are filled in. The connection is checked and saved.
5. At the top, choose the folder with your photos under **Picture folder**.

Nextcloud itself creates an app password for the program. You find it in Nextcloud under **Personal settings › Security** as
“Fotiqueta Albums” with the name of your PC. The program never sees your Nextcloud password. Tick **Remember app
password** beforehand – otherwise you need to sign in via the browser again at the next start. If the account already has a
connection, that connection gets the new app password.

The program waits 20 minutes at most for your confirmation; **Stop** cancels. Close the sign-in page in the browser
afterwards: granting access there later would create an app password in Nextcloud that nobody uses.

**Or: create the app password yourself**

1. Open Nextcloud in your browser with the user account that owns the photos. Not with an administrator account.
2. Click your profile picture at the top right, then **Personal settings › Security**.
3. At the bottom, under “Devices & sessions”, enter “Fotiqueta Albums” as the app name and click **Create new app password**.
4. Nextcloud shows the user name and password only once. Keep the window open until both are entered in the program.

Then in the program:

1. Open **Connections**. Enter server, user name and app password.
2. Click **Check and save**. Nothing is saved until the sign-in has worked.
3. At the top, choose the folder with your photos under **Picture folder**.

![Page “Connections”](../../docs/bilder/seite_verbindungen_en.png)

| Element | Effect |
|---|---|
| **Sign in via browser …** | Opens the sign-in page of your Nextcloud in the browser and then fills in user name and app password. Only the address of the server you entered is opened. |
| **Remember app password** | Windows stores the app password encrypted, bound to your Windows account. It is not in any file of the program. Without the tick it only applies until you close the program. |
| **Use** | Switches to the selected connection. Each connection has its own picture folder. You can also switch at the top of the window. |
| **Remove …** | Only deletes the details in this program. Albums and photos in Nextcloud stay. |

Your normal Nextcloud password is never needed. The user name is the one Nextcloud shows with the app password. After
signing in via the browser the program fills it in itself; it may be an identifier made of letters and digits – that is correct.

Only **Nextcloud** needs a connection. Google exports and album ZIPs are chosen directly in the import assistant.

**One connection per picture folder:** a picture folder belongs to exactly one connection.

---

Continue with: [Import assistant](03_Import-Assistent.md)
