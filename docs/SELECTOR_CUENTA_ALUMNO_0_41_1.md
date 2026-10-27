# Cuenta del alumno: búsqueda integrada — 0.41.1

Solicitud del 26/10/2026. Cambio limitado al frontend de **Académico → Configurar núcleo académico → Registrar alumno → Cuenta del alumno**.

El campo permite escribir y elegir una cuenta. Las opciones se ordenan por el nombre mostrado (apellidos antes de nombres), con comparación alfabética española y desempate por ID. La búsqueda exige coincidencia de todas las palabras, sin distinguir mayúsculas ni acentos. Al enfocar se muestran las cuentas elegibles; si no hay coincidencias aparece «No se encontraron cuentas».

Se conservan los filtros existentes por institución y escuela y la exclusión de cuentas ya registradas como alumnos. El contrato `user` sigue enviando el ID de una cuenta elegida, no texto libre. El control usa semántica combobox/listbox, flechas, Enter, Escape, Tab y selección con ratón. Editar la búsqueda invalida la selección; cambiar de institución/escuela o guardar correctamente limpia el control. Un error de guardado conserva la selección, matrícula y programa. No se alteran otros selectores, API, roles ni esquema.

Validación: compilación Next.js/TypeScript, 14 pruebas académicas en PostgreSQL privado, comprobaciones Django/migraciones/OpenAPI y recorrido de navegador contra Django/PostgreSQL reales. El recorrido comprueba orden, búsqueda por varias palabras y acentos, selección explícita, teclado/ratón, estado vacío, aislamiento de escuela, exclusión de registrados, matrícula duplicada, conservación de campos, guardado y persistencia tras recargar. Los datos de ensayo se crean exclusivamente en una base efímera protegida; no en producción.

Paquete sólo frontend preparado: `deploy/demo/runtime/releases/0.41.1-20261027T023234Z` (marca UTC). Imagen fijada, reversión y comparación de contenedores protegidos incluidas. Producción sigue en 0.41.0; publicación pendiente de autorización específica conforme al plan aprobado y AGENTS.md. No requiere migración ni alteración de cuentas/ciclos/alumnos existentes.

Aplicación tras autorización: `python3 deploy/demo/redeploy-interface.py activate <paquete>`. Verificar el selector por HTTPS sin registrar alumnos ficticios, comprobar conservación de backend/worker/base y contenedores ajenos, y documentar el resultado.

Relación funcional: mejora de selección de identidad para el registro académico asociado a ODO-OBJ-09; mantiene los permisos de ODO-OBJ-11. No agrega acreditación de prácticas ni declara completos esos objetivos. La publicación protegerá 22 contenedores existentes, incluidos backend, worker y base de Salud Modelo.

## Publicación autorizada

Publicada el 26/10/2026 (27/10 UTC) tras autorización específica del usuario. Únicamente se reemplazó frontend; los 22 contenedores protegidos conservaron su estado. HTTPS autenticado comprobó orden, búsqueda, teclado, ausencia de coincidencias y cambio de escuela sobre 55 cuentas elegibles de Salud y 57 de Odontología. No se enviaron registros de alumnos. Evidencias: `activate-verified.json`, `picker-https.json` y capturas en el paquete indicado. Reversión disponible sin modificar base ni historial.
