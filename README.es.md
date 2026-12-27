[English](README.md) · [Deutsch](README.de.md) · **Español**

# Fotiqueta Albums

Trae sus álbumes de Nextcloud, Google Fotos, OneDrive, iCloud y otros servicios a las fotos como etiqueta de álbum (así le pertenecen) y, si lo desea, los crea en Nextcloud. Complemento de
[Fotiqueta](https://github.com/Weberbeis/fotiqueta), pero también funciona sin él.

> Programa independiente, no forma parte de Fotiqueta ni está vinculado a Nextcloud GmbH. «Nextcloud» es una marca de Nextcloud GmbH.

**[Manual](Anleitung/es/00_Uebersicht.md)** · [Novedades](Anleitung/es/Release_Notes.md) · [Descargar](https://github.com/Weberbeis/fotiqueta-albums/releases)

![Asistente de importación](docs/bilder/import_quelle_es.png)

## Qué hace

- **Asistente de importación:** los álbumes de Nextcloud, de una exportación de Google Takeout o de ZIP de álbumes (p. ej.
  descargados de OneDrive o iCloud, o empaquetados por usted) pasan a las fotos como etiqueta de álbum, p. ej. `Álbum/Viajes
  urbanos`. Las fotos que faltan se extraen en una carpeta a elegir. También encuentra fotos renombradas por Fotiqueta.
- **Asistente de exportación:** crea álbumes en Nextcloud a partir de las etiquetas. Las fotos solo se vinculan, no se copian, y
  no cambian en el PC.
- **Junto con Fotiqueta:** los dos programas se pasan una carpeta de imágenes. Los datos de acceso se quedan en Fotiqueta Albums.
- **Álbumes:** ver todos los álbumes y cambiarles el nombre, en Nextcloud y en las fotos a la vez.
- **Copias de seguridad:** antes de cada cambio se hace una copia. Cada pasada se puede deshacer.
- **Varias conexiones**, cada una con su propia carpeta de imágenes. Se inicia sesión en el navegador, con su gestor de
  contraseñas y el inicio de sesión en dos pasos, o con una contraseña de aplicación.
- **Tres idiomas** como Fotiqueta: español, alemán e inglés.

## Requisitos

- Windows 10 u 11; para iniciar desde el código fuente, Python 3.14
- [ExifTool](https://exiftool.org)
- Solo para sincronizar con Nextcloud: Nextcloud con la aplicación «Fotos» (probado con la versión 34); la carpeta de imágenes
  está dentro de la carpeta del cliente de Nextcloud y las fotos están subidas. Las exportaciones de Google y los ZIP de
  álbumes no necesitan ningún servicio.

## Inicio

1. Inicie `Nextcloud_Alben_starten.bat` o cree un EXE con `EXE_erstellen.bat`.
2. Elija arriba la carpeta de imágenes. Para exportaciones de Google y ZIP de álbumes puede empezar enseguida en el **asistente de
   importación**.
3. Para Nextcloud, escriba en *Conexiones* la dirección del servidor y haga clic en **Iniciar sesión en el navegador …**: Nextcloud da
   al programa una contraseña de aplicación propia y su gestor de contraseñas rellena en el navegador. O cree usted mismo una
   contraseña de aplicación en *Ajustes personales › Seguridad* e introdúzcala. Nunca escriba en el programa su contraseña normal ni
   una contraseña de administrador.

## Seguridad

- Ningún contacto automático con otros servidores. Solo «Buscar actualizaciones» pregunta a GitHub, al hacer clic, por la versión
  más reciente.
- Solo `https`. En el servidor no se borra ni se sube nada.
- La contraseña de aplicación no está en ningún archivo del programa. Si lo desea, Windows la recuerda cifrada.
- Con «Iniciar sesión en el navegador» el programa nunca ve su contraseña de Nextcloud: Nextcloud crea una contraseña de
  aplicación propia, que puede revocar allí en cualquier momento. Solo se abre y se consulta la dirección del servidor
  introducido; como nombre de la entrada se transmite el nombre de su PC.
- La interfaz de álbumes de Nextcloud no está documentada oficialmente y puede cambiar con una actualización.

## Licencia

[MIT](LICENSE)
