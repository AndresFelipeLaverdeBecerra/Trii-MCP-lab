# Conectar y verificar el MCP de trii

El punto de partida es [la documentación de trii Colombia](https://trii.co/mcp) y su [servidor oficial](https://mcp.trii.ws/). El cliente de este proyecto apunta a `https://mcp.trii.ws/mcp` por Streamable HTTP. Usa OAuth con el navegador del sistema, retorno local en un puerto efímero de `127.0.0.1` y credenciales en memoria. Cada ejecución es independiente.

**Estado experimental.** Se han probado el cliente, la negociación OAuth y la lectura de una respuesta simulada. Falta comprobar que trii acepte el registro dinámico de este cliente, su URL de retorno y el formato de lectura admitido. La integración puede detenerse en cualquiera de esos pasos. El panel CSV y los ejemplos locales siguen funcionando.

## 1. Instalar las dependencias opcionales

En Windows, desde PowerShell y dentro del repositorio, ejecuta lo siguiente.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-mcp.txt
.\.venv\Scripts\python.exe -m trii_lab inspect
```

En macOS o Linux, desde la carpeta del repositorio, usa estos comandos.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-mcp.txt
.venv/bin/python -m trii_lab inspect
```

Usa en adelante el ejecutable de ese entorno virtual donde aparezca `python`. Es preferible una computadora personal con navegador local. El SDK se fija en la serie 1.x porque su API difiere de la de otras versiones.

## 2. Descubrir el catálogo

1. Verifica la dirección del servidor impresa en la terminal.
2. Cuando se abra el navegador confirma que estás en el flujo oficial de trii. Inicia sesión únicamente allí. Desmarca cualquier autorización para enviar órdenes. Si no puedes limitar permisos, cancela.
3. El comando `inspect` inicializa la sesión y recorre `tools/list`. Si el servidor permite descubrir herramientas antes de autenticarte, puede que el navegador no se abra. Un catálogo público no acredita acceso al portafolio.
4. Revisa `private/catalog.json` únicamente en tu equipo. El comando no llama a las herramientas de la cuenta. El catálogo puede contener esquemas, descripciones o parámetros que prefieras mantener privados. No lo subas a GitHub.

El cliente se detiene ante nombres duplicados, cursores repetidos o más de 50 páginas. Para cambiar permisos, revoca el acceso en **Apps conectadas** de trii y vuelve a conectar.

## 3. Decidir si es posible sincronizar

Para la versión 0.1, debe existir una herramienta de cartera que cumpla todas estas condiciones.

- Nombre y descripción claramente orientados a la lectura de posiciones.
- `annotations.readOnlyHint` igual a `true`, sin marca de acción destructiva.
- Invocación sin parámetros obligatorios. El cliente envía el objeto vacío.
- Respuesta `structuredContent` con una única lista completa de posiciones, incluidos los saldos que quieras representar.
- Campos compatibles con el contrato del [CSV](../README.md) sin inferir escalas, mercado, moneda ni significado del precio.

Las anotaciones las proporciona el servidor. Además de revisarlas, verifica los permisos de trii y el propósito de la herramienta. Si el esquema de salida no permite validar la semántica, espera a tener una descripción fiable o usa el CSV. No elimines las comprobaciones para forzar una lectura.

## 4. Vincular los campos

Copia [el mapa de ejemplo](../examples/mapping.json) a `private/mapping.json`. El ejemplo describe solo [una respuesta ficticia](../examples/response.json). Sustituye las cuatro propiedades mediante una revisión manual.

| Clave | Contenido esperado |
| --- | --- |
| tool | Nombre exacto de la consulta de cartera disponible |
| fingerprint | Huella del catálogo revisado. Si cambia, hay que revisar la nueva definición |
| rows | Ruta hacia la lista, relativa a structuredContent |
| fields | Siete rutas hacia los campos correspondientes, relativas a cada fila |

Las rutas admiten claves separadas por puntos, sin índices, expresiones ni código. El mapa actual renombra campos. No transforma códigos de monedas, no convierte centavos, no traduce tipos de activo y no combina respuestas. Si el servidor entrega solo texto, requiere argumentos, entrega identificadores no compatibles o pagina los resultados, prepara un CSV privado y documenta la diferencia con un ejemplo sintético.

## 5. Intentar una única consulta

Ajusta la fecha y la tasa a las de tu corte. Estos valores de ejemplo son ficticios. El parámetro `--reviewed` expresa que comprobaste el mapa. No activa permisos en trii.

```bash
python -m trii_lab sync --reviewed --usd-cop 4000 --as-of 2026-01-12T16:00:00-05:00
```

El cliente repite el descubrimiento, compara la huella y solicita únicamente la herramienta seleccionada con argumentos vacíos. El informe se genera en `private/report.html`. No se almacena la respuesta original. El HTML contiene los importes normalizados en texto legible. Los avisos sobre paginación cubren formatos comunes, no todas las convenciones posibles.

**Comprueba la integridad antes de usar el informe.** Compara los saldos por moneda, número de posiciones, cantidad y precio de cada activo con la aplicación. Verifica que el precio corresponda al corte y que ningún saldo falte o se contabilice dos veces. Si el comando falla y existe un informe previo, su contenido sigue correspondiendo a la ejecución anterior.

## Diagnóstico

| Síntoma | Acción |
| --- | --- |
| OAuth no inicia o falla la redirección | Comprueba que terminal y navegador estén en el mismo equipo. Si trii no acepta el cliente dinámico, usa el CSV |
| Catálogo vacío o diferente | Comprueba permisos y si la sesión está autenticada. No adivines nombres |
| Huella diferente | Revisa esquema y anotaciones con un nuevo inspect |
| Lectura bloqueada | Conserva las restricciones y comprueba si existe una consulta compatible |
| Respuesta parcial o sin estructura | Usa un extracto revisado y prepara una prueba sintética del formato necesario |

Referencias técnicas consultadas el 18 de diciembre de 2026

[SDK MCP para Python 1.29](https://pypi.org/project/mcp/1.29.0/), [descubrimiento y anotaciones](https://modelcontextprotocol.io/specification/latest/server/tools), [OAuth para aplicaciones nativas](https://www.rfc-editor.org/rfc/rfc8252.html).
