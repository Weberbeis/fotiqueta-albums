# Fotiqueta Albums – Notas de la versión

## Versión 27.01.01

### Lo más importante

- **Papelera dentro de la carpeta de imágenes:** si la carpeta de imágenes es una unidad entera o una colección de digiKam, las
  fotos eliminadas que están en la papelera ahora quedan fuera. Antes aparecían en el plan y podían recibir etiquetas de
  álbum. También se omiten las carpetas ocultas y las del sistema, como en Fotiqueta.
- **Acentos en descripciones antiguas:** algunos programas antiguos escribieron la descripción y el lugar en las fotos sin
  indicar el juego de caracteres. Los acentos que contienen se conservan ahora al añadir una etiqueta de álbum. Antes podían
  quedar ilegibles. En cualquier caso, la foto sin cambios está en la copia de seguridad.

### Además

- **Fotos bloqueadas al importar:** si unas fotos no se pueden leer en ese momento porque otro programa las está usando, el plan
  continúa. Antes se interrumpía.
- **Rutas largas:** el asistente de importación reconoce ahora también las fotos cuya ruta tiene más de 260 caracteres. Antes se
  consideraban ausentes y podían extraerse por segunda vez. Lo mismo vale para las exportaciones de Google y las carpetas de
  álbumes situadas a tanta profundidad. Al cambiar el nombre de un álbum, también se encuentran ahora los datos de carpeta de
  Fotiqueta en carpetas tan profundas.
- **Cabecera en ventanas pequeñas:** «Manual», «Novedades», «Buscar actualizaciones» y **Abrir en Fotiqueta** se ven siempre
  completos. Si falta espacio, ceden sitio los campos de la carpeta de imágenes y de la conexión.
- **Nunca escribir a la vez que Fotiqueta:** si Windows no puede comprobar si Fotiqueta está escribiendo en las fotos, el
  programa no cambia nada y se lo comunica. Antes, en casos raros, escribía de todos modos.
- **Otros casos al importar:** un archivo ZIP que no se puede abrir ya no detiene el plan. Si una unidad no está conectada
  durante un tiempo, el programa sigue recordando qué fotos de ella ya están asignadas. Un álbum como «... en el mar» va a la
  carpeta «_... en el mar», porque las carpetas que empiezan por un punto se consideran ocultas.
- **Cambiar el nombre con mala conexión:** si la conexión falla justo después de que Nextcloud haya cambiado el nombre del
  álbum, las fotos reciben ahora también el nombre nuevo. Antes conservaban el antiguo.
- **Dirección de Nextcloud con acentos:** los acentos y las eñes de la dirección se convierten ahora igual que lo hace el
  navegador. Antes, con una dirección así se rechazaba el inicio de sesión en el navegador.

## Versión 26.12.27

### Lo más importante

- **Iniciar sesión en el navegador:** en «Conexiones» basta ahora con la dirección de su Nextcloud. Usted inicia sesión en el
  navegador, donde rellena su gestor de contraseñas y también funciona el inicio de sesión en dos pasos, y Nextcloud da al
  programa una contraseña de aplicación propia. El programa nunca ve su contraseña de Nextcloud. Se mantiene la forma anterior,
  con una contraseña de aplicación creada por usted.
- **Carpeta de copias y carpeta de imágenes, separadas:** si una está dentro de la otra, el programa ahora lo rechaza: al
  elegir las carpetas, con una carpeta enviada por Fotiqueta, antes de cada plan y antes de escribir. Antes, las copias de
  seguridad podían tratarse como fotos y recibir ellas mismas etiquetas de álbum. En ese caso elija otra carpeta de copias
  en «Copias de seguridad».

### Además

- **La cuenta ya tiene una conexión:** tras iniciar sesión en el navegador, la conexión existente recibe la nueva contraseña
  de aplicación; no se crea una segunda.
- **Copia de seguridad:** las copias de seguridad y las fotos restauradas se escriben de forma firme en el disco antes de
  ocupar su lugar; esto protege ante un corte de corriente. Una pasada también se puede deshacer ahora por completo si una
  copia que ya no se necesitaba no pudo darse de baja, por ejemplo con el disco lleno.
- **Respuestas de Nextcloud:** el programa lee como máximo 64 MB por respuesta y no lee respuestas con definiciones de
  caracteres propias (DTD). Para sus álbumes no cambia nada.
- **Página «Conexiones»:** la frase de introducción se lee entera. En ventanas pequeñas el mensaje y los botones siguen
  visibles; la lista de conexiones muestra entonces menos filas.
- **Inicio de sesión rechazado:** el mensaje indica ahora también el camino por el navegador.
- **Símbolos nuevos:** la importación muestra una flecha que entra en una casa: trae sus álbumes a casa. La exportación
  muestra una flecha que entra en la nube y «Conexiones», un enchufe.
- **Cambiar el nombre de álbumes:** si Fotiqueta está escribiendo en las fotos, el programa espera ahora antes del primer
  cambio. Si pulsa «Detener» durante la espera, todo queda como estaba; antes, el álbum de Nextcloud podía estar ya
  renombrado y las fotos todavía no.
- **Álbumes ZIP con contraseña:** las fotos de archivos ZIP con contraseña, o comprimidas con un método que el programa no
  puede descomprimir, se omiten; el plan indica el archivo y el número. Con un archivo ZIP dañado, el motivo aparece por
  foto en «Ver omitidas». Antes solo aparecía «Error del programa».
- **Álbumes ZIP de un Mac:** las diéresis y los acentos de los nombres de las fotos salen ahora bien.
- **Extracción:** si en el lugar previsto hay ahora otro archivo, este no recibe etiqueta de álbum. Un plan nuevo elige un
  nombre libre.
- **«Continuar» después de «Detener»:** en el último paso de los asistentes, el botón «Continuar» sigue con el mismo plan. El
  mensaje indica ahora también las fotos que ya se han extraído.
- **Deshacer:** mientras el programa espera a Fotiqueta hay ahora un botón «Detener»; en ese momento aún no se ha cambiado
  nada. Un álbum renombrado se puede deshacer también cuando está elegida una conexión con Google.
- **Exportación de Google en la carpeta de imágenes:** si la exportación descomprimida está dentro de la carpeta de imágenes,
  el programa ahora la rechaza. Si no, las fotos se compararían consigo mismas.
- **Carpeta Temp llena:** la creación del plan se detiene ahora con un mensaje. Antes, una foto podía omitirse y extraerse
  después por duplicado.
- **Rutas largas:** ahora se encuentran las fotos en carpetas con más de 260 caracteres en la ruta.
- **Detalles:** una carpeta enviada por Fotiqueta espera mientras haya una pregunta abierta. «Ver omitidas» muestra también
  las fotos extraídas a otra unidad.
- **Manual:** las partes «Configurar una conexión» y «Ayuda» describen el inicio de sesión en el navegador. Las partes
  «Asistente de importación», «Google Fotos», «Álbumes propios», «Asistente de exportación», «Cambiar el nombre de
  álbumes», «Trabajar con Fotiqueta», «Copias de seguridad» y «Ayuda» indican las nuevas reglas y mensajes.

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
