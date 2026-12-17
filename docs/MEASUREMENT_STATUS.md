# Instalación comunitaria y monitoreo local

Candidato del 17 de diciembre de 2026. Cada instalación usa su proyecto de Google Cloud, su OAuth y sus propios límites. Funciona sin una base central de la agencia. Los ejemplos usan identificadores ficticios.

## 1. Elegí los módulos

- Ads se instala siguiendo [ChatGPT](CHATGPT.md) o [Claude Desktop](CLAUDE_DESKTOP.md). Para editar campañas revisá [el circuito de aprobación](EDITING_CAMPAIGNS.md).
- Measurement Ops es otro servidor stdio. Cada entorno resuelve su propia versión de FastMCP. Instalar Ads por sí solo no instala Measurement.
- Los monitores son comandos locales opcionales. No necesitan un chat abierto. Ninguna tarea se instala por defecto.

Desde la raíz del candidato, en macOS o Linux, con Python 3.12 y dos entornos nuevos, ejecutá lo siguiente.

```sh
umask 077
python3.12 -m venv "$HOME/.venvs/community-ads"
python3.12 -m venv "$HOME/.venvs/community-measurement"
"$HOME/.venvs/community-ads/bin/python" -m pip install -e '.[dev,auth]'
"$HOME/.venvs/community-measurement/bin/python" -m pip install -e './suite/measurement_ops[dev,oauth,web]'
"$HOME/.venvs/community-ads/bin/python" scripts/validate_local.py
(cd suite/measurement_ops && PATH="$HOME/.venvs/community-measurement/bin:$PATH" python scripts/validate_local.py)
```

El segundo validador requiere PHP CLI para verificar el plugin opcional de WordPress. Para la auditoría web con navegador instalá también Chromium con el Playwright de Measurement. Las lecturas de las API no necesitan navegador.

En Claude Desktop agregá una entrada bajo `mcpServers` con nombre `measurement-read`, comando absoluto correspondiente a `$HOME/.venvs/community-measurement/bin/mkt-measurement-ops` y argumentos vacíos. Expandí HOME a la ruta real. Mantené el túnel de Ads separado. La integración de Measurement en ChatGPT requiere su propio transporte compatible y queda sin certificar.

## 2. Acceso a los datos

1. Habilitá Google Ads API y verificá el nivel del **proyecto dueño del cliente OAuth**. Test sirve para cuentas de prueba. Para producción solicitá Explorer, Basic o Standard. El developer token se retiró el 9 de septiembre de 2026. Dejá vacío el campo heredado. Si aparece CLOUD_PROJECT_NOT_APPROVED_FOR_PRODUCTION revisá ese proyecto antes de regenerar OAuth.
2. Para Measurement activá Tag Manager API, Analytics Admin API y Analytics Data API. Seguí [OAuth local](../suite/measurement_ops/docs/OAUTH_READONLY_SETUP.md) y [prueba de lectura](../suite/measurement_ops/docs/E2E_READONLY_RUNBOOK.md) dentro de su entorno.
3. Verificá la correspondencia del dominio, contenedor, flujo y propiedad por instalación. El MCC de Ads no restringe por sí solo GTM o GA4. Usá identidades de Google limitadas a los recursos autorizados. Al dar de baja una cuenta, quitá su plan, excluila en Ads, reiniciá los perfiles para renovar el alcance y revisá por separado los permisos en Google.
4. No subas perfiles, informes locales, tokens ni bases a Git. Limitá los permisos a tu usuario. Evitá proporcionar al cliente MCP acceso a la terminal del operador.

## 3. Cambios controlados de GTM

Usá un contenedor de prueba con una versión ya publicada. Este flujo exige una versión a la cual volver. El alta del primer contenedor en blanco queda fuera del flujo. Los permisos de escritura y publicación requieren una autorización independiente. El asistente de lectura no genera el token de edición.

- Configurá únicamente en el perfil de operador las variables GTM_WRITER_CLIENT_ID, GTM_WRITER_CLIENT_SECRET y GTM_WRITER_REFRESH_TOKEN. El grant necesita tagmanager.readonly, tagmanager.edit.containers y tagmanager.edit.containerversions. Para publicar necesita también tagmanager.publish. Cada scope lleva el prefijo `https://www.googleapis.com/auth/`. Usá un cliente OAuth específico y un almacén local de secretos.
- Habilitá GTM_ENABLE_WRITES y GTM_ENABLE_PREVIEW en el perfil de pruebas. Reservá GTM_ENABLE_PUBLISH para la publicación autorizada. Mantené la misma base MEASUREMENT_OPS_DB para servidor y operador. Los tres interruptores arrancan apagados.
- Registrá el sitio, ejecutá start_measurement_job y creá un workspace aislado mediante create_job_workspace. Revisá los cambios que propone recommend_job_installation. Una auditoría web puede generar tráfico.
- Para corregir recursos existentes usá edit_measurement_entity con confirm=false y el ID de recurso. Los tipos admitidos son event (nombre de evento GA4), link (URL HTTPS literal de un filtro equals o startsWith) y constant (ID de medición del flujo registrado). Revisá el valor anterior y el nuevo, el destino y los recursos dependientes. Para aplicar al workspace repetí con expected_fingerprint y confirm=true. No acepta JSON arbitrario.
- Resolvé requisitos manuales, ejecutá prepare_gtm_job y verificá en Tag Assistant el disparo, el consentimiento y la ausencia de duplicados. Registrá los controles con record_preview_verification. Ejecutá create_measurement_version y compará la versión completa en GTM. La comprobación del navegador es una declaración del operador.
- approve_measurement_job devuelve la instrucción. En la terminal privada, ejecutá `measurement-release approve JOB_ID` y escribí la frase solicitada. Recién entonces publish_measurement_job con confirm=true puede publicar la versión aprobada. Verificá en producción y contrastá GA4. No publiques en paralelo desde otra herramienta.
- Para volver a la versión anterior ejecutá `measurement-release rollback JOB_ID` y revisá la frase. Se bloquea ante cambios de versión activa. Si hay un fallo ambiguo, verificá la versión en vivo antes de reintentar. El control previo y la publicación remota son operaciones distintas. Jobs de un borrador anterior sin fingerprint requieren nueva revisión desde un workspace nuevo.

## 4. Auditoría diaria sin escrituras

Guardá un JSON privado fuera del repositorio, por ejemplo en ~/.config/ads-audit/plan.json. Cada clave es una cuenta cliente de diez dígitos, con umbrales propios en su moneda.

```json
{"1234567890":{"currency":"USD","daily_limit":"100","zero_conversion_floor":"20"}}
```

El perfil ads.env debe contener credenciales propias, GOOGLE_ADS_MCP_READ_ONLY=true, GOOGLE_ADS_MCP_REQUIRE_CUSTOMER_ALLOWLIST=true y una lista explícita o un MCC autorizado. Desactivá todas las autoaprobaciones. El plan enumera únicamente clientes vigentes. Un alta en el MCC no agrega cuentas al monitor.

```sh
export GOOGLE_ADS_MCP_ENV_FILE="$HOME/.config/ads-audit/ads.env"
"$HOME/.venvs/community-ads/bin/google-ads-monitor" "$HOME/.config/ads-audit/plan.json"
"$HOME/.venvs/community-measurement/bin/measurement-monitor" 111 222 333 --tag 4 --event generate_lead
```

Ads consulta ayer según la zona de cada cuenta. Compara el gasto con un umbral diario de aviso y señala campañas con gasto suficiente sin conversiones. Considerá la demora de atribución. No cambia pujas ni limita el gasto. Measurement recibe cuenta GTM, contenedor y propiedad GA4 numéricos, con --tag y --event repetibles. Comprueba la versión publicada y el volumen de los últimos tres días completos. La falta de eventos también puede deberse a poco tráfico. Una señal agregada no demuestra qué etiqueta disparó.

Para programar, creá la carpeta privada de salida y probá los comandos manualmente. Ejemplo opcional para crontab en un equipo encendido, con el perfil y los IDs sustituidos. Se conserva el último resultado local. Conectá las salidas a un supervisor propio si necesitás notificaciones.

```cron
10 9 * * * umask 077 && GOOGLE_ADS_MCP_ENV_FILE="$HOME/.config/ads-audit/ads.env" "$HOME/.venvs/community-ads/bin/google-ads-monitor" "$HOME/.config/ads-audit/plan.json" > "$HOME/.config/ads-audit/ads.json"
20 9 * * * umask 077 && "$HOME/.venvs/community-measurement/bin/measurement-monitor" 111 222 333 --tag 4 --event generate_lead > "$HOME/.config/ads-audit/measurement.json"
```

Con salida JSON, 0 indica normalidad, 1 revisión y 2 datos incompletos o error. Si falta JSON válido, tratá la corrida como fallida. Los procesos GTM con el mismo directorio personal espacian solicitudes 4,1 segundos. Otros equipos que usan el mismo proyecto comparten la cuota y necesitan coordinación aparte.

## Compatibilidad y límites

- [Versiones de Ads](https://developers.google.com/google-ads/api/docs/sunset-dates) y [acceso por proyecto](https://developers.google.com/google-ads/api/docs/api-policy/access-levels). La v26 sigue vigente. No fuerces v27 antes de probar la migración.
- [Histórico](https://developers.google.com/ads/blog/posts/2026/05/new-data-retention-policy-for-google). Para intervalos de Ads anteriores a 37 meses usá meses, trimestres o años completos. GA4 puede recortar métricas publicitarias diarias.
- [Conversiones offline](https://developers.google.com/google-ads/api/docs/conversions/upload-offline). Para implementaciones nuevas de conversiones de clic offline y mejoradas de leads, usá Data Manager API. Usá [upload_conversion_data_manager](COMMUNITY_QUICKSTART.md) para eventos de origen web. Las herramientas antiguas de carga solo cubren integraciones elegibles.
- [Cuotas GTM](https://developers.google.com/tag-platform/tag-manager/api/v2/limits-quotas) y [publicación por fingerprint](https://developers.google.com/tag-platform/tag-manager/api/reference/rest/v2/accounts.containers.versions/publish).
- Validación offline separada en ambos entornos. Sigue pendiente la prueba autorizada de edición, publicación y restauración en un contenedor descartable, y de ambos monitores con datos de prueba. No usar cuentas de terceros para certificar una release.
