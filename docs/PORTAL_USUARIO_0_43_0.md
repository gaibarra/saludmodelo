# Mi cuenta y solicitudes de varios servicios — 0.43.0

Estado: **publicada el 27/10/2026 con autorización expresa**. Backend y frontend 0.43.0; worker conservado.

## Comportamiento

Una cuenta de usuario de servicios mantiene sus solicitudes independientes de Salud y Odontología. No concede acceso a información clínica, académica, caja ni permisos del personal. El acceso sigue siendo correo y contraseña; la regla usuario = matrícula corresponde a cuentas escolares de alumnos, no a este portal.

Mi cuenta separa Necesita tu respuesta, Próximas citas, Solicitudes en seguimiento e Historial, con filtros y páginas de 20 registros. Las confirmadas cuyo horario terminó permanecen en seguimiento, con asistencia pendiente; no se convierten automáticamente en inasistencias.

Solicitar servicios permite elegir varios, completar preferencias independientes, revisar y enviar. Cada solicitud conserva su clave de reintento mientras el contenido no cambie. Los éxitos no vuelven a enviarse; los errores mantienen sus datos. Existe como máximo una solicitud abierta por usuario y servicio. Los borradores sólo viven en memoria del navegador; no se guardan en localStorage ni en una base de borradores. Las solicitudes guardadas sí son persistentes.

Servicios no habilitados siguen visibles con contacto del directorio y mensaje público sencillo. No se asignan sedes, recursos o funciones automáticamente. La selección desde una ficha sólo preselecciona una correspondencia inequívoca y habilitada; no existe selección automática de Odontología por defecto.

## Citas y aclaraciones

Servidor y pantalla restringen acciones por estado y tiempo. Las propuestas muestran inicio, fin, sede e instrucciones y exigen aceptación expresa; el vencimiento usa la misma zona horaria de la sede. Los cambios durante la edición conservan el texto y exigen revisar el estado actualizado antes de enviarlo. La pantalla actualiza al recuperar visibilidad y cada 60 segundos cuando es visible.

La aceptación desde la cuenta y la telefónica verifican cruces del mismo usuario entre servicios/escuelas dentro de la transacción que bloquea su perfil. Se permiten intervalos adyacentes. El usuario puede abrir su cita incompatible; el personal recibe sólo un aviso genérico, sin identidad del servicio/escuela ajenos. La asistencia registrada no libera anticipadamente el intervalo reservado. Los registros históricos sin intervalos verificables mantienen su aviso de revisión; no se inventan duración ni aceptación.

Aclaraciones y respuestas reutilizan AppointmentEvent (acciones message/reply). Sólo solicitudes activas de servicios no archivados. Respond continúa devolviendo Información pendiente a revisión. Los mensajes ordinarios no cambian la cita. El último mensaje se muestra en seguimiento y detalle, sin exigir abrir el historial. El pendiente de respuesta se determina por la última aclaración/respuesta y se cierra al responder o terminar la solicitud; no representa lectura. El personal puede filtrar esas aclaraciones. Notas internas y datos de aceptación telefónica reservados no se publican.

## Datos y API

- GET `public/appointments/?view=summary&group=attention|upcoming|tracking|history|all&page=1`: listado paginado, conteos y referencias propias abiertas. Filtros opcionales school, service y status. Sin `view=summary` se conserva el listado anterior.
- GET `public/appointments/<uuid>/`: detalle e historial exclusivamente del titular. Incluye escuela, acciones permitidas y hora del servidor.
- POST `public/appointments/`: contrato de alta existente, una petición por servicio y claves independientes; resultado parcial visible en frontend.
- POST de acciones existentes: agrega message/reply; mantiene versión, CSRF e idempotencia.
- GET/PATCH `public/profile/`: consulta propia y cambio de teléfono con versión firmada. No admite cambios de nombre, correo o identidad. Móvil mexicano de 10 dígitos normalizado a +52 o internacional con prefijo; historial de acción en SecurityEvent sin volcar teléfonos a logs generales.
- POST `security/password/`: reutilizado en Mi cuenta; exige contraseña actual, validación y confirmación; conserva sesión actual e invalida las demás.

No hay nuevas tablas ni migraciones. Las respuestas privadas conservan no-store. El frontend comparte la consulta inicial de sesión para evitar carreras de cookies CSRF entre el encabezado y el formulario. La navegación del personal se oculta a la sesión de usuario de servicios, sin sustituir controles de permisos del servidor.

## Límites y operación

No se incluyen familiares/dependientes, expedientes, archivos clínicos, cambio/verificación de correo, recuperación de contraseña, pagos en línea ni mensajes automáticos por correo/SMS/WhatsApp. Las aclaraciones no son un chat de respuesta inmediata.

Al revisar producción para el plan había dos cuentas de servicios y cero solicitudes; los seis servicios carecían de responsable de atención y agenda y de recursos utilizables. Es una observación de ese corte, no un dato precargado. Dirección debe confirmar configuración real antes de habilitar cada servicio.

Aporte parcial a ODO-OBJ-11 (acceso y conservación), ODO-OBJ-12 (agenda y conflictos) y ODO-OBJ-13 (cancelación/reprogramación y seguimiento). No se declara completo el expediente ni la validación institucional.

## Puesta en operación

Preparar backend y frontend 0.43.0, conservando worker y configuración. Publicación requiere autorización específica conforme a AGENTS.md. Respaldar nuevamente al activar; no ejecutar semillas. Revertir sólo imágenes, sin restaurar automáticamente una base anterior ni eliminar mensajes, teléfonos, cuentas o solicitudes recibidas. El código previo conserva los eventos, pero no ofrece las nuevas acciones ni el bloqueo de cruces de usuario; revisar este efecto antes de revertir.

## Verificación del incremento

- 73 pruebas de backend aprobadas, incluyendo aislamiento escolar y de titulares, CSRF, contacto versionado, mensajes privados, vencimientos y aceptación simultánea por dos conexiones a PostgreSQL real.
- Cinco recorridos de navegador aprobados contra API real: agenda y ambas aceptaciones; configuración por Dirección sin permiso operativo; registro, dos servicios, contacto, contraseña y reingreso; éxito/error parcial con reintento sin duplicados; conservación del borrador frente a cambios concurrentes y respuesta privada. Incluye teclado y pantalla móvil.
- Comprobaciones de Django, ausencia de migraciones pendientes en el código, validación del esquema API y compilación del frontend aprobadas.
- Capturas de prueba: `capturas/portal-agenda-0.43.0.png` y `capturas/portal-cuenta-0.43.0.png`. Las identidades y solicitudes de prueba se crearon exclusivamente en el entorno aislado, eliminado al terminar.
- Al cambiar de sesión se invalida también cualquier consulta anterior en vuelo, para que una respuesta antigua no restablezca la identidad anterior en pantalla.

Paquete final preparado: `deploy/demo/runtime/releases/0.43.0-20261027T211641Z`. Restauración ensayada: 3,376 filas originales conservadas en 46 tablas con registros; esquema 0051, sin migraciones nuevas. Imágenes inmutables y reversión verificadas. Evidencias de pruebas y compilación en `validation/` del paquete privado. El paquete preliminar quedó marcado como sustituido.

## Publicación autorizada

Activado el paquete final el 27/10/2026, con respaldo previo, respaldo con backend pausado y copia de archivos privados. Sin migraciones nuevas ni restauración de base. Las rutas HTTPS y el registro visible en escritorio/móvil fueron verificados sin crear cuentas ni solicitudes. Se conservaron 21 contenedores protegidos, incluido worker. El catálogo aún no presenta servicios habilitados para solicitudes: Dirección debe completar los responsables y recursos reales.
