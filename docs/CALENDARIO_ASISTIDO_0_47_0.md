# Calendario inclusivo — 0.47.0

Versión 0.47.0 publicada con autorización expresa el 20/11/2026.

## Decisiones confirmadas

Todas las escuelas conservan permisos y datos separados; piloto institucional en Fisioterapia. Día, Semana, Mes y Lista con FullCalendar Standard MIT, sin integración con Outlook. Atención telefónica/presencial mantiene el mismo valor operativo que la cuenta digital.

Ficha escolar sin cuenta (sin correo/móvil obligatorios); cuenta global sólo al vincularla expresamente mediante código temporal de la persona autenticada y comprobación del operador. No se crean usuarios ficticios, se fusionan personas por contacto ni se comparten fichas entre escuelas. Representantes requieren nombre, relación y constancia de autorización. No es expediente clínico.

Citas nuevas en CalendarSession, asociables a una solicitud y serie; las propuestas históricas siguen siendo autoritativas en AppointmentProposal y aparecen en el mismo calendario. Ambos motores consultan reservas y horarios del otro para evitar solapamientos. Una solicitud pasa a «Sesiones agendadas» al trasladarse a sesiones; no se simula aceptación. Sólo una solicitud pendiente de revisión/información/propuesta por persona/servicio, sin impedir varias citas futuras.

Propuestas y alternativas con vencimiento por servicio limitado al inicio; cita original conservada hasta nueva aceptación. Cancelación anterior al inicio; avisos tardíos como incidencia, asistencia corregible con motivo e historial. Series de hasta 52 sesiones y 12 meses, revisión previa de fechas y exclusiones explícitas; operaciones atómicas. No se guardan fechas libres parcialmente cuando hay conflicto.

Horarios semanales y excepciones reales por recurso, sin carga inicial; bloqueos prevalecen sobre apertura. Administrador de unidad puede configurar recursos exclusivos; si son compartidos debe administrar todos sus servicios. Los cambios incompatibles con reservas vigentes son rechazados. Configurar horarios será necesario para proponer/aceptar nuevos horarios, incluidas las pantallas anteriores.

## Componentes y compatibilidad

Migraciones aditivas 0053 en adelante: fichas, series, sesiones, disponibilidad, eventos, idempotencia, códigos temporales y ajuste de restricción de solicitudes. Fichas migradas únicamente desde solicitudes con escuela y cuenta existentes. No se crean horarios, recursos ni nombramientos.

API bajo `staff/calendar/`: intervalo visible (hasta 93 días), búsqueda de fichas paginada, revisión/alta de sesiones, disponibilidad, acciones individuales/serie, horarios y vinculación. `public/calendar/`: sesiones propias, acciones y código de vinculación. API antigua preservada y sometida a las mismas restricciones de disponibilidad. Worker libera propuestas nuevas y anteriores. Acciones tienen versión, idempotencia y bloqueo de recursos; el backend revalida los permisos.

Interfaz en `/calendario`, acceso desde Atención y agenda y bandeja anterior. Panel lateral y alternativas de formulario para acciones de arrastre. Portal y Mis pendientes incluyen sesiones. No se incorporan correo/SMS/WhatsApp, grabaciones ni funciones clínicas.

## Puesta en operación

Verificación: 68 pruebas de agenda, portal y pendientes aprobadas con Django/PostgreSQL por socket privado, incluyendo concurrencia y contención; comprobaciones Django, migraciones y esquema API aprobadas. Ensayo de restauración/migración conserva 9,807 filas originales en 51 tablas. Navegador real verifica ficha sin cuenta, serie aceptada por teléfono, alternativa pendiente, escritorio, móvil y teclado (Enter/Escape). Artefactos de publicación y guía de despliegue en `deploy/demo/REDEPLOY_0_47_0.md`. Publicación de backend/frontend/worker autorizada y realizada el 20/11/2026. Dirección debe validar recursos, horarios, cobertura y práctica con el equipo. No se atribuye disponibilidad real a los datos preexistentes de prueba.

Reversión: no restaurar una base anterior ni ejecutar código antiguo que ignore las nuevas reservas. Conservar backend/worker compatibles y usar `AGENDA_READ_ONLY=1` para contención de operaciones de agenda mientras se corrige. La consulta conserva todos los registros; se incluye manifiesto específico de contención. El modo fue probado con conservación de las citas y rechazo de nuevas operaciones.

Aporte parcial a ODO-OBJ-11 (permisos, trazabilidad, respaldo), ODO-OBJ-12 (agenda y recursos) y ODO-OBJ-13 (cambios y cancelaciones). No cierra el expediente odontológico ni acredita validación institucional.

Guía sencilla de operación: [Agenda de atención: primeros pasos](GUIA_CALENDARIO_ATENCION.md).

Vistas verificadas con datos exclusivamente de prueba aislada: [escritorio](../entregables/salud/revision_0_47_0/Calendario_escritorio_prueba.png) y [móvil](../entregables/salud/revision_0_47_0/Calendario_movil_prueba.png).

Paquete revisable preparado: `deploy/demo/runtime/releases/0.47.0-20261120T151617Z`, con manifiestos de activación y contención, respaldo, ensayo y evidencia privada. Imágenes finales comprobadas en contenedores temporales sin red; `/calendario` devuelve 200. Activación completada con respaldos y migraciones 0053–0057. HTTPS autenticado verifica calendario y alcance de Luis en Fisioterapia; worker correcto. No se crearon fichas/citas de prueba. Fisioterapia conserva un recurso sin horarios configurados; falta la captura institucional.

Actualización 20/11/2026 posterior a publicación: por instrucción del usuario se registraron los horarios oficiales de Fisioterapia (lunes a viernes 08:00–13:00 y 16:00–20:00) en el recurso existente del Campus Mérida. Fuente https://www.unimodelo.edu.mx/servicios verificada; captura con respaldo, ensayo y auditoría. Resuelta la falta de horarios indicada en la comprobación inicial de publicación para ese recurso.
