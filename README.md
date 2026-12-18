[**Español**](README.md) · [English](README.en.md)

![Google Ads MCP · Alejandro José, Akela](docs/assets/akela-mcp.svg)

# Google Ads MCP

**Preguntale a Claude o ChatGPT qué pasa en tus campañas.** Revisá cuánto gastaste, qué búsquedas generaron conversiones y dónde conviene intervenir. Si habilitás la edición en Google Ads, podés revisar los cambios antes de confirmarlos.

> Compará los últimos 7 días completos con los 7 anteriores. Mostrame las tres campañas donde más subió el costo por conversión. Incluí gasto, conversiones y moneda. No cambies nada.

## v0.20.0 en pruebas · Vos aprobás cada cambio

**[Descargar para probar (.zip)](https://github.com/akelaonline/MCP-Google-Ads/archive/fefda0394e885678bcf60176c314538a9fbff93f.zip)** · [Guía de edición](https://github.com/akelaonline/MCP-Google-Ads/blob/fefda0394e885678bcf60176c314538a9fbff93f/docs/EDITORS.md) · [Seguimiento del desarrollo](https://github.com/akelaonline/MCP-Google-Ads/pull/24)

En Claude Desktop podés pedir una propuesta y revisar el cambio en una ventana de tu computadora. Si rechazás, cerrás el aviso o pasan 70 segundos, la operación se bloquea. Usá un equipo privado sin control de pantalla por agentes. Aprueba quien está frente a ese equipo.

| Servicio | Qué podés probar |
| --- | --- |
| Google Ads | Crear campañas pausadas y cambiar fechas, estado o presupuesto. |
| Tag Manager | Editar eventos, constantes de medición y enlaces compatibles en borradores. La publicación de una versión existente requiere permiso y aprobación aparte. |
| Analytics 4 | Renombrar propiedades y flujos, crear eventos clave o cambiar su recuento. |

**¿Ya lo tenías instalado?** Abrí el instalador de esta versión y elegí **Crear perfil con aprobación local**. Actualizar solo los paquetes conserva el lanzador anterior. Podés reutilizar tu cliente OAuth de escritorio. En **Acceso**, elegí qué editar y autorizá en Google. Para probar, dejá activos solo los nuevos editores en Claude.

### Instalar con Claude Code

Copiá este bloque en una sesión local de Claude Code. Si preferís hacerlo a mano, abrí `Instalar.command` en Mac o `Instalar.cmd` en Windows.

```text
Prepará Google MCP Community v0.20.0 en una carpeta nueva.
Repositorio https://github.com/akelaonline/MCP-Google-Ads
Descargá la rama feature/supervised-editors-020 y verificá el commit
fefda0394e885678bcf60176c314538a9fbff93f
Usá ese commit exacto. Conservá mis instalaciones y permisos actuales.
Revisá los requisitos y abrí el asistente local. Guiame para crear un
perfil independiente con aprobación local en Claude Desktop.
Yo voy a ingresar las credenciales, autorizar en Google y elegir los permisos.
No leas ni copies secretos. No controles el diálogo de aprobación.
No modifiques datos de Google ni publiques nada.
```

Al terminar, cerrá la sesión de Code, reiniciá Claude Desktop y pedí una consulta de lectura. El conector local de Claude arranca sin dejar abierta la Terminal del instalador. Antes de usar datos reales, probá rechazar un cambio en un recurso de prueba.

## Versión estable · v0.18.1

**[Descargar el asistente v0.18.1 (.zip)](https://github.com/akelaonline/MCP-Google-Ads/archive/refs/tags/v0.18.1.zip)** · [Guía paso a paso](docs/INICIO.md) · [Instalación manual de Ads](MANUAL.md)

El ZIP incluye Google Ads, Tag Manager y Analytics 4. [Notas de la versión](https://github.com/akelaonline/MCP-Google-Ads/releases/tag/v0.18.1). Para usar el asistente, descargá el ZIP de arriba. **Code → Download ZIP** de la rama principal contiene la instalación manual.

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
| Tag Manager | Revisar qué activador dispara una etiqueta y a dónde envía datos | Solo lectura |
| Analytics 4 | Identificar el flujo web y consultar eventos recientes | Solo lectura |

El MCP es un programa que corre en tu computadora. El cliente de IA le pide datos y el programa consulta las API de Google con tus permisos. Tus autorizaciones se guardan localmente. El proveedor de IA puede recibir los resultados de las consultas. **Nunca pegues claves, tokens ni archivos de credenciales en un chat o en un issue.**

## Antes de editar

Probá primero en una cuenta de prueba. Pedí una propuesta con cuenta, campaña, valor actual y valor nuevo. Revisá si el presupuesto es compartido y confirmá únicamente la acción que querés aplicar. [Cómo funcionan los permisos y la auditoría](docs/SAFETY.md).

## Autor y comunidad

Soy **[Alejandro José · Akela](https://github.com/akelaonline)**. Hice este proyecto para resolver una tarea cotidiana de agencia. Cuando cambia el costo por conversión, quiero encontrar la campaña que explica el cambio y revisar los números antes de tocar el presupuesto.

[Ejemplos](docs/EXAMPLES.md) · [Herramientas](docs/TOOLS.md) · [Cambios](CHANGELOG.md) · [Contribuir](CONTRIBUTING.md) · [Reportar un problema](https://github.com/akelaonline/MCP-Google-Ads/issues/new) · [Licencia MIT](LICENSE)

[MKT Marketing Digital](https://mktmarketingdigital.com) · [Marketing Digital Experience](https://marketingdigitalexperience.com) · [Instagram](https://www.instagram.com/akelaonline/) · [X](https://x.com/akelaonline) · [Contacto](mailto:alejandro@mktmarketingdigital.com)
