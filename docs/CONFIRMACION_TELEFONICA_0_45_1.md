# Confirmación telefónica visible · 0.45.1

Publicado el 03/11/2026 con autorización específica; cambio exclusivamente frontend.

En una propuesta vigente y para personal con permiso de operar, se muestra el botón «Confirmar aceptación por teléfono». Abre el formulario existente: fecha y hora de llamada, persona que aceptó, observación de aceptación expresa y casilla que acredita que aceptó fecha, hora y sede. Guardar utiliza la misma API, versión e idempotencia; conserva la validación backend y el historial. No confirma al pulsar el botón de apertura.

Antes de proponer se explica que primero se requiere fecha, hora y sede. Registrar llamada aclara que no confirma la cita. El botón no aparece sin propuesta vigente, con cita ya confirmada ni para personal de sólo consulta. La aceptación desde la cuenta del usuario se conserva.

Verificación: dos recorridos de navegador aprobados con Django/PostgreSQL efímeros por socket privado: propuesta, aceptación desde la cuenta, cancelación, nueva propuesta, botón telefónico, confirmación persistente e historial; Dirección consulta sin operar. Sin cuentas o citas de prueba en producción.

Compilación de publicación aprobada con Webpack y TypeScript. Turbopack no pudo abrir su puerto temporal en este entorno; se utilizó el compilador alternativo compatible, conservando el artefacto .next-demo.

Publicación prevista: sólo frontend, sin migraciones ni cambios de permisos. Reversión mediante imagen anterior, conservando todos los datos. Aporte parcial ODO-OBJ-11 y ODO-OBJ-12; no completa expediente clínico ni validación institucional.

Paquete revisable preparado: `deploy/demo/runtime/releases/0.45.1-20261103T133721Z`, con imagen fija y reversión a frontend 0.45.0. Inventario, aislamiento y configuración Compose comprobados. Publicación pendiente de autorización específica mediante `redeploy-interface.py activate`; sólo reemplazará frontend y recargará su gateway propio. Backend, worker, base y otras aplicaciones se conservan.

Publicación completada con paquete definitivo `0.45.1-20261103T133927Z`. El primer intento revirtió automáticamente por un marcador de texto obsoleto en la comprobación de /personal; se corrigió la comprobación y se preparó nuevamente. HTTPS y navegador autenticado aprobados: acceso, menú, solicitud concreta y móvil. Texto del botón verificado en JavaScript servido. Veintidós contenedores protegidos intactos; sin cambios de datos operativos. Reversión conserva la base.
