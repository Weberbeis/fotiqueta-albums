# Fotiqueta Albums – Notas de la versión

## Versión 26.12.23

### Lo más importante

- **Asistente de importación y asistente de exportación:** en lugar de una entrada de menú por servicio, ahora dos asistentes
  le guían paso a paso: elegir el origen, crear el plan, elegir álbumes, escribir, listo. A la izquierda se ve siempre dónde
  está. El asistente de importación es la página de inicio.
- **Álbumes de OneDrive, iCloud y cualquier otro servicio:** descargue un álbum como archivo ZIP y dé al archivo el nombre del
  álbum; el programa escribe la etiqueta de álbum en sus fotos. En «Álbumes propios» también puede reunir álbumes usted mismo
  como archivo ZIP o carpeta. Para esto no hace falta ninguna conexión.
- **Las fotos que faltan también llegan:** las fotos del ZIP que aún no están en su carpeta de imágenes se extraen a la carpeta
  que usted elija, una subcarpeta por álbum, y reciben allí la etiqueta. Las fotos que ya tiene solo reciben la etiqueta, sin
  duplicados.
- **Instrucciones para cada origen:** el paso 1 muestra qué hacer con Nextcloud, Google Fotos, OneDrive, iCloud y los álbumes
  propios, y abre la página del proveedor en el navegador si lo desea. El manual consta ahora de partes separadas con un
  índice; cada origen tiene la suya.

### Además

- **Las fotos renombradas por Fotiqueta** se reconocen por la hora de toma, la cámara y el contenido de la imagen. Si no es
  seguro que una foto sea la misma, no se etiqueta ni se extrae, sino que se indica en el plan.
- **Exportación de Google sin conexión:** la exportación de takeout.google.com se elige directamente en el asistente de
  importación.
- **Archivos ZIP sueltos:** quien elige archivos ZIP sueltos ya ha elegido los álbumes; el paso «Elegir álbumes» se omite.
- **Antes de extraer,** el programa comprueba si hay espacio suficiente. Las fotos extraídas conservan la fecha de archivo del ZIP.
- **HEIC y otros tipos de archivo** que no pueden recibir etiqueta de álbum se indican en el plan por su nombre.
- **Conexiones:** solo se puede configurar de nuevo Nextcloud. Las conexiones de Google guardadas antes se conservan.
- **Carpeta de imágenes:** se recuerda también sin conexión.
- **Cabecera y menú:** «Albums» aparece bajo «Fotiqueta» con las fichas de fotos del logotipo. Sin conexión, el menú ya no
  muestra «!», y en lugar de una ventana de aviso, el paso 1 ofrece la configuración.

## Versión 26.12.22

### Lo más importante

- **Google → Fotos:** los álbumes de Google Fotos llegan a sus fotos como etiqueta de álbum. Google ya no deja que los programas
  lean los álbumes; por eso Fotiqueta Albums lee una exportación de takeout.google.com, como carpeta o archivo ZIP. En Google no
  cambia nada.
- **Junto con Fotiqueta:** «Abrir en Fotiqueta» (arriba a la derecha) abre la carpeta de imágenes en el editor de etiquetas de
  Fotiqueta. En Fotiqueta, «Sincronizar con la nube …» de la ventana «Álbumes» abre este programa con la carpeta. Solo se pasa la
  carpeta, nunca datos de acceso. Para ello hace falta la versión 26.12.22 de Fotiqueta, publicada a la vez.
- **No escribir a la vez:** si Fotiqueta está escribiendo etiquetas en las fotos, este programa espera, y al revés.

### Además

- **Menú:** a la izquierda aparecen ahora **Exportar** («Fotos → Nextcloud») e **Importar** («Nextcloud → Fotos»,
  «Google → Fotos»).
- **Ocultar entradas de importación:** desmarque en «Técnica y sistema» lo que nunca necesite.
- **Aviso sin conexión:** si para una sincronización aún no hay una conexión adecuada, el programa pregunta si quiere
  configurarla.
- **Un servicio por carpeta de imágenes:** una carpeta de imágenes pertenece a una sola conexión.
- Los **vídeos** se omiten al sincronizar. Los álbumes solo reciben fotos.
- Los **botones desactivados** son grises en lugar de azul claro, como en Fotiqueta.

## Versión 26.12.18 (primera publicación)

### Lo más importante

- **Fotos → Nextcloud:** las etiquetas de álbum de sus fotos se convierten en álbumes de Nextcloud. Allí las fotos solo se
  vinculan, no se copian, y en el PC no cambian.
- **Nextcloud → Fotos:** los álbumes que creó en Nextcloud o en el móvil llegan a las fotos como etiqueta de álbum, igual que
  las escribe Fotiqueta.
- **Cambiar el nombre de álbumes:** un nombre nuevo vale a la vez en Nextcloud, en las fotos y en los datos de carpeta de
  Fotiqueta.
- **Copias de seguridad:** antes de cada cambio se hace una copia de cada foto. Cada pasada se puede deshacer, un cambio de
  nombre también en Nextcloud. Al final, una ventana muestra lo que está como antes.

### Además

- **Varias conexiones:** cada Nextcloud tiene su propia carpeta de imágenes. Se cambia arriba en la cabecera.
- **Contraseña de aplicación:** si lo desea, Windows la recuerda cifrada. No está en ningún archivo del programa.
- **Primero comprobar:** «Comprobar» muestra antes de cada transferencia lo que pasaría. Solo se lee.
- **Detener y seguir:** una transferencia se puede detener en cualquier momento. La próxima vez nada se añade dos veces.
- **Accesos directos:** escritorio y menú Inicio con un botón en «Técnica y sistema».
- **Ayuda en el programa:** Manual, Novedades y «Buscar actualizaciones» están arriba a la derecha.
- **Una ventana:** el programa se abre una sola vez. Al iniciarlo otra vez, la ventana abierta pasa al frente.
- **Copias compartidas:** si no elige otra, el programa usa la carpeta de copias de Fotiqueta. Así cada programa ve las
  pasadas del otro.
- **Tres idiomas:** alemán, inglés y español como en Fotiqueta. En el primer inicio vale el idioma de Fotiqueta y, si no, el de
  Windows.

### Límites conocidos

- **Versión de Nextcloud:** probado con Nextcloud 34. La interfaz de álbumes no está documentada oficialmente y puede cambiar
  con una actualización.
- **Etiqueta quitada:** si una foto pierde la etiqueta de álbum, sigue en el álbum de Nextcloud.
- **Primer inicio:** el EXE no está firmado. Windows puede avisar en el primer inicio.
