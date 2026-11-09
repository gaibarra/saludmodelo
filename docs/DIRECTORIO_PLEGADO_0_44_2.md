# Directorio escolar y filtro de programa · 0.44.2

Publicado el 03/11/2026 con autorización expresa. Incluye tabla inicialmente cerrada al entrar/cambiar escuela y botones Consultar/Ocultar tabla de registros.

Filtro Programa académico con Todos los programas y opciones reales de los registros académicos de la escuela, ordenadas en español. Los códigos importados se conservan sin inventar nombres. El listado de opciones incluye todas las páginas y no desaparece cuando otra combinación no arroja resultados. Seleccionar un programa filtra en backend antes de paginar, junto con búsqueda, estado y tipo; vuelve a la página 1. Limpiar búsqueda restablece los cuatro filtros. Sin programa seleccionado también permanecen visibles los colaboradores sin registro académico. Elegir un programa muestra sólo personas con registro académico en ese programa y escuela.

API escolar existente ampliada con parámetro program y lista programs en la respuesta paginada. Permisos intactos; no se consulta información de otra escuela. Sin nuevas tablas/migraciones ni modificaciones de alumnos. Aporte parcial a ODO-OBJ-09/11; no completa alcance clínico ni validación institucional.

Esta ampliación sustituye el alcance de publicación sólo frontend propuesto inicialmente: requiere backend y frontend, con respaldo e interrupción propia, autorización específica según AGENTS.md. Conservar worker y demás aplicaciones. Reversión mediante imágenes anteriores sin restaurar bases ni perder registros. Compilación de publicación explícita SALUD_DEMO_BUILD=1 BACKEND_URL=http://backend:8000 aprobada.

Verificación: 30 pruebas de cuentas y perfiles en Django/PostgreSQL aislado aprobadas, incluyendo combinación de filtros, opciones estables sin resultados y separación escolar; check, ausencia de migraciones y validación OpenAPI correctos. Build Next.js/TypeScript aprobado.

Publicación completada: paquete `deploy/demo/runtime/releases/0.44.2-20261103T120656Z`. Respaldos previo/pausado/archivos privados conservados, recuperación ensayada (9,793 registros/51 tablas), sin migraciones. HTTPS autenticado verifica directorio cerrado al entrar y recargar, filtro y limpieza en Salud (772 cuentas, CAD/EDC/LFR/NUT/PXX) y Odontología (598 cuentas, CDX), móvil y cierre de sesión. Sin modificaciones operativas. Veintiún contenedores protegidos intactos, incluido worker.
