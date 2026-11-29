# 0.47.0 — Calendario y atención asistida

Estado: publicado con autorización expresa el 20/11/2026, paquete `0.47.0-20261120T151617Z`. No se activan cuentas, nombramientos, recursos ni horarios automáticamente.

## Alcance y preparación

Backend y worker deben usar la misma imagen 0.47.0; frontend 0.47.0. Migraciones 0053–0057 aditivas, con ajuste de estados/restricción para permitir varias citas futuras. Se conservan propuestas anteriores, identificadores, aceptación e historial. No hay seed. La configuración real de horarios será necesaria para nuevas propuestas y aceptaciones, incluso desde la bandeja anterior.

- `build-release-image.py`: contexto permitido, sin respaldos/secretos.
- `prepare-calendar.py`: inspección de aislamiento, imágenes inmutables, respaldo y restauración/migración en PostgreSQL temporal por socket privado; no activa contenedores.
- `redeploy-calendar.py check RUTA`: valida hashes, inventario, puertos, volúmenes, imágenes y ensayo.
- `redeploy-calendar.py activate RUTA`: sólo después de autorización expresa de 0.47.0 backend/frontend/worker, respaldo, migración y breve interrupción propia.

El runner pausa exclusivamente backend/worker de Salud Modelo, respalda base y archivos privados, migra y sustituye backend/frontend/worker. Recarga únicamente el gateway propio para resolver los contenedores nuevos, sin modificar su configuración. No cambia VPS, puertos, certificados, bases ni contenedores ajenos. Comprueba inventario protegido y rutas HTTPS. Si falla una migración, deja pausados los componentes propios para revisión; no restaura una base ni ejecuta código incompatible automáticamente.

## Contención y conservación

`rollback.compose.json` mantiene las imágenes **compatibles 0.47.0**, con `AGENDA_READ_ONLY=1` en backend/worker. `redeploy-calendar.py rollback RUTA` aplica esa contención: la agenda sigue consultable y rechaza cambios. Conserva todos los registros, incluidas fichas y citas recibidas tras publicar. Las expiraciones siguen registrándose; los otros módulos continúan funcionando.

No usar el rollback de releases anteriores para esta versión: ignoraría reservas nuevas. Nunca revertir migraciones ni restaurar automáticamente el respaldo sobre registros recibidos. Recuperar operación requiere revisar la causa y volver al manifiesto compatible con modo consulta desactivado; el comando `activate` exige nueva preparación porque comprueba el inventario previo.

## Verificación y operación

Pruebas aisladas de backend, API/OpenAPI, permisos, concurrencia, aceptación, series, reprogramación, vínculo de cuentas y contención. Navegador contra API real con ficha sin cuenta, dos sesiones aceptadas por teléfono, alternativa pendiente, escritorio, móvil y teclado. Restauración de respaldo y comparación de todas las filas/columnas originales. Evidencia en la carpeta privada del paquete; síntesis en `docs/CALENDARIO_ASISTIDO_0_47_0.md`.

Después de autorizar: comprobar HTTPS y acceso con personal autorizado sin altas ficticias; confirmar captura institucional de horarios, recursos y vigencia de responsables antes de agendar. Piloto en Fisioterapia, funcionalidad disponible según permisos en los demás servicios.
