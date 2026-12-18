[**Español**](README.md) · [English](README.en.md)

![Google Ads MCP · Alejandro José, Akela](docs/assets/akela-mcp.svg)

# Google Ads MCP

**Preguntale a Claude o ChatGPT qué pasa en tus campañas.** Revisá cuánto gastaste, qué búsquedas generaron conversiones y dónde conviene intervenir. Si habilitás la edición en Google Ads, podés revisar los cambios antes de confirmarlos.

> Compará los últimos 7 días completos con los 7 anteriores. Mostrame las tres campañas donde más subió el costo por conversión. Incluí gasto, conversiones y moneda. No cambies nada.

**[Descargar el asistente de prueba (.zip)](https://github.com/akelaonline/MCP-Google-Ads/archive/refs/heads/feature/supervised-editors-020.zip)** · [Guía paso a paso](docs/INICIO.md) · [Instalación manual de Ads](MANUAL.md)

El ZIP incluye Google Ads, Tag Manager y Analytics 4. Es la **v0.20.0 en pruebas**. [Cómo habilitar la aprobación local](docs/EDITORS.md). Para usar el asistente, descargá el ZIP de arriba. **Code → Download ZIP** de la rama principal contiene la instalación manual.

## Primera conexión

1. **Descomprimí el ZIP.** Necesitás [Python 3.11 o superior](https://www.python.org/downloads/), Internet y unos 2 GB libres.
2. **Abrí el instalador.** En Mac, `Instalar.command`. En Windows, `Instalar.cmd`. En Linux, ejecutá `python3 -I scripts/community_wizard.py` desde la carpeta. Dejá abierta la Terminal.
3. **Elegí los servicios.** Para empezar con campañas alcanza con Google Ads. Cuando aparezca la página de Google, elegí **Es mi primera vez** o **Ya tengo un cliente OAuth**.
4. **Conectá tu cuenta.** Usá el cliente OAuth de tipo **Aplicación de escritorio** de tu proyecto o empresa. Autorizá en Google, elegí la cuenta correcta y pulsá **Verificar conexión**. Empezá en solo lectura.
5. **[Conectá Claude Desktop o ChatGPT](docs/INICIO.md#conectar-el-asistente-de-ia)** y pedí el nombre, la moneda y la zona horaria de la cuenta. Comprobá que coincidan antes de analizar campañas.

¿Ya lo usabas? [Actualizar o recuperar una instalación](docs/INICIO.md#si-ya-lo-usabas) · [Configurar un equipo](docs/INICIO.md#si-trabajás-en-equipo) · [Resolver problemas](docs/INICIO.md#si-algo-falla)

## Qué podés hacer

| Servicio | Ejemplo | Acceso en el asistente |
| --- | --- | --- |
| Google Ads | Comparar campañas, buscar gasto sin conversiones y proponer cambios de presupuesto | Lectura inicial. Edición opcional con confirmación |
| Tag Manager | Revisar qué activador dispara una etiqueta y a dónde envía datos | Opcional · editar borradores y autorizar publicación por separado |
| Analytics 4 | Identificar el flujo web y consultar eventos recientes | Opcional · cambiar nombres y gestionar eventos clave |

El MCP es un programa que corre en tu computadora. El cliente de IA le pide datos y el programa consulta las API de Google con tus permisos. Tus autorizaciones se guardan localmente. El proveedor de IA puede recibir los resultados de las consultas. **Nunca pegues claves, tokens ni archivos de credenciales en un chat o en un issue.**

## Antes de editar

Probá primero en una cuenta de prueba. Pedí una propuesta con cuenta, campaña, valor actual y valor nuevo. Revisá si el presupuesto es compartido y confirmá únicamente la acción que querés aplicar. [Cómo funcionan los permisos y la auditoría](docs/SAFETY.md).

## Autor y comunidad

Soy **[Alejandro José · Akela](https://github.com/akelaonline)**. Hice este proyecto para resolver una tarea cotidiana de agencia. Cuando cambia el costo por conversión, quiero encontrar la campaña que explica el cambio y revisar los números antes de tocar el presupuesto.

[Ejemplos](docs/EXAMPLES.md) · [Herramientas](docs/TOOLS.md) · [Cambios](CHANGELOG.md) · [Contribuir](CONTRIBUTING.md) · [Reportar un problema](https://github.com/akelaonline/MCP-Google-Ads/issues/new) · [Licencia MIT](LICENSE)

[MKT Marketing Digital](https://mktmarketingdigital.com) · [Marketing Digital Experience](https://marketingdigitalexperience.com) · [Instagram](https://www.instagram.com/akelaonline/) · [X](https://x.com/akelaonline) · [Contacto](mailto:alejandro@mktmarketingdigital.com)
