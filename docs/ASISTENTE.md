# Conectar Google desde tu computadora

**v0.20.0 en pruebas** · Para editar, creá un perfil nuevo. [Activar la aprobación local](EDITORS.md). La actualización de paquetes conserva el lanzador anterior.

Asistente experimental del PR #23. Usá un perfil de prueba mientras se valida el consentimiento real. Cada persona o equipo usa su propio proyecto de Google Cloud, con sus permisos y cuotas. El asistente funciona en tu computadora sin servidores, cuentas ni credenciales del mantenedor. Los datos que consultes desde un cliente de IA pueden llegar al proveedor de ese cliente. Podés conectar solo Analytics, solo Tag Manager, solo Ads o combinarlos. El sitio puede estar en cualquier hosting.

## 1. Abrí el asistente

Descargá y descomprimí el código del candidato desde GitHub. Necesitás Python 3.11 o posterior con venv y pip, Internet y unos 2 GB libres. Conservá juntos los archivos de la carpeta.

- macOS · abrí `Instalar.command`. Si aparece **“Instalar.command” Not Opened**, elegí **Done** y seguí la guía de Mac de abajo.
- Windows · abrí `Instalar.cmd` con el lanzador de Python instalado. También podés usar `py -3 -I scripts/community_wizard.py`.
- Linux · desde la raíz ejecutá `python3 -I scripts/community_wizard.py`.

Se abre una página local en 127.0.0.1. Mantené abierta la terminal. Pulsá **Instalar Ads, Tag Manager y Analytics** para preparar los tres servicios juntos. Si preferís elegir, marcá los que necesites y pulsá **Instalar selección**. El asistente descarga los paquetes y verifica las dependencias. El acceso a Google se comprueba por separado.

### Si ya usabas el MCP

1. Abrí el asistente de la nueva descarga en el mismo equipo y con el mismo usuario. Seleccioná la carpeta del módulo que reconocés. Si aparecen Ads y Medición, actualizalos de a uno.
2. Cerrá Claude Desktop y detené los túneles y procesos que usan ese entorno. Marcá la casilla y pulsá **Actualizar mi instalación**. Si usás una carpeta compartida con otros proyectos o un entorno de desarrollo editable, usá la [guía manual](UPDATE_AND_ROLLBACK_0.18.1.md).
3. Cuando termine, reiniciá los clientes y pedí una consulta de lectura. Comprobá la cuenta, el alcance y el modo antes de aprobar cambios. Si falla, cerrá los clientes y elegí **Volver a la versión anterior**. Si se cortó la instalación, reabrí el asistente para recuperar el respaldo.

El asistente instala el paquete del ZIP en el mismo entorno virtual, comprueba las dependencias, la versión y la importación del servidor. La instalación puede convertir un paquete editable en uno fijo. No cambia los lanzadores, repositorios, archivos de configuración, permisos, autorizaciones, claves ni bases de auditoría externos al entorno. No comprueba si los permisos de Google siguen vigentes. Los clientes que arrancan el código directamente desde otro checkout pueden seguir usando ese código. Conservá el checkout original.

**Reparar instalación** repite la instalación y las comprobaciones del paquete detectado. Requiere que el Python del entorno funcione y que el paquete siga identificado. El respaldo local se guarda al lado del entorno en una carpeta privada con prefijo `.backup-`. Reservá espacio para otra copia completa. Solo se ofrece el último respaldo desde el asistente. Las copias archivadas quedan en el equipo y pueden contener datos privados. No las compartas.

**Agregar servicios** abre una selección para otro perfil independiente. Elegí únicamente lo que te falta. Podés reutilizar tu cliente OAuth de escritorio y autorizar los servicios nuevos. Si ya existe una conexión de Claude con el mismo nombre, conservá la actual y revisá la configuración manual. El asistente no combina perfiles ni copia permisos entre equipos.

**Buscar actualizaciones en GitHub** abre la lista de versiones publicadas. La instalación usa el paquete local que descargaste. El asistente no descarga ni ejecuta nuevas versiones automáticamente.

### Si no aparece tu versión

Se buscan perfiles Community configurados, entornos conocidos de laboratorio, RC019, Medición y las carpetas `venv` y `.venv` de `~/MCP-Google-Ads`. En Mac y Windows también se comprueban rutas de Python de conexiones Ads y Community conocidas de Claude Desktop dentro de tu carpeta personal. La detección usa rutas y metadatos locales. Si la carpeta fue movida, tiene permisos inseguros o falta el entorno, conservá la instalación y revisá la guía manual.

En otro equipo, elegí una instalación nueva, usá el proyecto existente y autorizá localmente los servicios elegidos. Una cuenta de servicio y un cliente OAuth de escritorio son credenciales distintas. No subas archivos de credenciales a GitHub ni los pegues en el chat.

### Si el asistente se cerró después de instalar

En macOS y Linux, si aparece **Los tres servicios ya están instalados**, revisá la carpeta indicada y pulsá **Continuar con Google**. Solo se ofrece la instalación compatible más reciente con ambos entornos listos y sin perfil de cuenta ni permisos guardados. Si no reconocés esa instalación, cerrá el asistente o elegí **Crear otro perfil**.

Los archivos `ads.ready` y `measurement.ready` indican que ambos entornos pasaron la verificación de dependencias. Todavía puede faltar la autorización de Google. Después de cerrar la Terminal, la dirección anterior deja de funcionar. Abrí la nueva pestaña que genera el asistente. No borres carpetas hasta comprobar qué perfil usa cada cliente.

### Mientras se instala

El asistente muestra la etapa actual, el tiempo transcurrido y el mismo avance en la Terminal. Cada entorno pasa por creación, instalación de paquetes y verificación. GTM y GA4 comparten el entorno de medición. La página pasa automáticamente a Google cuando termina.

Dejá la pestaña abierta sin recargarla. Si una descarga supera los diez minutos o falla, revisá el mensaje y pulsá **Reintentar** en esa pestaña. El asistente conserva los entornos ya verificados durante esa sesión. Si aparece **Sin respuesta**, verificá que la Terminal esté abierta y que el proceso siga activo. Solo abrí el lanzador de nuevo si el asistente ya terminó.

### Si Apple no puede verificar Instalar.command

El lanzador de este candidato es un script sin notarización de Apple. Antes de continuar, comprobá que descargaste el ZIP desde [el repositorio del proyecto](https://github.com/akelaonline/MCP-Google-Ads) y que confiás en esa versión. Si macOS informa que detectó software malicioso o que el archivo está dañado, detenete.

1. En el aviso de verificación, elegí **Done** para conservar el archivo.
2. Abrí el menú ** → System Settings → Privacy & Security** (Configuración del Sistema → Privacidad y seguridad).
3. Bajá a **Security** y localizá el aviso que nombra exactamente `Instalar.command`. Si decidís autorizar ese archivo, pulsá **Open Anyway** (Abrir de todos modos).
4. Confirmá **Open** si aparece y autenticáte en macOS si te lo pide. Dejá abierta la Terminal mientras usás el asistente.

Si el aviso ya desapareció, intentá abrir el archivo otra vez y volvé a Privacidad y seguridad. Si el equipo está administrado, consultá al administrador. Mantené activas las protecciones generales del equipo. [Guía de Apple](https://support.apple.com/en-us/102445).

## 2. Prepará Google una vez

Elegí **Es mi primera vez** para recorrer los cuatro pasos. Si ya creaste tu cliente, pulsá **Ya tengo un cliente OAuth**. El asistente nunca te pide que escribas tu contraseña de Google. Iniciá sesión únicamente en Google.

La guía abre la consola en otra pestaña. Asegurate de que siempre esté seleccionado el mismo proyecto. El botón **Continuar** avanza la explicación. La verificación real del acceso ocurre después de autorizar. No necesitás crear una cuenta de servicio ni copiar códigos de autorización.

1. Elegí o creá [tu proyecto de Google Cloud](https://console.cloud.google.com/projectselector2/home/dashboard).
2. Abrí la [biblioteca de API](https://console.cloud.google.com/apis/library). El asistente muestra enlaces directos para tus servicios. Si ves **Administrar**, esa API ya está habilitada.

   | Servicio | API |
   | --- | --- |
   | Ads | [Google Ads API](https://console.cloud.google.com/apis/library/googleads.googleapis.com) |
   | GTM | [Tag Manager API](https://console.cloud.google.com/apis/library/tagmanager.googleapis.com) |
   | GA4 | [Analytics Admin](https://console.cloud.google.com/apis/library/analyticsadmin.googleapis.com) y [Analytics Data](https://console.cloud.google.com/apis/library/analyticsdata.googleapis.com) |

3. En [Google Auth Platform](https://console.cloud.google.com/auth/overview) configurá nombre, correo de asistencia, audiencia y contacto. Para una app externa en pruebas agregá tu correo a los usuarios de prueba en [Público](https://console.cloud.google.com/auth/audience). Google puede pedirte volver a autorizar más adelante.
4. En [Clientes](https://console.cloud.google.com/auth/clients) creá un cliente OAuth de tipo **Aplicación de escritorio**. El JSON es opcional si disponés del ID completo y el secreto del cliente. Guardá tus credenciales en un lugar privado fuera del repositorio.
5. Para Ads verificá el [nivel de acceso del proyecto](https://developers.google.com/google-ads/api/docs/access-levels). Con acceso de prueba usá cuentas de prueba.

## 3. Conectá y elegí el alcance

En **Ya tengo un cliente OAuth** usá una de estas opciones.

- **Con archivo**. Desde Finder o el Explorador arrastrá tu JSON al recuadro. También podés usar el selector. Si el selector se queda abierto, cerralo con Esc y usá el recuadro. En Mac, ⌘ + Shift + G abre una ruta en Finder.
- **Sin archivo**. Abrí **Ingresar ID y secreto sin archivo**, completá los dos datos de tu cliente OAuth de escritorio y pulsá **Verificar datos**. Usá solo la página local iniciada por el asistente en 127.0.0.1. Nunca envíes credenciales al chat. Si solo conservás el ID, usá el archivo original si lo tenés.

Ambas opciones usan el mismo inicio de sesión OAuth. El archivo solo transporta la configuración del cliente. Si aparece **Elegiste una clave de cuenta de servicio**, pulsá **Elegir otro JSON**. En Descargas buscá el cliente de tipo **Aplicación de escritorio** de tu proyecto. Su nombre suele empezar por `client_secret_`, aunque el nombre por sí solo no confirma el tipo. El asistente te avisa si elegís un cliente web o una sesión guardada. Podés corregir el archivo en la misma pantalla. Si no lo tenés, abrí **Buscar o crear mi cliente en Google Cloud**. Evitá mostrar la vista previa del archivo en grabaciones o capturas.

 La validación del formato ocurre en tu computadora. Pulsá **Conectar** para cada servicio y aceptá en Google con la cuenta correcta. Volvé al asistente después de cada autorización. La aplicación comprueba el acceso con una consulta de lectura.

- **Ads** ofrece los IDs accesibles directamente. Marcá MCC solo si elegiste una cuenta administradora y querés incluir sus clientes habilitados. Google otorga un permiso amplio de Ads. El servidor local aplica solo lectura por defecto. Para editar tenés que marcar ambas casillas. Todas las autoaprobaciones siguen apagadas.
- **GTM y GA4** solicitan permisos de lectura por separado. La cuenta de Google define qué recursos se pueden consultar. Usá una identidad con permisos limitados si trabajás con varios clientes.

Pulsá **Verificar conexión**. El recuento de herramientas confirma el arranque local. No certifica el disparo de etiquetas ni la recepción de eventos. Si el sitio ya tiene GTM, verificá el ID instalado antes de copiar otro fragmento. Este proceso no modifica el hosting.

## 4. Elegí dónde usarlo

### Claude Desktop

Abrí Claude una vez y cerralo completamente. En el último paso desplegá **Claude Desktop** y elegí **Agregar a Claude y guardar respaldo** en Mac o Windows. Volvé a abrir la app y creá un chat nuevo. Activá únicamente la conexión que querés probar. Si ya hay otra con el mismo nombre, el asistente conserva la anterior. Otros clientes locales pueden integrar las entradas de `mcpServers` de `mcp.json` respetando su formato.

### ChatGPT

1. Desplegá **ChatGPT**. Cada línea de comando corresponde a un servidor. Si elegiste ambos, Ads aparece primero y medición después.
2. Seguí la [guía de túneles de OpenAI](https://developers.openai.com/api/docs/guides/secure-mcp-tunnels). Creá un túnel privado por servidor para el espacio autorizado. Configurá el cliente oficial con su ID, su clave de proyecto y el comando mostrado como `MCP_COMMAND`. El asistente no gestiona esa clave.
3. Con el cliente conectado, agregá el servidor MCP en ChatGPT mediante **Túnel** y seleccioná el ID correspondiente. Estas conexiones locales no implementan OAuth adicional del MCP. Limitá el acceso al túnel a usuarios autorizados. Cualquier persona con acceso podría usar el perfil de Google conectado. Empezá con solo lectura.
4. Dejá la computadora y el cliente del túnel activos mientras lo uses.

### Primera prueba

Pedí “Mostrame el resumen de la cuenta de Ads seleccionada, sin cambios”, “Listá las cuentas de Tag Manager” o “Preguntame qué propiedad de GA4 usar y consultá sus eventos en tiempo real”. Revisá la cuenta antes de cualquier operación.

## Privacidad, errores y desinstalación

- El asistente muestra la carpeta privada `~/google-mcp-…`. Los archivos de autorización contienen secretos en texto plano protegidos por permisos locales. No los subas a GitHub, chats ni carpetas compartidas. El archivo `mcp.json` contiene comandos y rutas locales.
- Si falla la instalación, revisá Python, venv, pip, conexión y espacio disponible. Si Google deniega el acceso, comprobá usuario, API, permisos y proyecto. Si falló una conexión porque elegiste otra cuenta, pulsá **Reiniciar el permiso pendiente** y volvé a conectar. Eso solo quita el permiso incompleto de este perfil local. Si la conexión ya se completó con una cuenta incorrecta, cerrá el asistente y creá otro perfil. Revocar en Google es una acción separada. No recargues la página durante la configuración.
- **Cerrar el asistente** detiene la página local. El perfil permanece en disco. Una instalación interrumpida también puede dejar una carpeta parcial.
- Para retirarlo, detené el túnel, quitá solo las entradas correspondientes del cliente y cerralo. Identificá la carpeta por la ruta de `launch.py` en la configuración. Conservá la auditoría si la necesitás y eliminá solo ese perfil. Revisá [las conexiones de Google](https://myaccount.google.com/connections) antes de revocar permisos que puedan usar otras instalaciones.
- La instalación manual, el monitoreo y Data Manager tienen su [guía separada](COMMUNITY_QUICKSTART.md). El asistente no programa tareas ni publica contenedores.
