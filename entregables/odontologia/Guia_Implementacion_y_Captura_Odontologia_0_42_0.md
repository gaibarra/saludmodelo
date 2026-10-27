# Escuela de Odontología

## Funciones implementadas y plan de captura

**Versión de referencia: 0.42.0 · Corte: 26/10/2026**

## 1. Propósito y alcance de esta guía

Documento de trabajo exclusivo de la Escuela de Odontología. Describe las funciones disponibles en Salud Modelo hasta la versión publicada 0.42.0 y organiza la captura necesaria para utilizarlas. Corte documental: 26 de octubre de 2026. Dirección de referencia: SOSA CORREA MARIO.

Acceso: https://plansaludmodelo.online/personal. Las rutas indicadas son relativas a ese sitio. Los botones y datos disponibles dependen de los permisos vigentes. Esta guía se basa en las publicaciones verificadas y en el código actual; no constituye un nuevo inventario en tiempo real de capturas efectuadas después del último despliegue.

La cuenta del usuario de servicios permite solicitar atención en ambas escuelas. Las cuentas del personal, permisos, solicitudes, agendas y registros académicos se administran en el ámbito autorizado de cada escuela. Esta guía no autoriza consultas cruzadas ni asigna personas a cargos.

Distinción para la puesta en operación: “implementado” significa que la función existe y fue publicada; “pendiente de captura” significa que Dirección debe introducir o confirmar datos reales. La disponibilidad técnica no sustituye la validación institucional del servicio ni del expediente clínico.

## 2. Funciones implementadas que puede utilizar la escuela

| Módulo y acceso | Qué está disponible | Qué necesita para operar |
| --- | --- | --- |
| Cuentas — Escuelas /escuelas | Crear, consultar, editar, dar de baja y reactivar; tipo Alumno, Colaborador o ambos; correo y móvil; búsqueda y apellidos primero. | Revisar cuentas existentes, clasificar y corregir contacto. La baja conserva historial. |
| Alta de alumnos — Escuelas o /academico | Alta conjunta de cuenta y registro académico; alta académica para una cuenta existente. | Correo, móvil, matrícula y programa reales. No duplicar cuentas. |
| Servicios y funciones — /escuelas y /administracion | Servicios por escuela, confirmación, nombramientos con vigencia, revocación y suplencias. | Servicio/sede correctos; personas autorizadas y fechas de cobertura. |
| Portal — /portal/cuenta | Registro persistente de usuario de servicios, ingreso, solicitudes y consulta de novedades propias. | Usuario captura sus datos y solicita un servicio habilitado. Crear cuenta no crea una cita. |
| Agenda — /agenda y /solicitudes-servicio | Recursos por sede, reserva temporal, propuestas, aceptación por cuenta o teléfono, cancelación, reprogramación y asistencia. | Responsable de atención y agenda vigente y recursos reales habilitados por servicio. |
| Académico — /academico | Ciclos, alumnos, rotaciones, supervisores, prácticas, revisión y seguimiento por alumno. | Ciclo y fechas oficiales, alumnos y supervisores autorizados; referencias a evidencia. |
| Evaluación — /academico/evaluaciones | Competencias, rúbricas versionadas, evaluación con prácticas validadas, informes y cierre/reapertura. | Criterios y niveles aprobados por la escuela; evaluación fundamentada por supervisor. |
| Caja — /caja | Turnos, fondo inicial, cobros, ingresos, retiros, devoluciones, arqueo y cierre. | Responsable por turno, horario e importes reales. Sólo efectivo en MXN. |
| Gestor de trabajo — /personal/plan, /seguimiento y /capacidad | Cuestionarios y evidencias, revisión, tareas, capacidad, ausencias, dependencias y seguimiento. | Alcance y fichas revisadas; responsables, fechas y capacidad reales. |
| Gobierno y reportes — /consultas, /decisiones, /cumplimiento y /reportes | Consultas internas, decisiones, seguimiento de cumplimiento e informes semanales conservados y revisados. | Fundamentos, evidencias, revisores y destinatarios autorizados. No implica cumplimiento certificado. |
| Acceso y trazabilidad — /seguridad | Cambio de contraseña, restricciones por función, versiones e historial. | Cada persona usa su cuenta; las cuentas protegidas requieren gestión institucional. |

## 3. Servicios de esta escuela: revisión inicial

Los siguientes son los servicios operativos identificados en la última publicación documentada. Revisar cada ficha antes de abrir solicitudes; una ficha visible o confirmada no acredita por sí sola que la agenda esté lista.

| Servicio | Captura o confirmación puntual |
| --- | --- |
| Clínica Dental | Confirmar sede, contacto y horario reales. Identificar cada sillón/consultorio disponible y los profesionales habilitados. Asignar responsable de atención y agenda; seleccionar todos los recursos que una propuesta utilizará. |

El servicio “Odontología · DEMO” fue retirado de operación y conserva sus referencias históricas. Trabajar sobre Clínica Dental; no recrear el DEMO ni borrar historial.

Existen antecedentes de 56 altas de colaboradores de Odontología desde el archivo autorizado, además de la cuenta preexistente de Dirección. Es una referencia histórica, no un conteo actualizado. Revisar el directorio y la relación de cuentas de la escuela antes de repetir altas.

Un sillón registrado como recurso permite controlar reservas; no registra por sí mismo procedimiento, esterilización, material consumido o actividad del alumno. La cuenta del profesional usada como recurso tampoco sustituye su nombramiento ni la asignación del supervisor académico.

En la verificación del despliegue de agenda del 26/10 no se crearon recursos ni nombramientos. No asumir que permanecen vacíos: consultar la cobertura actual en Atención y agenda y completar sólo los faltantes. Si una sede o dato institucional necesita una modificación que la pantalla no permite, enviar la corrección a la administración institucional; no crear sedes o servicios duplicados para resolverla.

## 4. Secuencia de captura para poner en operación lo publicado

Orden recomendado: completar A1–A5 antes de recibir solicitudes; completar A6–A8 antes de exigir prácticas/evaluaciones; A9 aplica si el servicio cobrará en efectivo. Dirección designará nombres y fechas reales en la hoja de control del apartado 7.

| Acción y quién la realiza | Dónde y qué capturar | Resultado que debe comprobarse |
| --- | --- | --- |
| A1. Depurar cuentas — Dirección | Escuelas → Alumnos y colaboradores. Buscar antes de crear. Revisar apellidos, nombre, usuario, correo, móvil y estado. Clasificar cada cuenta Por clasificar con información confirmada. | Una cuenta por persona; clasificación correcta. “Colaborador” no asigna automáticamente funciones. Autoridades o cuentas compartidas se canalizan a gestión institucional. |
| A2. Activar uso individual — cada titular | Ingresar con la cuenta entregada y usar Cambiar contraseña en /seguridad. Revisar que sólo aparezca su ámbito autorizado. | Ingreso correcto y contraseña personal. No colocar contraseñas en esta guía, hojas de captura ni listas compartidas. |
| A3. Confirmar catálogo — Dirección | Escuelas: revisar nombre, escuela, sede y confirmación de cada servicio real. Acordar horario de atención, contacto y alcance; solicitar actualización de datos no editables. | Servicio correcto, no archivado y sin duplicados. La confirmación del servicio y su habilitación para recibir solicitudes son comprobaciones distintas. |
| A4. Nombrar funciones — Dirección/autoridad habilitada | Escuelas → Asignar función de colaborador: persona, servicio, función, desde, hasta y justificación. Registrar responsable de atención y agenda por servicio; responsable de servicio y supervisor clínico según operación. Suplencias en Administración, vinculadas al titular. | Cobertura vigente y sin vacíos. La vigencia del suplente queda dentro de la del titular. No autoasignarse funciones; otra autoridad habilitada debe otorgarlas. |
| A5. Registrar recursos — Dirección | Escuelas → Configurar recursos y reservas de agenda: nombre, tipo (consultorio/sillón/profesional), sede, servicios autorizados y estado activo. Para profesional, seleccionar su cuenta. Revisar plazo de aceptación por servicio. | Recursos existentes y localizables, sin duplicados. Plazo predeterminado: 24 horas; configurable entre 1 y 168 horas, nunca más allá del inicio propuesto. El catálogo indica servicio habilitado. |
| A6. Registrar alumnos — Dirección o gestión académica autorizada | Crear cuenta: tipo Alumno o ambos, apellidos, nombre, usuario, correo, móvil, contraseña inicial, matrícula y programa. Si ya tiene cuenta: Académico → Configurar núcleo académico → Registrar alumno; elegirla y completar contacto, matrícula y programa. | Cuenta y registro académico persistentes. El móvil admite diez dígitos mexicanos o formato internacional con +. Una persona ya registrada no se vuelve a dar de alta. |
| A7. Crear ciclo y rotaciones — gestión académica autorizada | Académico → Configurar núcleo académico. Nuevo ciclo: código, nombre, inicio y fin. Asignar rotación y supervisor: alumno, ciclo, servicio, supervisor, grupo, inicio, fin y meta de minutos cuando corresponda. | El ciclo aparece en Evaluaciones. Fechas dentro del ciclo; supervisor con nombramiento que cubra la rotación y distinto del alumno. Las metas deben ser acordadas, no inventadas. |
| A8. Definir rúbricas — Dirección/autoridad académica habilitada | Competencias e informes de cierre → ciclo → Rúbricas y competencias. Capturar servicio, código, nombre, criterio observable, programa si aplica, entre dos y seis niveles, mínimo, obligatoriedad y fundamento. | Rúbrica aprobada institucionalmente, con versión. No confundir mínimo de desempeño con acreditación automática. |
| A9. Preparar caja — Dirección y responsable de turno | Caja: asignar servicio, persona e inicio/fin de turno. Al comenzar, el responsable registra el fondo contado. Acordar conceptos e importes autorizados antes de cobrar. | Un responsable identificable y una caja abierta por servicio. No registrar importes de ensayo ni usar cobros para simular atención. |
| A10. Organizar seguimiento — responsables y revisores nombrados | Cuestionarios/ayudas: adaptar y revisar fichas antes de publicar. Seguimiento/Capacidad: tareas, responsables, fechas, esfuerzo, disponibilidad, ausencias y dependencias reales según los campos habilitados. | Plan verificable con revisión independiente. No convertir automáticamente horas de tareas en prácticas académicas. |
| A11. Revisar primer recorrido real — Dirección y responsables | Revisar la primera solicitud real hasta su resolución, la primera práctica real hasta su revisión y el primer cierre de caja si aplica. Anotar incidencias y evidencia sin copiar información clínica a este documento. | Cada operación identifica persona, fecha, servicio y estado; incidencias asignadas para solución. No crear pacientes o alumnos ficticios para llenar indicadores. |

## 5. Qué debe capturarse durante la operación diaria

| Momento / responsable | Información concreta | Regla de operación |
| --- | --- | --- |
| Solicitud — usuario de servicios | Servicio real, sede preferida, disponibilidad, día opcional y motivo general breve. | No solicitar historia clínica en el motivo. La solicitud queda pendiente de revisión. |
| Revisión — responsable de atención y agenda | Mensajes para pedir aclaraciones, notas internas cuando correspondan y resultado del contacto. | La respuesta del usuario vuelve a revisión. Distinguir mensajes visibles y notas internas. |
| Propuesta — responsable de atención y agenda | Inicio y fin, sede, recursos e instrucciones. | Reservar todos los recursos que se usarán, en la misma sede; la aplicación bloquea solapamientos. Verificar zona horaria del dispositivo y de la sede. |
| Aceptación — usuario o responsable que llamó | Desde la cuenta: aceptación de la propuesta vigente. Por teléfono: fecha de llamada, persona contactada y observación de aceptación expresa. | Una llamada sin respuesta no confirma. No sustituir la aceptación de cita por consentimiento clínico. |
| Cambio o rechazo — responsable/usuario según permiso | Motivo de no disponibilidad, retiro, cancelación o petición de otro horario. | Si vence la propuesta, vuelve a revisión. Reprogramar cancela explícitamente la anterior y exige nueva propuesta y aceptación. |
| Asistencia — responsable de atención y agenda | Asistió o No asistió; motivo de cualquier corrección. | Asistencia desde el inicio; inasistencia después del fin. No acredita procedimiento clínico realizado. |
| Práctica — alumno asignado | Actividad, fecha, minutos, competencia, referencia de evidencia y referencia de actividad cuando corresponda. | Capturar participación propia y real. Son referencias textuales; no asumir que el módulo académico admite adjuntos clínicos. |
| Revisión y evaluación — supervisor | Validar, devolver o anular con fundamento; evaluar nivel y justificarlo mediante prácticas validadas de la rotación. | Una captura del alumno no equivale a práctica validada ni competencia acreditada. |
| Movimiento de caja — responsable del turno | Importe neto, concepto y referencia administrativa; devolución vinculada al cobro. | Sólo efectivo MXN. No incluir diagnósticos; no borrar ni editar movimientos históricos. |
| Cierre de caja — responsable del turno | Entregas realizadas, efectivo contado, diferencia y explicación cuando exista. | Comparar saldo esperado y conteo real; conservar folios y revisión institucional. |
| Control de Dirección — diario y semanal | Pendientes de solicitudes, cobertura próxima a vencer, prácticas sin revisar, evaluaciones faltantes e incidencias de caja. | Entrar a las bandejas: no hay avisos automáticos de citas por correo, SMS o WhatsApp. |

## 6. Evaluación, informes y cierre académico

- Antes de cerrar: comprobar alumnos y rotaciones completos, prácticas revisadas y competencias evaluadas; resolver pendientes o identificarlos expresamente.

- Generar un informe de cierre vigente; revisar consolidado de la escuela y vista individual por alumno. Puede imprimirse o guardarse en PDF desde el navegador.

- Al terminar el ciclo, registrar motivo de cierre y reconocer pendientes si los hay. Si cambiaron datos después del informe, generar una nueva versión antes de cerrar.

- Para corregir un ciclo cerrado, la autoridad habilitada debe reabrirlo con motivo; después se genera otro informe y se cierra nuevamente. El historial anterior permanece.

- Los alumnos consultan sus informes individuales cerrados. El documento no sustituye actas, constancias oficiales ni reglas de acreditación escolar.

## 7. Hoja de control para Dirección

Completar esta hoja de trabajo fuera de la aplicación; no es un módulo nuevo. No contiene designaciones automáticas. Si la pantalla rechaza una operación por permisos, revisar el nombramiento o solicitar gestión institucional, sin compartir cuentas.

| Entregable de captura | Persona designada / fecha compromiso | Evidencia de cierre / estado |
| --- | --- | --- |
| A1–A2. Cuentas revisadas y acceso individual | Por designar / por acordar | Pendiente de comprobar |
| A3. Fichas y sedes confirmadas | Por designar / por acordar | Pendiente de comprobar |
| A4. Titular y suplencias por servicio | Por designar / por acordar | Nombramientos y vigencias: ______ |
| A5. Recursos y habilitación de solicitudes | Por designar / por acordar | Servicios habilitados / incidencias: ______ |
| A6. Alumnos y contacto completos | Por designar / por acordar | Registros verificados / faltantes: ______ |
| A7–A8. Ciclo, rotaciones y rúbricas | Por designar / por acordar | Ciclo y aprobación institucional: ______ |
| A9. Turnos y reglas de caja, si aplica | Por designar / por acordar | Responsables / fondo contado: ______ |
| A10–A11. Seguimiento y primer recorrido real | Por designar / por acordar | Incidencias / responsable de resolución: ______ |

Ficha previa por servicio para recabar información: nombre oficial; sede exacta; contacto confirmado; horario operativo acordado; titular de agenda y vigencia; suplente y vigencia; responsable del servicio; supervisores; inventario de recursos con identificadores físicos; plazo de aceptación; si operará caja; incidencia pendiente y persona que la resolverá. Sólo trasladar a la aplicación los campos habilitados; los demás son acuerdos preparatorios para validar con Dirección.

## 8. Límites y pendientes que no deben confundirse con captura

No está terminado el expediente clínico especializado. No utilizar motivos de cita, cuestionarios administrativos o referencias académicas como sustitutos de historia clínica, evolución, prescripción o consentimiento. La aceptación de una cita sólo acredita acuerdo de horario.

Quedan fuera de esta entrega la verificación de correo/móvil, recuperación de contraseña para el usuario de servicios, mensajes externos automáticos, otros medios de pago, facturación fiscal y acreditación académica automática. La IA externa permanece desactivada; no decide tratamientos ni calificaciones.

El personal ingresa con contraseña conforme a la excepción operativa autorizada. La clasificación de cuenta no cambia ese mecanismo ni concede permisos clínicos. No modificar la seguridad técnica como parte de estas tareas de captura.

| Objetivo odontológico | Avance utilizable y límite |
| --- | --- |
| ODO-OBJ-09 | Alumnos, rotaciones, prácticas, supervisión y rúbricas disponibles; pendiente vinculación completa con la atención clínica. |
| ODO-OBJ-11 | Cuentas, funciones, restricciones, versiones y respaldo implementados; protección integral del expediente y validación institucional pendientes. |
| ODO-OBJ-12 y 13 | Agenda con recursos, propuestas, aceptación, cancelaciones e inasistencia disponible; falta configurar recursos/personas reales y validar uso. Sin recordatorios externos. |
| ODO-OBJ-14 | Caja en efectivo disponible; no equivale a presupuesto, saldo ni integración con tratamiento. |
| ODO-OBJ-18 | Informes académicos y operativos disponibles; no constituye aún informe clínico integral. |
| Otros objetivos clínicos | Historia odontológica, odontograma, plan/evolución, imágenes clínicas, consentimientos, prescripción, materiales, esterilización y laboratorio requieren desarrollo/validación específicos; no se declaran implementados por esta guía. |

Los 19 objetivos y sus criterios de logro permanecen en Objetivos_Expediente_Integral_Odontologia.md, dentro de esta misma carpeta. Esta guía de captura no los sustituye ni declara concluidos.

## 9. Fuentes internas y control de actualización

Base documental: docs/DECISIONES.md (publicaciones hasta 0.42.0), docs/BACKLOG.md, docs/CUENTAS_ESCOLARES_0_42_0.md, docs/ATENCION_AGENDA_0_41_0.md, docs/ENTREGA_0_33.md, docs/ENTREGA_0_34.md, docs/CAJA_0_39.md y docs/SEPARACION_ESCUELAS_0_38_1.md. Las notas antiguas “pendiente de publicar” se interpretan conforme a las decisiones de despliegue posteriores.

La guía no modifica registros de la aplicación. Actualizar este documento cuando cambien los campos, permisos o procedimientos; Dirección debe validar la captura y los acuerdos operativos de su escuela.
