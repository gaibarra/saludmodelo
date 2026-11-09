# Nombramientos y disponibilidad de servicios · 0.44.1

Publicado con autorización expresa el 2 de noviembre de 2026. Backend y frontend; sin migraciones, cambios de permisos o escrituras de configuración real.

La ficha muestra apellidos y nombres, usuario, institución, escuela, servicio, sede, función, titular/suplencia, fechas de vigencia, estado por fechas/revocación, cuenta inactiva si corresponde, fundamento, aprobador y fecha de aprobación obtenida del historial. Si no existe evento histórico se indica que la fecha no consta. Las revocaciones muestran autor, fecha y motivo. No se reconstruyen ni inventan datos antiguos.

La recepción de solicitudes se muestra separada de la vigencia del nombramiento, usando la validación existente y el interruptor del portal. Enlace a configuración de recursos por escuela. Conserva separación de permisos y contratos existentes; respuesta de nombramientos ampliada de forma aditiva. No concede acceso clínico. Aporte parcial a ODO-OBJ-11 y ODO-OBJ-12; no completa el expediente.

## Fisioterapia: verificación del 2 de noviembre de 2026

Consulta de sólo lectura de producción y del catálogo HTTPS: Clínica de Fisioterapia (3), Escuela de Salud, confirmada y no archivada. Nombramiento de agenda 5 vigente del 1 al 30 de noviembre; persona activa y cobertura válida. Cero recursos utilizables y catálogo con request_enabled=false, sin sedes de agenda. Bloqueo efectivo: «Faltan recursos de agenda». La sede general del servicio aún indica «Ubicación por confirmar con el servicio».

Dirección debe entrar en Administración de escuelas → Salud → Configurar recursos y reservas de agenda. Registrar el espacio o profesional real, elegir sede, mantener recurso activo y asociarlo a Clínica de Fisioterapia. Revisar también la sede/información institucional publicada. No se requiere nombramiento adicional mientras haya cobertura vigente; preparar su renovación antes del vencimiento. No se crearon recursos ni nombramientos automáticamente. El área pública ya se obtiene de la información institucional; public_slug nulo no es un bloqueo adicional para la selección del servicio real.

## Verificación

30 pruebas de administración y agenda contra PostgreSQL temporal con socket privado; Django, ausencia de migraciones y OpenAPI correctos. Navegador contra Django real: creación de suplencia, ficha y revocación vinculada, aprobado. Compilación Next.js aprobada. Sin cuentas ficticias ni escrituras en producción.

Publicación exclusivamente de backend y frontend de Salud Modelo con respaldo e interrupción propia, previa autorización específica según AGENTS.md. Worker e infraestructura se conservan. Reversión de imágenes sin restaurar una base anterior ni eliminar registros recibidos.

Paquete revisable: `deploy/demo/runtime/releases/0.44.1-20261103T000447Z` (marca UTC). Respaldo y restauración aislada verificados: 9,671 filas originales en 47 tablas pobladas; esquema 0051. Imágenes listas, sin activación. Procedimiento en `deploy/demo/REDEPLOY_0_44_1.md`.

Publicación completada con corrección del artefacto frontend; paquete final activo `deploy/demo/runtime/releases/0.44.1-20261103T002635Z`. Verificación HTTPS autenticada aprobada: ficha completa, aprobación, vigencia y móvil. Sin cambios en recursos reales; Fisioterapia sigue pendiente de configurarlos. Ver procedimiento y trazabilidad de corrección en REDEPLOY_0_44_1.md.
