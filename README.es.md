[English](README.md) · [Deutsch](README.de.md) · **Español**

# Fotiqueta Albums

Sincroniza las etiquetas de álbum de sus fotos con los álbumes de su Nextcloud y toma los álbumes de Google Fotos. Complemento de
[Fotiqueta](https://github.com/Weberbeis/fotiqueta), pero también funciona sin él.

> Programa independiente, no forma parte de Fotiqueta ni está vinculado a Nextcloud GmbH. «Nextcloud» es una marca de Nextcloud GmbH.

**[Manual](Anleitung/es/Anleitung.md)** · [Novedades](Anleitung/es/Release_Notes.md) · [Descargar](https://github.com/Weberbeis/fotiqueta-albums/releases)

![Fotos → Nextcloud](docs/bilder/seite_fotos_nextcloud_es.png)

## Qué hace

- **Fotos → Nextcloud:** crea álbumes en Nextcloud a partir de etiquetas de álbum como `Álbum/Viajes urbanos`. Las fotos solo se
  vinculan, no se copian, y no cambian en el PC.
- **Nextcloud → Fotos:** escribe en las fotos, como etiqueta de álbum, los álbumes que solo existen en Nextcloud.
- **Google → Fotos:** lleva a las fotos, como etiqueta de álbum, los álbumes de una exportación de Google Takeout. Solo lee.
- **Junto con Fotiqueta:** los dos programas se pasan una carpeta de imágenes. Los datos de acceso se quedan en Fotiqueta Albums.
- **Álbumes:** ver todos los álbumes y cambiarles el nombre, en Nextcloud y en las fotos a la vez.
- **Copias de seguridad:** antes de cada cambio se hace una copia. Cada pasada se puede deshacer.
- **Varias conexiones**, cada una con su propia carpeta de imágenes.
- **Tres idiomas** como Fotiqueta: español, alemán e inglés.

## Requisitos

- Windows 10 u 11; para iniciar desde el código fuente, Python 3.14
- [ExifTool](https://exiftool.org)
- Nextcloud con la aplicación «Fotos» (probado con la versión 34)
- La carpeta de imágenes está dentro de la carpeta del cliente de Nextcloud y las fotos están subidas.

## Inicio

1. Cree en Nextcloud, en *Ajustes personales › Seguridad*, una contraseña de aplicación propia para Fotiqueta Albums, con la cuenta
   a la que pertenecen las fotos. Nunca escriba en el programa su contraseña normal ni una contraseña de administrador.
2. Inicie `Nextcloud_Alben_starten.bat` o cree un EXE con `EXE_erstellen.bat`.
3. En *Conexiones* escriba servidor, usuario y contraseña de aplicación, elija arriba la carpeta de imágenes y pulse **Comprobar**.
   Solo se lee.

## Seguridad

- Ningún contacto automático con otros servidores. Solo «Buscar actualizaciones» pregunta a GitHub, al hacer clic, por la versión
  más reciente.
- Solo `https`. En el servidor no se borra ni se sube nada.
- La contraseña de aplicación no está en ningún archivo del programa. Si lo desea, Windows la recuerda cifrada.
- La interfaz de álbumes de Nextcloud no está documentada oficialmente y puede cambiar con una actualización.

## Licencia

[MIT](LICENSE)
