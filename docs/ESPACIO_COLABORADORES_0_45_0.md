# Mis pendientes · espacio de colaboradores · 0.45.0

Publicado y verificado el 03/11/2026 con autorización específica: backend/frontend, worker conservado y sin migraciones. HTTPS autenticado confirma menú de agenda, pendientes, apertura directa de solicitud y móvil; respaldos conservados y 21 contenedores protegidos intactos.

## Comportamiento

El inicio personal muestra nombre con apellidos primero, escuelas y funciones vigentes. Menú derivado del backend y accesos directos sujetos a las mismas capacidades; clasificación Colaborador o Alumno y colaborador no concede permisos. Agenda exclusivamente: Mis pendientes, Atención y agenda, Mi cuenta. Perfiles sin funciones: aviso y cuenta. Dirección mantiene panel escolar y acceso separado a pendientes personales; su mandato no convierte todas las tareas/decisiones escolares en obligaciones propias. Se conservan el inicio del alumno y alternancia con trabajo autorizado.

Grupos Por atender, Agenda de hoy y En espera del usuario, con totales antes de paginar (50 por página). Orden: fechas vencidas, hoy, restantes por antigüedad e identificador estable; las fechas se interpretan en zona de la sede. Una solicitud aparece una sola vez, priorizando mensajes por responder. Propuestas vencidas vuelven a revisión mediante el mecanismo existente de vencimiento, aun con worker retrasado. Citas confirmadas de hoy aparecen en agenda antes del inicio; desde el inicio se muestra registro de asistencia y después del fin también inasistencia. No se infiere atención clínica realizada.

Pendientes: solicitudes y mensajes del usuario, asistencia, prácticas asignadas al supervisor, evaluaciones requeridas sin evaluar o con evidencia/rúbrica cambiada, tareas propias/suplidas y entregas por revisar, consultas expresamente asignadas, decisiones/cambios de tarea con función de Dirección de servicio explícita, respuestas publicadas de cuestionarios por revisar y turnos propios de caja iniciados. No se inventan fechas ni pendientes para competencias ya evaluadas sin logro; eso requiere seguimiento académico institucional.

Las capacidades incluyen consulta y operación según alcance en agenda, prácticas, evaluación, escuelas, caja, seguimiento, plan, cuestionarios, consultas, cumplimiento, informes, decisiones y capacidad institucional. No se agregan permisos nuevos ni se infiere que un colaborador sea supervisor. Las revisiones de escuela en conjunto permanecen en el panel de Dirección.

## API y controles

- GET /api/v1/staff/workspace/: metadatos, módulos, funciones, grupos, contadores y resultados paginados. group=attention|today|waiting y page; context=1 devuelve sólo capacidades. Sesión autenticada, MFA vigente conforme a configuración y Cache-Control privado/no-store.
- GET /api/v1/staff/appointments/?request=<UUID>: detalle limitado a una solicitud autorizada; 404 si no está disponible en el alcance y 400 para identificador inválido. Conserva contrato de listado; enlaces desde Mis pendientes llevan al registro concreto.
- Se reutilizan permisos de agenda, revisión académica, cobertura, caja y servicios. Se refuerza scopes para no reconocer suplencias cuyo titular esté revocado, inactivo o fuera de vigencia. No modifica ni borra nombramientos.
- Actualización al entrar, recuperar foco/visibilidad y cada 60 segundos con pantalla visible; después de operar se refresca la solicitud y al regresar los pendientes. Error explícito y reintento; no convierte fallas en listas vacías. Respuestas tardías del inicio se descartan.
- Resúmenes sin motivo clínico, teléfono, correo, notas internas o historial de mensajes. El detalle operativo conserva permisos y canales de aceptación existentes. Enlaces no autorizados no montan las pantallas correspondientes; las API conservan su propia autorización.

## Límites y validación institucional

Aporte parcial a ODO-OBJ-09, ODO-OBJ-11 y ODO-OBJ-12. No completa expediente clínico ni acreditación académica. No incorpora correo, WhatsApp, nuevas funciones clínicas, designaciones o cambios a confirmación de citas. Pendiente validación humana de prioridades y configuración real de responsables/recursos.

No se crean cuentas ficticias en producción. Preparación con respaldo, ensayo privado de recuperación, imágenes fijadas e inventario de aplicaciones protegidas; reversión mediante imágenes anteriores conservando datos recibidos.

## Verificación

61 casos backend aprobados en pruebas de espacio laboral, agenda, alumno, suplencias y administración. Recorridos reales de navegador: respuesta desde Mis pendientes, paso a espera del usuario, menú de agenda, redirección de ruta ajena, error/reintento, perfil sin funciones, separación de Dirección, alumno y doble perfil; regresión de propuesta y ambas vías de aceptación. Pruebas con Django/PostgreSQL temporal por socket privado; no se sustituyó la API con respuestas simuladas (se aborta una petición para verificar error de red). Compilación .next-demo/TypeScript aprobada. Captura de datos exclusivamente sintéticos: docs/capturas/colaborador-pendientes-0.45.0.png.

Paquete revisable: `deploy/demo/runtime/releases/0.45.0-20261103T131545Z`. Imágenes definitivas, respaldo y reversión fijados; restauración privada conserva 9,793 registros de 51 tablas pobladas. Sin publicación ni interrupción de producción durante la preparación.
