# Observaciones de Dirección de Salud — 0.46.1

Publicada el 09/11/2026 con autorización expresa del usuario. Backend y frontend actualizados; worker y otras aplicaciones conservados.

## Cambios

- Nutrición: la explicación pública y administrativa identifica Universidad Modelo (Consultorio de Nutrición) y Unidad de Servicios Comunitarios. Se conservan identificadores, responsables, solicitudes e historial de ambos registros; no se fusionan automáticamente.
- Dirección de Salud puede registrar un servicio de atención al público o un programa/práctica académica. El segundo puede corresponder a Coordinación Académica o al Laboratorio de Ciencias del Deporte; el nombre concreto lo captura la Escuela. No se crean programas ficticios ni se afirma que ya tengan seguimiento capturado.
- Un programa/práctica puede usar una sede existente o incorporar un espacio externo por nombre oficial. La sede se crea junto al ámbito académico en la misma transacción, agrupada administrativamente por escuela e institución. No acredita convenio, responsable ni ubicación hospitalaria en el campus.
- Los nuevos ámbitos permiten los nombramientos y prácticas ya implementados. No obtienen personas, permisos, confirmación ni solicitudes públicas automáticamente. Dirección debe registrar sus roles reales.
- Sin migración ni nuevas tablas. API escolar mantiene el comportamiento predeterminado de servicio y añade `kind=academic` y `external_site` alternativo a `site`. API institucional general conserva su contrato.

## Verificación

24 pruebas Django/PostgreSQL en socket privado aprobadas: roles, ámbitos, aislamiento, captura externa atómica y bloqueo del ingreso de solicitudes en programas. Comprobaciones Django, ausencia de migraciones pendientes y validación OpenAPI aprobadas. Compilación ordinaria y recorrido de navegador aprobados (captura externa real en base aislada, escritorio y móvil). Tras conservar compatibilidad del tipo administrativo, segunda ejecución de 18 pruebas aprobada, incluyendo rechazo de otra escuela sin altas parciales. Artefacto de publicación en frontend/.next-demo; paquete de fuentes revisables en entregables/salud/revision_0_46_1.

## Publicación y reversión

Sólo backend y frontend; conservar worker, datos, infraestructura y aplicaciones ajenas. Antes de activar: respaldo, comparación de servicios protegidos y autorización específica conforme a AGENTS.md. Reversión de imágenes sin restaurar una base anterior: conservar cualquier ámbito o práctica capturados. La versión anterior 0.46.0 ya reconoce `kind=academic`.

## Pendientes institucionales

Recibir nombres concretos, sedes y responsables de cada programa; registrar acuerdos y otros espacios externos reales. Revisar la sede operativa del Consultorio de Nutrición antes de habilitar solicitudes (la explicación no mueve citas ni recursos). Completar cobertura y recursos de los servicios que no los tienen. Sin cambios de Odontología ni cierre del alcance clínico.

## Resultado de publicación

Paquete `deploy/demo/runtime/releases/0.46.1-20261109T210134Z`. Respaldo previo y con backend pausado, copia privada y reversión conservados. Restauración aislada comprobó 9,799 registros de 51 tablas. Sin nuevas migraciones. HTTPS autenticado verificó formulario académico sólo en Salud, selección de sede existente/externa, vista móvil y las dos sedes de Nutrición; sin capturas operativas de prueba. Django y migraciones aprobados. Inventario: 21 contenedores protegidos sin cambios.
