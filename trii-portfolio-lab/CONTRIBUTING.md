# Desarrollo y preparación para GitHub

Los ejemplos y las pruebas usan datos sintéticos. Trata como privados los informes, las exportaciones, los catálogos y los datos del navegador.

## Estructura

| Ruta | Responsabilidad |
| --- | --- |
| trii_lab/portfolio.py | Validación y escenarios en Python |
| trii_lab/ui | Plantilla, estilos, cálculos interactivos y controles |
| trii_lab/report.py | Ensamblado del HTML y escritura local |
| trii_lab/remote.py | Inicio de sesión mediante el SDK y transporte HTTP |
| trii_lab/bridge.py | Catálogo, comprobaciones de lectura y mapeo |
| examples | Únicamente archivos ficticios versionables |
| tests | Pruebas Python, proveedor simulado y pruebas de JavaScript |
| private | Archivos locales excluidos de Git |

## Verificar cambios

Desde la raíz con Python 3.12 y Node.js 24, en un entorno virtual, ejecuta lo siguiente.

```bash
python -m pip install -r requirements-mcp.txt
python -m trii_lab demo
python -m unittest discover -s tests -v
node --test tests/ui.cjs
```

Para el panel y CSV no se requieren esas dependencias opcionales. Se puede ejecutar la suite básica de Python sin el SDK y se omitirán dos pruebas de integración. La autenticación de prueba usa HTTP simulado y un retorno local. Ninguna prueba necesita una cuenta ni inicia una sesión en trii. Las pruebas de la interfaz usan un DOM simulado y no comprueban la maquetación en cada navegador.

Al modificar el panel, regenera `DEMO.html` únicamente desde el CSV ficticio. Incluye código fuente y demo en el mismo cambio. Comprueba manualmente filtros, botones, impresión y tamaño móvil. El flujo de GitHub Actions está preparado para Linux y Windows.

## Publicación opcional

El ZIP contiene los archivos fuente, sin historial, autores preasignados ni remotos. La primera revisión es local. Comprueba antes de confirmar que tu identidad Git sea la deseada.

```bash
git init -b main
git add .
git status --short
git diff --cached --stat
git diff --cached --check
```

Revisa los archivos seleccionados. Solo cuando el contenido, la licencia y la visibilidad estén decididos, haz el primer commit. Si utilizas GitHub CLI autenticado, este ejemplo crea un repositorio privado en tu cuenta.

```bash
git commit -m "Add local COP and USD portfolio scenarios and experimental MCP reader"
gh repo create trii-portfolio-lab --private --source=. --remote=origin --push
```

El ZIP no ejecuta comandos de publicación. Si prefieres configurar el remoto en la web, crea un repositorio vacío y sigue las instrucciones de GitHub para conectar una carpeta existente. La lista permitida de .gitignore es intencional. Si añades nuevos módulos o documentación, actualízala para incluir únicamente las rutas que deseas compartir.
