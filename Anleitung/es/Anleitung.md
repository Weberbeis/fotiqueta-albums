# Fotiqueta Albums – Manual

*Complemento de [Fotiqueta](https://github.com/Weberbeis/fotiqueta), también funciona sin él*

## Para qué sirve el programa

Fotiqueta escribe los álbumes como etiqueta en las fotos, por ejemplo **«Álbum/Viajes urbanos»**. Nextcloud no lee estas
etiquetas. Este programa sincroniza ambas cosas: las etiquetas se convierten en álbumes de su Nextcloud, y los álbumes de Nextcloud
llegan a las fotos como etiqueta.

- **En Nextcloud las fotos solo se vinculan.** No se crean copias, no se sube nada y no se borra nada.
- **Las fotos del PC solo cambian tras una pregunta.** Antes se hace una copia de cada foto.
- **«Comprobar» solo lee.** Siempre ve primero lo que pasaría.

![Página «Fotos → Nextcloud» tras comprobar](../../docs/bilder/seite_fotos_nextcloud_es.png)

## Qué necesita

- Windows 10 u 11
- Nextcloud con la aplicación «Fotos» (probado con Nextcloud 34)
- El cliente de escritorio de Nextcloud en el PC. La carpeta de imágenes está dentro de su carpeta y las fotos están ya subidas.
- Una **contraseña de aplicación** solo para Fotiqueta Albums. Cómo crearla se explica en «Configurar una conexión».

ExifTool ya viene con el EXE.

## Inicio

Descomprima el archivo ZIP en una carpeta propia e inicie **Fotiqueta-Albums.exe**. Deje la carpeta «exiftool» al lado, por favor.
Un acceso directo en el escritorio o en el menú Inicio se crea en **Técnica y sistema**.

Windows puede avisar en el primer inicio porque el EXE no está firmado. Haga clic entonces en «Más información» y «Ejecutar de
todas formas».

## Configurar una conexión

> **Importante:** No inicie sesión en el programa con su contraseña normal de Nextcloud, y menos aún con una contraseña de
> administrador. Fotiqueta Albums necesita su propia contraseña de aplicación. Puede revocarla en Nextcloud en cualquier
> momento, por separado, sin cambiar su contraseña.

**Primero cree una contraseña de aplicación en Nextcloud:**

1. Abra Nextcloud en el navegador con la cuenta de usuario a la que pertenecen las fotos. No con una cuenta de administrador.
2. Haga clic en su foto de perfil arriba a la derecha y luego en **Ajustes personales › Seguridad**.
3. Abajo, en «Dispositivos y sesiones», escriba «Fotiqueta Albums» como nombre de la aplicación y haga clic en **Crear nueva
   contraseña de aplicación**.
4. Nextcloud muestra el usuario y la contraseña una sola vez. Deje la ventana abierta hasta haberlos escrito en el programa.

**Después, en el programa:**

1. Abra **Conexiones**. Escriba servidor, usuario y contraseña de aplicación.
2. Pulse **Comprobar y guardar**. Solo se guarda cuando el inicio de sesión ha funcionado.
3. Arriba, en **Carpeta de imágenes**, elija la carpeta con sus fotos.

![Página «Conexiones»](../../docs/bilder/seite_verbindungen_es.png)

| Elemento | Efecto |
|---|---|
| **Recordar contraseña de aplicación** | Windows guarda la contraseña de aplicación cifrada, vinculada a su cuenta de Windows. No está en ningún archivo del programa. Sin la marca solo vale hasta que cierre el programa. |
| **Usar** | Cambia a la conexión seleccionada. Cada conexión tiene su propia carpeta de imágenes. También se puede cambiar arriba en la cabecera. |
| **Quitar …** | Solo borra los datos de este programa. Los álbumes y fotos de Nextcloud se quedan. |

Su contraseña normal de Nextcloud nunca se necesita. El usuario es el que Nextcloud muestra junto a la contraseña de aplicación.

## Fotos → Nextcloud

Crea álbumes en Nextcloud a partir de las etiquetas de álbum. Las fotos del PC solo se leen.

1. Pulse **Comprobar**. La lista muestra cada álbum con el número de fotos.
2. Si hace falta, quite la selección de álbumes: basta un clic en la fila.
3. Pulse **Transferir**. Con **Detener** puede interrumpir en cualquier momento y seguir más tarde. Nada se añade dos veces.

| Columna | Significado |
|---|---|
| **Fotos** | Fotos del PC con esta etiqueta de álbum |
| **ya dentro** | Estas fotos ya están en el álbum de Nextcloud. |
| **nuevas** | Se añaden al transferir. |
| **omitidas** | No se pueden transferir, casi siempre porque aún no se han subido. **Ver omitidas …** indica el motivo. |

- **Nombre del álbum:** Nextcloud no tiene subálbumes. «Italia › Italia 2024» pasa a ser «Italia 2024». Si el mismo nombre existe
  bajo dos álbumes superiores, el programa usa el nombre largo.
- **Etiqueta quitada:** Si saca una foto de un álbum en Fotiqueta, sigue en el álbum de Nextcloud. Quítela allí usted mismo.

## Nextcloud → Fotos

Para álbumes que creó en Nextcloud o en el móvil: el programa escribe la etiqueta «Álbum/Nombre» en las fotos del PC, igual que
Fotiqueta. Solo se añaden etiquetas, no se quita ninguna, y la fecha del archivo se mantiene.

![Página «Nextcloud → Fotos»](../../docs/bilder/seite_nextcloud_fotos_es.png)

1. Pulse **Comprobar** y seleccione los álbumes.
2. Pulse **Escribir en las fotos …**. La pregunta indica el número de fotos y el espacio para la copia.
3. Después se comprueba cada foto. El cliente de Nextcloud vuelve a subir las fotos cambiadas.

Mientras tanto, Fotiqueta no debería escribir.

## Cambiar el nombre de álbumes

La página **Álbumes** muestra todos los álbumes de las fotos y de Nextcloud. Se cambia el nombre de ambos a la vez para que coincidan.

![Página «Álbumes»](../../docs/bilder/seite_alben_es.png)

1. Pulse **Leer álbumes** y haga clic en el álbum de la lista.
2. Escriba abajo el nombre nuevo y pulse **Cambiar nombre …**.
3. La pregunta muestra lo que cambia.

![Pregunta antes de cambiar el nombre](../../docs/bilder/fenster_umbenennen_es.png)

Si el álbum figura en los datos de carpeta de Fotiqueta, el nombre también se cambia allí. Solo se cambian las fotos de la carpeta
de fotos elegida.

## Copias de seguridad y deshacer

Antes de cada cambio en las fotos, el programa hace una copia. Sin copia no escribe.

![Página «Copias de seguridad»](../../docs/bilder/seite_sicherungen_es.png)

| Elemento | Efecto |
|---|---|
| **Deshacer …** | Restaura todas las fotos de la pasada tal como estaban antes. Tras un cambio de nombre, el álbum de Nextcloud también recupera su nombre antiguo. Al final, una ventana muestra todo lo que está como antes. |
| **Eliminar …** | Mueve la copia a la papelera de reciclaje. Las fotos se quedan; la pasada ya no se podrá deshacer. |
| **Carpeta de copias** | Si no elige otra, la misma que en Fotiqueta. La carpeta no puede estar dentro de la carpeta de imágenes ni dentro de la carpeta de Nextcloud. Si Fotiqueta usa otra, arriba aparece un aviso amarillo. |

- Al deshacer se pierden los cambios que otros programas hayan escrito desde entonces en estas fotos.
- Deshaga un cambio de nombre solo aquí, no en Fotiqueta.
- Si ambos programas usan la misma carpeta de copias, Fotiqueta muestra estas pasadas en «Copias de seguridad» con el tipo
  «Nextcloud-Alben». Fotiqueta solo restaura las fotos, no los datos de carpeta ni el álbum en Nextcloud.

## Técnica y sistema

![Página «Técnica y sistema»](../../docs/bilder/seite_technik_es.png)

Aquí están las rutas, los botones para el acceso directo en el escritorio y en el menú Inicio, y la versión.

**Idioma:** El programa existe en alemán, inglés y español. En el primer inicio usa el idioma de Fotiqueta y, si no, el de Windows.
Se puede cambiar aquí; tiene efecto tras reiniciar. Las etiquetas de álbum nuevas reciben la rama del idioma («Album», en español
«Álbum»), como en Fotiqueta. Se reconocen las dos.

Arriba a la derecha del programa hay tres enlaces:

| Enlace | Efecto |
|---|---|
| **Manual** | Abre este manual, también con la tecla F1. |
| **Novedades** | Abre las notas de la versión. |
| **Buscar actualizaciones** | Pregunta a GitHub por la versión más reciente. Solo ocurre al hacer clic. No se envía nada sobre sus fotos ni su Nextcloud. El programa no se actualiza solo. |

## Si algo no funciona

| Mensaje | Qué hacer |
|---|---|
| **falta la contraseña de aplicación** o inicio de sesión rechazado | Cree una contraseña de aplicación nueva en Nextcloud y escríbala en «Conexiones». |
| **aún no está en Nextcloud** | Espere a que el cliente de Nextcloud termine y vuelva a comprobar. |
| **solo en línea** | La foto solo está en el servidor. Descárguela en el Explorador con «Mantener siempre en este dispositivo». |
| **no está en la carpeta elegida** | Elija como carpeta de imágenes la que contiene todas las fotos. |

## Conviene saber

- Tras una actualización grande de Nextcloud, pruebe primero con un álbum pequeño. La interfaz de álbumes no está documentada
  oficialmente y puede cambiar.
- Nextcloud no añade a sus álbumes las fotos que otros comparten con usted.
- Programa independiente, no forma parte de Fotiqueta ni está vinculado a Nextcloud GmbH. «Nextcloud» es una marca de
  Nextcloud GmbH.
