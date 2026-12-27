# Fotiqueta Albums – Asistente de importación

*Parte 03 del manual · volver al [índice](00_Uebersicht.md)*

Lleva los álbumes a las fotos del PC como etiqueta «Álbum/Nombre», igual que Fotiqueta. Solo se añaden etiquetas, no se quita
ninguna, y la fecha del archivo no cambia.

| Paso | Qué pasa |
|---|---|
| **1 Elegir origen** | De dónde vienen los álbumes: **Nextcloud** (conexión guardada), **Google Fotos** (exportación de Takeout), **OneDrive**, **iCloud** o **Álbumes propios** (archivos ZIP o carpetas). Al elegir, aparece cómo conseguir los álbumes; debajo se elige el archivo. |
| **2 Crear plan** | Lee los álbumes y busca las fotos correspondientes en la carpeta de imágenes. No cambia nada. |
| **3 Elegir álbumes** | Marque o desmarque. Gris = nada que hacer, amarillo = faltan fotos (**Ver omitidas …** indica el motivo). |
| **4 Escribir etiquetas** | **Escribir en las fotos …**: tras la pregunta se guarda una copia de cada foto, recibe la etiqueta y se comprueba. |
| **5 Listo** | El resultado. **Deshacer …** lleva a las copias de seguridad, **Nuevo proceso** empieza de nuevo. |

![Asistente de importación, paso 3](../../docs/bilder/import_auswahl_es.png)

Con **Atrás** o un clic en la lista de pasos puede volver en cualquier momento. Si cambia el origen, el plan deja de valer y se
crea de nuevo. Si Fotiqueta está escribiendo en las fotos, el programa espera a que termine.

Cada origen tiene su propia parte con todos los pasos:

- [Origen Nextcloud](04_Nextcloud.md) – Traer a las fotos los álbumes de Nextcloud o del móvil.
- [Origen Google Fotos](05_Google_Fotos.md) – Solicitar una exportación a Google (Takeout), descargarla y leerla.
- [Origen OneDrive](06_OneDrive.md) – Descargar un álbum como ZIP, cambiarle el nombre y leerlo.
- [Origen iCloud](07_iCloud.md) – Seleccionar un álbum en icloud.com, descargarlo, renombrarlo y leerlo.
- [Origen Álbumes propios](08_Eigene_Alben.md) – Reunir álbumes usted mismo como ZIP o carpeta, para cualquier otro servicio.

## Qué ocurre con las fotos del ZIP

Esto vale para OneDrive, iCloud y los álbumes propios:

- **Las fotos que ya están en la carpeta de imágenes** solo reciben la etiqueta de álbum, sin duplicados.
- **Las fotos que faltan** se extraen, al escribir, a la carpeta indicada en **Fotos que faltan a:**, una subcarpeta por
  álbum, y reciben allí la etiqueta. Propuesta: «Importación de álbumes» en la carpeta de imágenes; puede ser otra carpeta u otra unidad.
  Las fotos extraídas conservan la fecha de archivo del ZIP. Antes de empezar, el programa comprueba si hay espacio suficiente.
- **El archivo ZIP solo se lee** y puede quedarse en «Descargas». Después puede borrarlo.
- Puede pulsar **Detener** en cualquier momento. En el último paso, **Continuar** sigue con el mismo plan.
- **Los archivos ZIP con contraseña** no los puede leer el programa. Esas fotos se omiten y el plan indica el archivo. En
  ese caso vuelva a comprimir las fotos sin contraseña.
- **Fotiqueta no necesita el ZIP:** lee los álbumes de las etiquetas de las fotos. Para Fotiqueta, las fotos extraídas son
  fotos nuevas que puede renombrar allí como siempre y ordenar con «Crear estructura de carpetas»; la etiqueta de álbum
  viaja con ellas.

## Cómo encuentra el programa sus fotos

Una foto de un origen cuenta como la misma que una de la carpeta de imágenes si

1. los bytes son iguales (exactamente el mismo archivo), o
2. el nombre y el tamaño son iguales, o
3. en los ZIP de álbumes, **la hora de la toma y el modelo de cámara** son iguales. Hace falta cuando Fotiqueta ha cambiado el
   nombre de la foto y ha escrito etiquetas en ella: «IMG_2186.JPG» pasó a ser «IMG_20261104_114245.jpg»; el nombre y los bytes ya
   no coinciden, la hora y la cámara sí. Para ello solo se leen las fotos cuyo nombre contiene esa hora, así que es rápido. En
   Google se usa igualmente la hora de la toma de la exportación.

Si encaja más de una foto (ráfagas en el mismo segundo), el programa compara el contenido de la imagen. Si sigue sin estar
claro, no decide: la foto se indica como omitida y tampoco se extrae; mejor una de menos que una equivocada o una duplicada. La
misma foto dos veces en un ZIP (iCloud: «IMG_2186-1.JPG») cuenta una vez. Los **vídeos** se omiten.

---

Continúe con: [Origen Nextcloud](04_Nextcloud.md)
