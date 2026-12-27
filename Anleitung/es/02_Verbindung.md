# Fotiqueta Albums – Configurar una conexión

*Parte 02 del manual · volver al [índice](00_Uebersicht.md)*

> **Importante:** No introduzca nunca en el programa su contraseña normal de Nextcloud, y menos aún una contraseña de
> administrador. Fotiqueta Albums trabaja con una contraseña de aplicación propia. Puede revocarla en Nextcloud en cualquier
> momento, por separado, sin cambiar su contraseña.

**Lo más sencillo: iniciar sesión en el navegador**

1. Abra **Conexiones** y escriba en **Servidor** la dirección de su Nextcloud.
2. Haga clic en **Iniciar sesión en el navegador …**. Su navegador abre la página de inicio de sesión de su Nextcloud.
3. Inicie sesión allí como siempre y permita el acceso. Su gestor de contraseñas rellena en el navegador, y también funciona
   el inicio de sesión en dos pasos. No inicie sesión con una cuenta de administrador, sino con la cuenta a la que pertenecen
   las fotos.
4. De vuelta en el programa, el usuario y la contraseña de aplicación están rellenados. La conexión se comprueba y se guarda.
5. Arriba, en **Carpeta de imágenes**, elija la carpeta con sus fotos.

Nextcloud crea por sí mismo una contraseña de aplicación para el programa. La encuentra en Nextcloud, en **Ajustes personales ›
Seguridad**, como «Fotiqueta Albums» con el nombre de su PC. El programa nunca ve su contraseña de Nextcloud. Marque antes
**Recordar contraseña de aplicación**; si no, en el próximo inicio tendrá que volver a iniciar sesión en el navegador. Si la
cuenta ya tiene una conexión, esta recibe la nueva contraseña de aplicación.

El programa espera su confirmación como máximo 20 minutos; con **Detener** se cancela. Cierre después la página de inicio de
sesión en el navegador: si más tarde se permite allí el acceso, Nextcloud crea una contraseña de aplicación que nadie usa.

**O bien: crear usted mismo la contraseña de aplicación**

1. Abra Nextcloud en el navegador con la cuenta de usuario a la que pertenecen las fotos. No con una cuenta de administrador.
2. Haga clic en su foto de perfil arriba a la derecha y luego en **Ajustes personales › Seguridad**.
3. Abajo, en «Dispositivos y sesiones», escriba «Fotiqueta Albums» como nombre de la aplicación y haga clic en **Crear nueva
   contraseña de aplicación**.
4. Nextcloud muestra el usuario y la contraseña una sola vez. Deje la ventana abierta hasta haberlos escrito en el programa.

Después, en el programa:

1. Abra **Conexiones**. Escriba servidor, usuario y contraseña de aplicación.
2. Pulse **Comprobar y guardar**. Solo se guarda cuando el inicio de sesión ha funcionado.
3. Arriba, en **Carpeta de imágenes**, elija la carpeta con sus fotos.

![Página «Conexiones»](../../docs/bilder/seite_verbindungen_es.png)

| Elemento | Efecto |
|---|---|
| **Iniciar sesión en el navegador …** | Abre en el navegador la página de inicio de sesión de su Nextcloud y después rellena el usuario y la contraseña de aplicación. Solo se abre la dirección del servidor introducido. |
| **Recordar contraseña de aplicación** | Windows guarda la contraseña de aplicación cifrada, vinculada a su cuenta de Windows. No está en ningún archivo del programa. Sin la marca solo vale hasta que cierre el programa. |
| **Usar** | Cambia a la conexión seleccionada. Cada conexión tiene su propia carpeta de imágenes. También se puede cambiar arriba en la cabecera. |
| **Quitar …** | Solo borra los datos de este programa. Los álbumes y fotos de Nextcloud se quedan. |

Su contraseña normal de Nextcloud nunca se necesita. El usuario es el que Nextcloud muestra junto a la contraseña de
aplicación. Tras iniciar sesión en el navegador, el programa lo rellena por sí mismo; puede ser un identificador de letras y
cifras, y es correcto así.

Solo **Nextcloud** necesita una conexión. Las exportaciones de Google y los ZIP de álbumes se eligen directamente en el asistente
de importación.

**Una conexión por carpeta de imágenes:** una carpeta de imágenes pertenece a una sola conexión.

---

Continúe con: [Asistente de importación](03_Import-Assistent.md)
