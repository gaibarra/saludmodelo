# Atención y agenda — 0.41.0

Solicitud y decisiones del 26/10/2026. Estado: **publicado y verificado el 26/10/2026**, tras autorización expresa del usuario.

## Operación

La cuenta del usuario de servicios sirve para ambas escuelas. Crear cuenta no genera una solicitud ni confirma una cita. Cada solicitud se dirige al servicio concreto y conserva su escuela; las categorías públicas sólo orientan la navegación.

Dirección configura en **Escuelas → Configurar recursos y reservas de agenda** recursos reales (consultorios, sillones o profesionales), su sede y los servicios de su escuela que pueden usarlos. Una cita puede reservar varios recursos de una sede. Un profesional se identifica mediante su cuenta escolar y tiene un recurso único por escuela. Cada propuesta tiene inicio y fin explícitos; no se presuponen jornadas ni duraciones.

Dirección nombra **Responsable de atención y agenda** desde las funciones de colaboradores. Sólo se admite un titular por servicio y periodo; las suplencias se registran en Administración, vinculadas al titular, con el mismo rol y fechas comprendidas en su vigencia. Al revocar al titular se revocan sus suplencias. No se crean nombramientos automáticamente ni se convierten funciones clínicas existentes. La persona titular o suplente necesita cuenta activa y membresía vigente en la escuela.

Dirección consulta solicitudes y cobertura de su escuela. Para actuar sobre citas necesita además el nombramiento de agenda; el sistema conserva la prohibición de autoasignación, por lo que otra autoridad habilitada debe otorgarlo. El rol de agenda no concede permisos de expedientes, cuestionarios ni tareas clínicas.

**Atención y agenda**, accesible desde Personal y Escuelas, muestra solicitudes, cobertura, contacto, preferencias y tiempo hasta la primera respuesta (minutos naturales). Permite pedir información, proponer, registrar llamadas, rechazar disponibilidad con explicación, cancelar y registrar asistencia. Las notas internas no se entregan al usuario. La asistencia puede registrarse desde el inicio; la inasistencia después del fin. Una corrección exige motivo y conserva el resultado anterior. Registrar asistencia no documenta atención clínica ni libera antes de tiempo el recurso reservado.

## Solicitud, propuesta y aceptación

Estados: pendiente de revisión, información pendiente, propuesta pendiente de aceptación, confirmada, no disponible, retirada, cancelada, asistió y no asistió.

- El usuario selecciona servicio real, sede preferida, día opcional, motivo general y disponibilidad. La interfaz pide no escribir historia clínica.
- Si hace falta información, el responsable envía un mensaje; la respuesta del usuario devuelve la solicitud a revisión.
- Proponer reserva los recursos durante **24 horas naturales por defecto**, configurable entre 1 y 168 horas por servicio para propuestas nuevas. La reserva nunca vence después del inicio propuesto.
- Aceptar desde la cuenta registra usuario, instante y canal `account`. La aceptación telefónica exige fecha de llamada, persona contactada, resultado de aceptación expresa y observación; registra responsable, instante de registro y canal `phone`. No se graba audio. Una llamada sin respuesta o sin acuerdo sólo es un contacto.
- Si vence la propuesta o el usuario solicita otra opción, se libera la reserva y la solicitud vuelve a revisión. No se confirma ni reasigna automáticamente.
- Para reprogramar se cancela expresamente la cita antes del inicio, se reabre la solicitud y se emite una nueva propuesta vinculada a la anterior. Debe aceptarse nuevamente. Usuario y responsable pueden cancelar con motivo.
- Se muestran mensajes y novedades en la cuenta y la bandeja del personal; no hay correo, WhatsApp ni SMS automáticos. Es necesario entrar a la aplicación para consultar novedades; el responsable puede llamar y registrar el resultado.

Un servicio sólo recibe solicitudes si está confirmado, no archivado, pertenece a una escuela y tiene responsable de agenda vigente y recursos activos utilizables. Perder cobertura no borra solicitudes ni citas; Dirección ve la incidencia y el usuario puede cancelar una cita futura. Se impide confirmar propuestas sin cobertura o con recursos que hayan dejado de ser utilizables.

## Implementación y compatibilidad

Migraciones aditivas 0048 y 0049: recursos, propuestas, eventos y vínculo directo de solicitud a servicio. Se conserva el UUID público, datos de preferencias, campos históricos de confirmación y todos los registros existentes. Las citas antiguas no reciben aceptaciones inventadas.

La migración vincula solicitudes anteriores sólo cuando `public_slug` identifica inequívocamente un servicio vigente con escuela y no existe conflicto entre solicitudes abiertas del mismo usuario. Los casos sin correspondencia o con conflicto quedan sin vínculo y visibles al dueño como históricos pendientes de revisión. El comando `link_legacy_appointment` permite resolverlos explícitamente por operador activo, superusuario y con mandato institucional, con motivo y simulación por defecto; no permite trasladar solicitudes ya vinculadas ni inventa aceptación. No hay solicitudes históricas en la inspección de producción del 26/10/2026.

API:

- `GET public/services/` conserva las categorías e incorpora `real_services` con IDs, escuela, sedes, disponibilidad y motivo de bloqueo.
- `GET/POST public/appointments/`: solicitudes propias; nuevas capturas usan `service_id`. Un identificador antiguo de categoría sólo se admite si identifica un servicio único. Reintentos conservan `client_key`.
- `POST public/appointments/{uuid}/actions/` y `POST staff/appointments/{uuid}/decision/`: acciones auditadas con `version` y `client_key`. Se elimina la confirmación directa anterior sin aceptación.
- `GET staff/appointments/`: solicitudes de servicios autorizados, recursos, cobertura y permiso efectivo de operación. Dirección mantiene consulta escolar sin obtener operación automáticamente.
- `GET/POST agenda/schools/{id}/`: configuración por Dirección de la escuela. No se modifica un recurso con reservas futuras vigentes; primero deben resolverse. Cambios de recursos usan versión.
- Se conserva la ruta antigua `withdraw/` con versión, traducida a un retiro auditado e idempotente.

La aceptación exige el ID de la propuesta vigente. Todas las acciones relevantes conservan autor, fecha, canal e historial; se separan mensaje público, nota interna y datos privados de contacto. CSRF y autenticación existentes se conservan. Bloqueos transaccionales de usuario, escuela, servicio, solicitud y recursos en orden estable previenen dobles reservas y conflictos de actualización. Intervalos contiguos son válidos; solapamientos en cualquiera de los recursos se rechazan, incluso entre servicios de una misma escuela.

`expire_appointments` se ejecuta dentro del ciclo propio existente del worker; no requiere nuevo servicio, puerto o temporizador del VPS. Además, cada lectura/operación pertinente comprueba vencimientos. Una aceptación tardía falla aun si el worker está retrasado.

Las horas se capturan en la zona horaria identificada del dispositivo y viajan con desfase UTC; las propuestas se muestran en la zona configurada de la sede.

## Validación y puesta en operación

Pruebas con API Django y PostgreSQL reales por socket Unix privado; datos ficticios sólo en bases efímeras protegidas. Se verifican concurrencia, recursos compartidos, suplencias, CSRF, aislamiento de escuelas y usuarios, aceptación por ambos canales, llamadas sin respuesta, vencimiento sin worker, información adicional, cancelación/reprogramación, corrección de asistencia, privacidad de notas y migración histórica.

La preparación incluye compilación Next.js, validación Django/OpenAPI, pruebas de navegador y restauración aislada del respaldo con comparación de registros originales. Paquete definitivo: `deploy/demo/runtime/releases/0.41.0-20261027T014427Z`. El nombre usa fecha UTC; su preparación corresponde al 26/10/2026 en America/Mexico_City.

Publicar únicamente backend, frontend y worker propios tras autorización específica; no cargar semillas, designar responsables ni registrar recursos automáticamente. Conservar configuración de MFA y todas las cuentas. Tras publicación, cada Dirección debe registrar recursos reales y nombramientos para abrir solicitudes por servicio.

Reversión: conservar la base y esquema aditivo; nunca restaurar automáticamente un respaldo que elimine solicitudes nuevas. Las imágenes anteriores no entienden propuestas y aceptaciones: el paquete de reversión deshabilita temporalmente el portal con `PATIENT_PORTAL_ENABLED=0`, conservando los datos y acceso del personal, para impedir operaciones con el contrato anterior hasta corregir y republicar. Esta medida es exclusiva de Salud Modelo.

Aporte parcial a **ODO-OBJ-11** (permisos y trazabilidad), **ODO-OBJ-12** (recursos, solicitudes/citas/asistencia y conflictos) y **ODO-OBJ-13** (cancelaciones, inasistencias y registro de avisos). No se completa el expediente clínico, la supervisión académica ni los recordatorios por canales externos. La validación institucional y la configuración operativa permanecen pendientes.

## Evidencia final

- 111 pruebas backend de agenda, registro/autenticación, escuelas, archivos, administración, nombres, catálogo, MFA, contraseñas y worker aprobadas. Tras el último ajuste de presentación de preferencias se repitieron y aprobaron las 17 pruebas específicas de agenda.
- Tres recorridos de navegador aprobados contra Django/PostgreSQL reales: ciclo completo con información adicional y ambas aceptaciones; configuración de recursos por Dirección sin operación de citas; registro persistente, solicitudes en ambas escuelas y reingreso. Los dos recorridos de agenda se verificaron nuevamente con los textos definitivos y evidencia visual.
- Next.js/TypeScript, comprobaciones Django, migraciones pendientes esperadas y validación OpenAPI aprobadas. Se regeneraron artefactos locales después de descartar un error cacheado de Turbopack producido bajo restricciones de ejecución.
- Restauración y migración de respaldo en PostgreSQL privado: **3.331 registros originales de 45 tablas con datos conservados**, sin reescritura de campos anteriores. Migración final 0049.
- Imágenes `salud-modelo-demo-backend:0.41.0` y `salud-modelo-demo-frontend:0.41.0` preparadas; manifest fija sus identificadores inmutables. Respaldo, ensayo, configuración de activación y reversión en el paquete definitivo. El paquete previo fue marcado como sustituido y no puede activarse.
- Captura sintética del ensayo: [Aceptación e historial](capturas/agenda-aceptacion-0.41.0.png).

Producción continúa en 0.40.4; no se ejecutaron migraciones, altas, asignaciones ni reservas reales. La inspección previa encontró cero solicitudes y cero funciones vigentes. El DEMO archivado continúa excluido de selectores, incluido el filtro de la nueva bandeja.

Después de la autorización específica: comprobar y activar el paquete con `deploy/demo/redeploy-pilot.py`; verificar por HTTPS configuración/roles, catálogo y cuenta sin crear solicitudes ficticias. El runner respalda nuevamente antes de migrar, detiene sólo backend/worker propios, actualiza backend/frontend/worker y comprueba contenedores ajenos. Después, Dirección configura sus responsables y recursos reales.

## Publicación autorizada

Publicado el paquete `0.41.0-20261027T014427Z` con respaldos previo y sin escritores, migraciones 0048–0049 y actualización exclusiva de backend/frontend/worker. El worker completó su ciclo correctamente. Se conservaron puertos, certificados y configuración del VPS; **18 contenedores ajenos permanecieron intactos**.

HTTPS autenticado con las cuentas existentes de ambas Direcciones verificó configuración de agenda, función de Responsable de atención y agenda, consulta sin permiso operativo automático y denegación 404 al intentar configuración de la otra escuela. El catálogo conserva seis servicios reales (cinco de Salud y uno de Odontología); DEMO sigue excluido. No se crearon solicitudes, propuestas, recursos ni nombramientos durante la verificación.

Comparación posterior de sólo lectura contra el respaldo sin escritores, restaurado exclusivamente en PostgreSQL privado: **3.300 registros originales verificados en 94 tablas**, con valores originales conservados. Se excluyen migraciones, sesiones y `auth_user.last_login`, modificados legítimamente por migración/verificación; se permiten nuevas filas de permisos/eventos y nuevas columnas aditivas. No se restauró la base de producción.

Evidencia en el paquete: `agenda-https.json`, `agenda-salud.png`, `agenda-odontologia.png`, `preservation-verification.json` y `verified-*.json`.

Pendiente operativo: Dirección debe registrar recursos reales y nombrar responsables/suplentes. Los servicios permanecen sin recepción de solicitudes hasta cumplir esas condiciones; el registro de cuentas sigue disponible. Continúan pendientes la validación institucional y el alcance clínico descritos arriba.
