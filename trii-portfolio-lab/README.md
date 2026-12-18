# trii-portfolio-lab

**¿Cuánto cambiaría tu cartera en pesos si se movieran la bolsa colombiana, la estadounidense y el dólar al mismo tiempo?**

Portfolio Lab permite explorar las tres variaciones por separado y combinarlas. La demo funciona sin una cuenta, conexión a internet, instalaciones ni claves de IA. Proyecto independiente de trii. Todos los emisores, saldos y precios de la demo son ficticios.

![Efecto del mercado colombiano, el estadounidense y la tasa de cambio en una cartera de ejemplo](docs/scenario.svg)

## Prueba en un minuto

1. Extrae el ZIP y abre [DEMO.html](DEMO.html) en un navegador moderno. Si estás en GitHub, descarga el archivo y ábrelo localmente.
2. Selecciona **Caída conjunta**. El panel debe pasar de COP 15.200.000 a COP 13.022.900.
3. Mueve únicamente el control del dólar. Observa que el efectivo en USD también cambia de valor en pesos.
4. Filtra las posiciones por moneda o instrumento. Usa **Restablecer** para volver al valor base.

El panel incluye exposición en USD, distribución por tipo de activo, concentración en las tres mayores posiciones y atribución del cambio. La hora de corte identifica una foto de la cartera. Este ejercicio no estima rendimientos futuros.

## Estado de la versión 0.1.0

| Función | Estado |
| --- | --- |
| Panel interactivo en un único HTML | Funciona sin conexión |
| CSV propio y cálculos por terminal | Implementados con la biblioteca estándar de Python |
| Cliente OAuth y catálogo de herramientas MCP | Probados con un proveedor simulado |
| Lectura de posiciones desde trii | Experimental. Requiere compatibilidad del servidor y un mapa local revisado |
| Operaciones, depósitos y retiros | Fuera del alcance |

La prueba de integración usa el SDK de MCP con datos sintéticos. **Falta validar contra una cuenta real de trii.** El proyecto no incluye nombres de herramientas de trii supuestos ni credenciales. Para evaluar la compatibilidad sigue [la guía MCP](docs/MCP.md).

## Usar un CSV propio

Usa Python 3.11 o posterior. Ejecuta los comandos desde la carpeta que contiene este README. En Windows puedes reemplazar `python` por `py -3.12` si usas el iniciador de Python.

Primero genera un informe con los datos del ejemplo.

```bash
python -m trii_lab report examples/demo.csv --usd-cop 4000 --as-of 2026-01-12T16:00:00-05:00
```

Abre `private/report.html`. Para usar tus datos, copia [examples/demo.csv](examples/demo.csv) a `private/cartera.csv`, reemplaza sus filas y ejecuta el mismo comando con la nueva ruta, tu tasa y tu fecha de corte. El informe anterior se reemplaza tras una ejecución correcta. Usa una carpeta local que no se sincronice con servicios públicos.

| Campo | Formato |
| --- | --- |
| symbol | Identificador único por mercado y moneda. Ejemplo `DEMO-CO` |
| name | Nombre legible, sin datos personales |
| kind | `equity` para acciones, `fund` para fondos o `cash` para efectivo |
| market | `CO` o `US`. Determina qué variación de acciones se aplica |
| currency | `COP` o `USD`. Determina la conversión de moneda |
| units | Cantidad positiva. Para caja, saldo en su moneda |
| price | Precio por unidad en la moneda de cotización. Para caja, 1 |

El CSV debe usar UTF-8, separador de coma, punto decimal, sin separador de miles y la cabecera exacta del ejemplo. Consolida lotes repetidos. Se admiten hasta 2.000 posiciones positivas. Se excluyen cortos, deuda y derivados. Los saldos cero deben omitirse. Asegúrate de que la valoración y el dólar correspondan al mismo corte. El programa no descarga precios ni verifica su antigüedad.

### Reproducir un escenario en la terminal

```bash
python -m trii_lab stress examples/demo.csv --usd-cop 4000 --as-of 2026-01-12T16:00:00-05:00 --co -10 --us -15 --fx -10
```

Los tres cambios se expresan en puntos porcentuales enteros entre -50 y 50. La salida JSON usa importes en COP escritos como cadenas decimales. Los cambios de mercado se aplican primero. El dólar se aplica después a todos los valores en USD. Consulta [el método y los supuestos](docs/METODO.md).

## Arquitectura

```mermaid
flowchart TD
    A["CSV local"] --> D["Validación de posiciones"]
    B["MCP con OAuth"] --> C["Catálogo y mapa revisado"]
    C --> D
    E["Respuesta ficticia"] --> D
    D --> F["Cartera COP y USD"]
    F --> G["Escenario en Python"]
    F --> H["Panel HTML local"]
    H --> I["Escenarios interactivos"]
```

Se puede probar el adaptador sin conectarse a internet.

```bash
python -m trii_lab fixture
```

El resultado es `private/fixture.html`. La cartera simulada tiene el 40 % en acciones en USD. Con las acciones de EE. UU. en −15 %, el dólar en −10 % y el mercado local sin cambios, pasa de COP 10.000.000 a COP 9.060.000.

## Contribuir y publicar

- [Pruebas, estructura y preparación para GitHub](CONTRIBUTING.md)
- [Seguridad y privacidad](SECURITY.md)
- [Alcance del MCP y guía de conexión](docs/MCP.md)
- [Método, casos de prueba y trabajo pendiente](docs/METODO.md)

Antes de publicar, elige una licencia para el código si quieres autorizar su reutilización. No se incluye una licencia predeterminada. El proyecto no concede derechos sobre información de mercado ni utiliza la identidad gráfica de trii.
