[← Google Ads MCP](../README.md) · [English](START.md)

**v0.20.0 en pruebas** · Para editar, creá un perfil nuevo. [Activar la aprobación local](EDITORS.md). La actualización de paquetes conserva el lanzador anterior.

# De la descarga a tu primera consulta

Para revisar campañas, elegí **Google Ads**. Para investigar si se está midiendo un clic, elegí **Tag Manager y Analytics 4**. Podés instalar los tres juntos. El sitio puede estar en cualquier hosting.

## 1. Abrí el asistente

[Descargá el ZIP de prueba](https://github.com/akelaonline/MCP-Google-Ads/archive/refs/heads/feature/supervised-editors-020.zip) y extraé toda la carpeta. Necesitás [Python 3.11 o superior](https://www.python.org/downloads/) con venv y pip, Internet y unos 2 GB libres. Conservá la carpeta completa.

| Equipo | Qué abrir |
| --- | --- |
| Mac | Doble clic en `Instalar.command` |
| Windows | Doble clic en `Instalar.cmd` con el lanzador de Python instalado |
| Linux | Desde la carpeta, ejecutá `python3 -I scripts/community_wizard.py` |

Se abre una pestaña local en `127.0.0.1`. Dejá la Terminal y la pestaña abiertas. Marcá los servicios y pulsá **Instalar selección**. Para todos juntos, usá **Instalar Ads, Tag Manager y Analytics**. La pantalla muestra la etapa y el tiempo transcurrido.

## 2. Elegí tu caso

### Si trabajás en equipo

Si la empresa ya configuró Google, pedile al responsable el cliente OAuth de escritorio por un canal privado y acceso a las cuentas que vas a usar. Elegí **Ya tengo un cliente OAuth** y pasá al paso 3. Iniciá sesión con tu propio correo. Cada empleado autoriza su perfil en su equipo.

Quien administra la empresa puede usar un proyecto con [público interno](https://console.cloud.google.com/auth/audience) para miembros de la misma organización. Revisá las políticas de Workspace y asigná permisos por separado en [Ads](https://support.google.com/google-ads/answer/7459700?hl=es), [Tag Manager](https://support.google.com/tagmanager/answer/6107011?hl=es) y [Analytics](https://support.google.com/analytics/answer/9305788?hl=es). Si una persona solo necesita un cliente, evitá darle acceso a todo el MCC. Nunca compartas tu perfil, tus tokens ni tu túnel personal.

### Si ya lo usabas

- **Quedó a mitad de camino.** Si aparece **Continuar con Google**, elegí esa opción. Los paquetes ya están instalados y falta autorizar.
- **Funciona y querés actualizar.** En el mismo equipo, elegí el módulo detectado, cerrá los clientes y túneles que lo usan, marcá la casilla y pulsá **Actualizar mi instalación**. Probá una lectura al reiniciar. Si hace falta, cerrá los clientes y elegí **Volver a la versión anterior**. La copia cubre el entorno de Python. Conservá tu configuración y auditoría.
- **Falta un servicio.** Usá **Agregar servicios**. Se crea un perfil separado. Si cambiaste de computadora, reutilizá el cliente de escritorio y autorizá en el nuevo equipo.
- **No reconoce tu entorno.** Conservá la carpeta anterior. Para instalaciones editables, seguí la [guía manual](../MANUAL.md).

### Si es tu primera vez

Elegí **Es mi primera vez**. Se abrirán enlaces de Google. Volvé al asistente después de cada paso.

1. [Elegí o creá un proyecto](https://console.cloud.google.com/projectselector2/home/dashboard). Verificá el nombre en la parte superior de cada pantalla.
2. Habilitá solo las API necesarias. Si el botón dice **Administrar**, ya está habilitada.

   | Servicio | API que tenés que habilitar |
   | --- | --- |
   | Ads | [Google Ads](https://console.cloud.google.com/apis/library/googleads.googleapis.com). Para cuentas reales verificá el [nivel de acceso](https://developers.google.com/google-ads/api/docs/api-policy/access-levels). Test solo permite cuentas de prueba. |
   | Tag Manager | [Tag Manager](https://console.cloud.google.com/apis/library/tagmanager.googleapis.com) |
   | Analytics 4 | [Analytics Admin](https://console.cloud.google.com/apis/library/analyticsadmin.googleapis.com) y [Analytics Data](https://console.cloud.google.com/apis/library/analyticsdata.googleapis.com) |

3. En [Google Auth Platform](https://console.cloud.google.com/auth/overview) completá los datos de la aplicación y elegí [quién puede usarla](https://support.google.com/cloud/answer/15549945?hl=es). Para una app externa en pruebas, agregá tu correo en **Público → Usuarios de prueba**.
4. En [Clientes](https://console.cloud.google.com/auth/clients), pulsá **Crear cliente → Aplicación de escritorio**. Asignale un nombre, crealo y guardá el JSON en una carpeta privada fuera del repositorio.

## 3. Autorizá y comprobá el acceso

Arrastrá el JSON de escritorio al recuadro. Si tenés el ID y el secreto de ese cliente, también podés elegir **Ingresar ID y secreto sin archivo**. Usá una sola opción. Si aparece **Elegiste una clave de cuenta de servicio**, pulsá **Elegir otro JSON**. El archivo correcto suele empezar por `client_secret_`. Verificá el tipo en Google Cloud.

Pulsá **Conectar** para cada servicio e iniciá sesión en la página de Google. En Ads elegí el ID correcto. Marcá **Es una cuenta administradora (MCC)** solo si querés incluir a sus clientes habilitados. Dejá la edición desactivada y pulsá **Verificar conexión**.

Cuando veas **Perfil listo**, el servidor arrancó. Falta comprobar que el chat ve los datos correctos.

## Conectar el asistente de IA

### Claude Desktop

1. Abrí Claude una vez y cerralo por completo. En Mac usá ⌘Q.
2. En el asistente, desplegá **Claude Desktop → Agregar a Claude y guardar respaldo** (Mac o Windows).
3. Reabrí Claude, creá un chat nuevo y activá solo la conexión que vas a probar. Si ya existe otra con el mismo nombre, revisá [la configuración del cliente](CLIENTS.md) antes de modificarla.

### ChatGPT

1. Desplegá **ChatGPT** en el asistente. Copiá el comando del servidor que necesitás. Si aparecen dos, el primero es Ads y el segundo es medición.
2. Seguí la [guía oficial de túneles de OpenAI](https://developers.openai.com/api/docs/guides/secure-mcp-tunnels). Necesitás permisos para crear el túnel y para agregar servidores MCP en el espacio de ChatGPT. Configurá el cliente oficial con un túnel privado por servidor, su clave de proyecto y el comando del paso anterior como `MCP_COMMAND`.
3. Con el túnel activo, en ChatGPT abrí **Complementos → + → Agregar servidor MCP personalizado → Túnel**. Seleccioná el ID correspondiente. El servidor local ya usa tu autorización de Google. Para este perfil sin OAuth adicional, elegí **Sin autenticación** únicamente en un túnel privado restringido a quienes deban usar esa cuenta. Revisá el aviso y creá el complemento.
4. Mantené encendidos el equipo y el cliente del túnel. Quien tenga acceso al complemento podría operar con los permisos del perfil conectado.

## Primera prueba

- **Ads** · “Mostrame nombre, moneda y zona horaria de la cuenta seleccionada. Solo lectura.”
- **Tag Manager** · “Listá mis cuentas y preguntame qué contenedor quiero revisar. No publiques nada.”
- **Analytics 4** · “Preguntame qué propiedad quiero consultar y mostrame sus eventos en tiempo real.”

Compará el resultado con la consola de Google. Un listado de etiquetas no demuestra que un evento se dispare en el sitio. Para editar Ads, revisá primero [confirmaciones y auditoría](SAFETY.md).

## Si algo falla

| Qué ves | Qué hacer |
| --- | --- |
| Apple no puede verificar el archivo | El script carece de notarización. Elegí **Listo** y verificá el origen. Solo si confiás en esta descarga, seguí la [guía de Apple](https://support.apple.com/es-es/102445) en **Privacidad y seguridad**. Si informa malware o daños, detenete. |
| Una descarga falló | Revisá conexión y espacio. Usá **Reintentar** en la misma pestaña. Si cerraste la Terminal, reabrí el lanzador y usá la pestaña nueva. |
| Google deniega el acceso | Revisá proyecto, API, correo y permisos. Para corregir la cuenta durante la autorización usá **Reiniciar el permiso pendiente**. |
| El chat no encuentra herramientas | Verificá el perfil activo, reiniciá Claude o comprobá el túnel de ChatGPT. Abrí una conversación nueva. |

El perfil privado queda en `~/google-mcp-…`. Contiene credenciales en texto plano protegidas por permisos locales. [Guía completa del candidato, respaldos y desinstalación](https://github.com/akelaonline/MCP-Google-Ads/blob/2fd72560fe3899d80b9507f5d53cee1528ea88dc/docs/ASISTENTE.md).
