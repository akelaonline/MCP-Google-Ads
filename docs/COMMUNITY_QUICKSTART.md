# Probar la suite comunitaria

[Abrir la guía del asistente gráfico experimental](ASISTENTE.md) para conectar servicios desde el navegador local.

Requisitos para macOS o Linux: Python 3.11 o posterior con venv, Git y conexión a Internet para descargar paquetes. Reservá unos 2 GB libres para la instalación y archivos temporales. El instalador usa entornos aislados. No modifica los archivos de ChatGPT ni Claude, no activa tareas y no solicita claves.

## 1. Instalá y probá sin cuentas

Mientras el PR esté en revisión, usá una carpeta nueva y la rama del candidato. Revisá el código antes de instalar.

```sh
git clone --branch community/measurement-monitor https://github.com/akelaonline/MCP-Google-Ads.git "$HOME/google-mcp-candidate"
cd "$HOME/google-mcp-candidate"
python3 scripts/community_setup.py
```

Esperá **Demo OK**. La demo usa SQLite temporal, el cliente GTM v2 con transporte simulado y un informe ficticio de GA4. Ensaya un cambio de nombre de evento, vista previa, aprobación, publicación de la versión 5 y restauración de la 4. No usa credenciales, navegador ni clientes reales. Para repetirla ejecutá `"$HOME/.google-community-mcp/measurement/bin/measurement-demo"`. Para reinstalar elegí otra carpeta con `--prefix`. Ante un error de espacio verificá también el volumen temporal. El instalador conserva lo que ya existía.

## 2. Elegí qué conectar

- [Google Ads y perfiles privados](INSTALL_CLIENTS.md). Si ya instalaste con el paso 1, usá $HOME/google-mcp-candidate como carpeta de código y $HOME/.google-community-mcp/ads como entorno Python. Omití el segundo clon y la instalación de paquetes. Creá los perfiles privados indicados por la guía.
- [ChatGPT por túnel](CHATGPT.md) y [Claude Desktop](CLAUDE_DESKTOP.md). Conservá una base propia por perfil. Empezá con solo lectura.
- [GTM y GA4](MEASUREMENT_STATUS.md). Usá $HOME/.google-community-mcp/measurement como entorno. Para instalar el navegador opcional ejecutá `"$HOME/.google-community-mcp/measurement/bin/playwright" install chromium`. La demo no lo requiere.

### Si ya tenés un sitio

El laboratorio del apartado 6 es opcional. Para revisar una URL pública con Measurement Ops y Chromium, pedí:

> Usá audit_site_url con mi URL y max_pages=1. Mostrame los contenedores observados y cualquier ambigüedad. No cambies etiquetas, no publiques ni instales nada.

La auditoría abre la página y podría registrar una visita. Para este paso alcanza la URL. No hace falta registrar el sitio, autorizar Google ni dar acceso al hosting. La administración por API requiere permisos sobre los recursos elegidos. Podés registrar el dominio con register_site usando solo key y domain. Los valores predeterminados son other y manual.

- **Un script observado**. Revisá el ID y reutilizá la instalación existente. La presencia del script no acredita que GA4 reciba eventos.
- **Varios contenedores o posible duplicación**. Revisá el propósito de cada uno antes de elegir. El cargador clásico y el script que inserta pueden corresponder a un único contenedor.
- **Solo código en línea, solo iframe o sin detección**. Revisá consentimiento, integraciones nativas, carga diferida y dominios propios. No agregues código por defecto.
- **Instalación inicial confirmada**. Usá la integración del CMS o pedí gtm_get_web_snippet con account_id y container_id numéricos y expected_public_id de tipo GTM-. Esta consulta de lectura obtiene el fragmento oficial de un contenedor web. No lo instala. site_deployment_plan ofrece instrucciones generales para plataformas sin adaptador.

## 3. Consultá históricos

Pedí a tu asistente «Usá get_campaign_history para el año calendario 2022, con granularity auto. Agrupá los resultados por campaña y mes, indicando moneda». La herramienta consulta la zona horaria de la cuenta. Para intervalos anteriores a 37 meses usa resolución mensual en todo el informe y exige meses completos. Rechaza pedidos de días antiguos o períodos fuera de 11 años. Conserva el intervalo solicitado. El GAQL libre sigue siendo literal, sin reescrituras. [Política de Google](https://developers.google.com/ads/blog/posts/2026/05/new-data-retention-policy-for-google).

## 4. Conversiones opcionales de origen web

Para nuevas cargas de clics offline y leads mejorados usá upload_conversion_data_manager. Habilitá Data Manager API en tu proyecto. Configurá GOOGLE_ADS_DATA_MANAGER_PROJECT_ID y GOOGLE_ADS_DATA_MANAGER_REFRESH_TOKEN en el perfil editor privado con el cliente OAuth de esa instalación y el alcance https://www.googleapis.com/auth/datamanager. Verificá get_data_manager_configuration. El estado configurado solo comprueba la presencia de parámetros.

- Elegí la cuenta autorizada propietaria de una acción UPLOAD_CLICKS habilitada. La herramienta recibe un evento por solicitud. Indicá ID opaco y estable de transacción, hora ISO con zona, valor, moneda y un GCLID, GBRAID o WBRAID, o identificadores de contacto normalizados localmente y convertidos a SHA-256 hexadecimal. No pegues datos personales sin procesar en un chat. Los hashes también son sensibles.
- La política local exige ad_user_data_consent igual a CONSENT_GRANTED y una decisión explícita de personalización. Si carecés de consentimiento, detené el flujo. No inventes consentimientos para probar.
- La propuesta requiere confirmación manual incluso si hay autoaprobación. El modo predeterminado validate_only=true envía los datos a Google para validarlos al confirmar. Para una carga efectiva hace falta otra propuesta con validate_only=false y otra confirmación. La comprobación de la acción ocurre al confirmar.
- Un request_id acredita recepción. Revisá field_warning_count y get_data_manager_request_status antes de dar por procesado el evento. Si hubo una interrupción, conciliá antes de repetir. Reusar una transacción puede ajustar la conversión. Los métodos anteriores siguen disponibles para instalaciones elegibles. [Contrato de Google](https://developers.google.com/data-manager/api/reference/rest/v1/events/ingest).

## 5. Alertas diarias voluntarias

El directorio privado es $HOME/.google-community-mcp. Usá permisos 700 para la carpeta y 600 para cada archivo. Seleccioná uno o ambos controles.

- Ads requiere ads.env de lectura estricta y plan.json con cuentas y umbrales en su moneda. Ver [ejemplo del plan](MEASUREMENT_STATUS.md). Guardá en ads.env una ruta absoluta privada para GOOGLE_ADS_MCP_AUDIT_DB.
- Para Measurement habilitá OAuth de lectura con las rutas predeterminadas. Guardá un sites.json por instalación con los sitios autorizados. Sustituí los números de ejemplo por cuenta GTM, contenedor, propiedad GA4 y etiqueta de cada sitio.

```json
{"demo":{"account":"111","container":"222","property":"333","tags":["4"],"events":["generate_lead"]}}
```

Comprobá la selección sin llamadas a Google con `python3 "$HOME/.google-community-mcp/daily.py" --check`. Esto no prueba OAuth ni valida los umbrales. Cuando esté autorizado, ejecutá el mismo comando sin --check. El resultado local daily.json se reemplaza en cada corrida. Código 0 sin alertas, 1 revisar y 2 error o datos incompletos. Revisá fecha y código de salida. Ante un error previo a la ejecución puede quedar el reporte anterior.

Para programarlo en un equipo encendido, agregá una entrada en crontab con la ruta absoluta que devuelve `command -v python3`. Elegí este método o los comandos individuales, evitando duplicarlos.

```cron
10 9 * * * /usr/bin/python3 "$HOME/.google-community-mcp/daily.py" --notify
```

Las notificaciones de escritorio son opcionales y genéricas. Requieren una sesión gráfica con osascript en Mac o notify-send en Linux. Un cron sin sesión gráfica puede generar el informe aunque no aparezca el aviso. Verificá el primer día. Para detener el seguimiento quitá esa entrada. No se modifica el gasto ni se publica ninguna etiqueta desde los monitores.

## 6. Laboratorio permanente de QA para GTM y GA4

Desde la raíz del repositorio, con la instalación del paso 1, ejecutá la demo y solicitá un aviso de escritorio. Si elegiste otro prefijo, ajustá PY. Para una terminal sin escritorio omití --notify.

```sh
PY="$HOME/.google-community-mcp/measurement/bin/python"
LAB=suite/measurement_ops/scripts/community_lab.py
"$PY" "$LAB" --notify
```

La prueba local crea una sola vez ~/.google-mcp-community-qa/target.json con campos vacíos. Conserva tus valores al repetirla. Esperá la restauración simulada a la versión 4. El aviso «Community MCP» es una prueba. Verificá que aparezca en pantalla. El código de salida solo indica si el sistema aceptó la solicitud. No se programa ninguna tarea.

### Prueba opcional con recursos exclusivos de QA

1. Usá una identidad de Google dedicada con acceso únicamente a recursos de prueba. Creá un contenedor web GTM y una propiedad GA4, ambos con el nombre exacto **MCP Community QA**. Agregá un flujo web para un dominio de prueba bajo tu control. No hace falta instalar etiquetas ni generar visitas.
2. En el proyecto de Google Cloud de prueba habilitá Tag Manager API y Google Analytics Admin API. Configurá el consentimiento y un cliente OAuth de escritorio. Guardá el JSON del cliente como ~/.google-mcp-community-qa/desktop.json con permisos 600. Usá una carpeta privada real, sin enlaces simbólicos. No copies tokens de otra instalación.
3. Completá target.json conservando las comillas. account y container son los IDs numéricos de GTM. public_id comienza con GTM-. property y stream son los IDs numéricos de GA4. measurement_id comienza con G-. Revisá la selección antes de consultar. Los nombres se verifican después de leer los metadatos y por sí solos no garantizan el aislamiento.
4. Desde la misma terminal, autorizá una vez cada servicio con la identidad de prueba. Los permisos son de lectura y quedan dentro del directorio de QA. Para repetir la verificación usá solo la última línea.

```sh
"$PY" "$LAB" --authorize gtm
"$PY" "$LAB" --authorize ga4
"$PY" "$LAB" --check-google
```

La verificación lee tres recursos por ID y se detiene ante una discrepancia. No lista cuentas, consulta Ads, publica ni envía eventos. Confirma la identidad de los recursos. La recepción de eventos y la restauración real requieren pruebas independientes.

### Si aparece PermissionError después de autorizar ambos servicios

En la primera versión del laboratorio, la carpeta intermedia podía quedar con permisos 755. Si la carpeta de QA y sus subcarpetas son tuyas y no son enlaces simbólicos, corregí únicamente la carpeta intermedia y repetí la lectura. Conservá los dos permisos OAuth ya otorgados.

```sh
QA="$HOME/.google-mcp-community-qa"
DIR="$QA/.mkt-measurement-ops"
test -d "$QA" && test ! -L "$QA" && test -d "$DIR" && test ! -L "$DIR" &&
  chmod 700 "$DIR" && "$PY" "$LAB" --check-google
```
