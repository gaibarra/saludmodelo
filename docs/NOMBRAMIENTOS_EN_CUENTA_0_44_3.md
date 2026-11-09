# Nombramientos en detalle de cuenta · 0.44.3

Publicado el 03/11/2026 con autorización expresa del usuario.

En Ver → Detalle de cuenta se muestran los nombramientos de servicio de la persona pertenecientes exclusivamente a la escuela consultada: función, servicio, sede, fechas, estado, titular/suplencia, aprobador, fundamento y motivo de revocación cuando exista. Se conservan nombramientos vencidos o revocados identificados por estado. Sin nombramientos se indica expresamente. No se confunde clasificación Colaborador con una función asignada.

La API de detalle agrega assignments usando la representación existente de nombramientos; la lista paginada no carga esa información. Conserva permisos escolares, historial y datos. No permite asignar ni revocar desde esta ventana. No incluye mandatos institucionales ni rotaciones académicas en esta ampliación de nombramientos de servicio.

Sin migraciones. Aporte parcial ODO-OBJ-11/12, sin completar expediente ni validación institucional. Publicación sólo backend/frontend de Salud Modelo previa autorización específica de AGENTS.md, con respaldo y reversión de imágenes sin eliminar datos recibidos.

Verificación: 32 pruebas de cuentas/perfiles escolares aprobadas en Django/PostgreSQL aislado por socket privado; casos sin asignación, asignación vigente, revocada y exclusión de otra escuela. Django, ausencia de migraciones y validación OpenAPI correctos. Compilación .next-demo y TypeScript aprobados.

Publicación: paquete `deploy/demo/runtime/releases/0.44.3-20261103T122327Z`. Respaldos previo/pausado/archivos y reversión conservados. HTTPS autenticado confirma el nombramiento 5 de Fisioterapia en el detalle de la colaboradora de Salud; cuenta consultada de Odontología sin nombramientos muestra estado vacío correcto. Móvil, cierre de sesión, Django y esquema correctos. Veintiún contenedores protegidos intactos, incluido worker; sin cambios de datos operativos.
