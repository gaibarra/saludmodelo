# Delegación administrativa de Fisioterapia

20/11/2026. El usuario designó a MARRUFO ALGARRA GLADYS GUADALUPE para asignar funciones y confirmó vigencia del 20/11/2026 al 31/12/2026.

## Aplicado en datos

Cuenta activa 93, usuario `gladys.marrufo@gmail.com` (distinto del correo institucional de la correspondencia). Nombramiento 9, rol administrativo existente `director`, denominado «Dirección de servicio», exclusivamente servicio 3/Fisioterapia. No crea mandato escolar/institucional, no cambia la cuenta, contraseña ni el nombramiento 7 de Luis como responsable de agenda. Es delegación administrativa de la unidad, no un quinto rol académico.

Respaldo anterior y ensayo con rollback conservados en `deploy/demo/runtime/gladys-fisioterapia-20261120/`. Validaciones existentes de permisos, pertenencia escolar y solapamiento aplicadas mediante AssignmentView. Verificación independiente confirma alcance únicamente servicio 3, vigencia y acceso al módulo Administración y cuestionarios.

## Corrección publicada 0.46.2 — sólo backend

La pantalla existente de Administración consulta SetupView: para un delegado de servicio devolvía servicios, pero una lista vacía de personas porque sólo usaba mandatos institucionales. Se amplía esa selección a miembros activos de la escuela de los servicios administrables, con membresía institucional coincidente. Se conserva la consulta institucional existente; no se amplían escuelas, sedes o servicios administrables. Nombramientos en otra unidad o personas de otra escuela siguen rechazados.

Tres pruebas aisladas de PostgreSQL/Django aprobadas: selección escolar y ausencia de autoridad institucional; alta de rol académico en servicio propio y rechazo ajeno; retiro de la selección al vencer/revocarse el permiso. Django, ausencia de migraciones y OpenAPI aprobados. Sin cambio de frontend o tablas.

Publicación autorizada y completada el 20/11/2026. El ingreso de Gladys y la selección de personas y servicio se verificaron por HTTPS, sin enviar nombramientos de prueba. La reversión conserva el nombramiento y todos los datos; sólo restablece la imagen backend anterior, volviendo a la limitación del selector. No restaurar una base anterior.

Paquete: `deploy/demo/runtime/releases/0.46.2-20261120T143250Z`. Respaldos previo, con backend pausado y archivos privados conservados; restauración aislada verificó 9,807 registros/51 tablas. Django y migraciones aprobados. Frontend, worker y 22 contenedores protegidos intactos. Evidencia: `delegate-https.json`, `activated.json` y `verified-*.json`.
