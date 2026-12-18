# Edición con aprobación local · v0.20.0 en pruebas

[English](#english)

1. Abrí el [asistente](INICIO.md). Si detecta otra instalación, elegí **Crear perfil con aprobación local**. Si ofrece reanudar, podés elegir **Crear otro perfil**. Actualizar el paquete conserva el lanzador anterior y sus permisos.
2. Elegí servicios y usá tu cliente OAuth de escritorio habitual. Cada persona usa su propio inicio de sesión. Autorizá primero la lectura. En **Acceso** activá solo los editores necesarios y pulsá **Verificar conexión**. Usá la misma cuenta para cada autorización adicional. Google puede pedir permisos amplios aunque las herramientas sean específicas.
3. En Claude Desktop agregá el perfil. En ChatGPT web configurá un [túnel privado](https://developers.openai.com/api/docs/guides/secure-mcp-tunnels) por servidor y verificá que tu espacio [permita herramientas de escritura](https://developers.openai.com/api/docs/guides/custom-mcp-server). Activá únicamente `community-ads-supervised` y/o `community-measurement-editor`. Desconectá editores anteriores y sus túneles. No compartas el túnel del editor.
4. Probá con un recurso de prueba. Pedí “Mostrame el destino, el valor actual y el propuesto. Esperá mi OK”. Al confirmar desde el chat, revisá el aviso **en tu computadora**. La primera vez rechazalo y volvé a consultar el recurso. Una propuesta nueva requiere otra aprobación.

| Servicio | Cambios disponibles |
| --- | --- |
| Ads | Crear campañas pausadas, editar fechas, estado y presupuesto, entre otras acciones. Revisá si el presupuesto es compartido. El acceso MCC puede incluir varios clientes. |
| GTM | Editar en un workspace el nombre de evento GA4, un ID G- de una constante o el destino HTTPS de un activador de enlace compatible. Creá y revisá la versión en GTM. Publicar una versión existente requiere permiso y aprobación aparte. Afecta la versión completa, incluidos cambios ajenos. Requiere una versión activa previa. |
| GA4 | Renombrar propiedad o flujo, crear un evento clave con recuento por evento o cambiar su recuento por evento o sesión. Esto no instala el evento en el sitio. |

**Quién aprueba.** La persona frente al escritorio que ejecuta el MCP. El aviso no identifica al dueño por correo. Mantené esa sesión privada, sin control de pantalla o terminal por agentes. En equipos de terceros la aprobación será de quien tenga acceso a ese escritorio. Usá tu propia máquina si querés aprobar vos. En Linux necesitás Zenity en /usr/bin. Sin escritorio, al cerrar, al rechazar o al vencer el aviso de 70 segundos, el cambio queda bloqueado. Si el cliente agota el tiempo, rechazá cualquier aviso abierto y comprobá el estado en Google antes de repetir. Se rechazan avisos de más de 900 caracteres. Dividí los lotes.

Los permisos de edición de medición se guardan por separado en el perfil privado. Desmarcar una opción antes de terminar no revoca permisos ya concedidos a Google. Para revocar, revisá las conexiones de tu cuenta de Google y el impacto sobre otras instalaciones del mismo cliente. No compartas tu carpeta de perfil.

## English

1. Open the [wizard](START.md). Choose **Crear perfil con aprobación local** for an existing installation. Updating packages alone keeps the old launcher. Use your own desktop OAuth client and the same Google account for each grant.
2. In **Acceso**, opt into only the required editors. Click **Verificar conexión**. GTM publication has a separate consent. Keep older editors and their tunnels disconnected.
3. Use only `community-ads-supervised` or `community-measurement-editor` in Claude Desktop or a private ChatGPT tunnel with write tools enabled. Ask for a preview first. On a test resource, reject the first request locally and verify the result.
4. Ads supports paused campaign creation and edits including dates and budgets. GTM supports draft GA4 event names, constant measurement IDs and compatible HTTPS link triggers. Create and inspect the version in GTM first. Publishing replaces the entire live version and requires an existing live version. GA4 supports property and stream names, key event creation and counting method changes.

The operator at the computer approves each action. There is no email identity check. Keep your desktop private and disable agent access to the screen and shell. Linux requires /usr/bin/zenity. Closing, declining, timing out after 70 seconds or exceeding 900 characters blocks the action. If a client times out, dismiss any open prompt and check Google before retrying. Never share profiles or editor tunnels. Unchecking a setting does not revoke an existing Google grant.
