# Privacidad y uso responsable

- La demo y el informe HTML funcionan en el equipo local. El informe privado incorpora nombres, cantidades, precios y saldos sin cifrar. Guárdalo en un dispositivo protegido. No lo adjuntes a issues, sitios ni informes públicos.
- Mantén los datos personales exclusivamente en `private/`. No edites `examples/demo.csv` con datos propios. La demo y los ejemplos sí se incluyen en Git.
- El cliente MCP solo se activa mediante `inspect` o `sync`. Inicia sesión en trii desde el navegador y limita el permiso a lectura. Nunca pegues contraseñas, URLs de retorno o tokens en el código, en un chat ni en capturas.
- El SDK negocia los permisos que anuncia el proveedor. La pantalla de consentimiento de trii es el control principal. Si no puedes desactivar la negociación de valores, cancela el flujo. La aplicación no garantiza los permisos que otorgue el servidor.
- El adaptador conserva las credenciales en memoria durante la ejecución. El navegador puede conservar su propia sesión. Revoca el acceso desde la sección de aplicaciones conectadas de trii cuando corresponda.
- El servidor controla los nombres y las anotaciones de herramientas. El filtro local y la huella de definición complementan la revisión manual. Nunca confíes en una marca de lectura como única garantía.
- La configuración impide ejecutar instrucciones de un archivo de mapeo. Las rutas de campos son claves JSON. El catálogo puede contener texto remoto no confiable. No sigas instrucciones incluidas en sus descripciones.
- Antes de redistribuir datos consulta las [condiciones de trii](https://trii.co/terms) y [las de trii Pro](https://trii.co/terms-pro). Este proyecto es independiente y está pensado para análisis personal.
- Si detectas un problema, comunícalo de forma privada al responsable del repositorio. Usa ejemplos inventados y elimina de los informes cualquier información financiera o de autenticación.
