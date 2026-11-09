# Revisión del espacio del alumno — 28/10/2026

Estado: análisis y verificación; sin cambios en la aplicación ni despliegue.

## Conclusión

La experiencia de ingreso todavía está orientada al personal. Los permisos académicos delimitan la consulta del alumno, pero los menús, instrucciones y pantallas vacías no se adaptan a su función. Se recomienda un espacio propio centrado en sus prácticas, pendientes, evaluación y avance.

## Comprobación realizada

Se ingresó por HTTPS con una cuenta de alumno de cada escuela, se recorrieron ocho pantallas por cuenta y se consultaron los endpoints de lectura, cerrando las sesiones de verificación. No se crearon prácticas, ciclos, evaluaciones ni citas. Se revisaron StaffWorkspace, StaffDashboard, pantallas académicas/seguridad y permisos de academic.py y academic_assessment.py.

En ambas cuentas: un único registro académico propio, cero escuelas administrables, cero servicios/tareas/solicitudes operativas disponibles; opciones académicas sin listado de otras personas. Los filtros sobre prácticas y rotaciones de otro alumno devolvieron listas vacías. Esto no sustituye la prueba con registros existentes: el entorno publicado no tiene rotaciones, prácticas ni evaluaciones, por lo que se complementa con pruebas aisladas del módulo.

Al corte: 1,258 alumnos, un ciclo, cero rotaciones, prácticas, evaluaciones e informes. Los alumnos sin rotación no reciben ciclos disponibles. La ausencia de información es una condición operativa real, no debe representarse como desempeño cero o falta de cumplimiento.

Las evidencias de navegación contienen datos personales y se conservan sólo en `deploy/demo/runtime/student-experience-20261028/`.

Se ejecutaron y aprobaron **30 pruebas académicas** contra Django/PostgreSQL aislados por socket privado, incluyendo consulta propia, separación entre alumnos, captura, supervisión, revocación, informes individuales cerrados y exclusión de consolidados ajenos. Comprobaciones de Django, ausencia de migraciones pendientes y validación del esquema API aprobadas. Estos resultados no equivalen a una auditoría exhaustiva de toda la aplicación.

## Hallazgos

| Hallazgo comprobado | Efecto | Ajuste propuesto |
|---|---|---|
| Inicio común con Caja, Escuelas, Tareas, Plan y cuestionarios, Agenda, Capacidad y Decisiones | Distrae y sugiere funciones ajenas | Inicio y menú del alumno según capacidades reales |
| Instrucciones «Registra alumnos y supervisores» y «valida las prácticas» | Atribuye tareas de Dirección/supervisor al alumno | Hablar de mis prácticas, correcciones y resultados |
| Encabezado «Escuela de Salud» también para Odontología | Identidad escolar incorrecta | Encabezado derivado del registro académico propio |
| «No hay escuelas asignadas» en Escuelas | Confunde membresía escolar con permiso administrativo | Mostrar su escuela en el perfil; ocultar administración |
| Muchos filtros de institución/escuela/alumno en prácticas | Complica una consulta que sólo debe ser propia | Filtros de ciclo, servicio y estado; alumno fijo |
| Sin rotación, se pide configurar alumno/ciclo/rotación | El alumno no puede resolverlo | «Tu escuela aún no te asigna una práctica. Consulta a tu coordinación»; mostrar un contacto sólo si está confirmado |
| Evaluaciones muestra selector vacío sin explicación | No indica el siguiente paso | Estado vacío con explicación y regreso a Mi inicio |
| Seguridad muestra recuperación institucional y activación MFA | Mezcla procedimientos de autoridades con la cuenta personal | Mantener cambio de contraseña; mostrar seguridad adicional sólo según política/capacidad, sin desactivar protección |
| Login se presenta como acceso del personal y sugiere correo institucional | Puede impedir que el alumno identifique cómo ingresar | «Acceso de alumnos y colaboradores»; indicar matrícula para alumnos |
| Campus, semestre, grupo y periodo del Excel son antecedentes, no campos de ficha académica | Aún no constituyen un perfil académico visible y actualizable | Mostrar únicamente datos confirmados; planear ficha de inscripción con vigencia sin deducir prácticas |

## Experiencia propuesta

1. **Mi inicio.** Nombre con apellidos primero, matrícula, escuela y carrera; pendientes concretos, próximas actividades conocidas y avance propio. Si no hay asignaciones, explicación sencilla y siguiente paso. No inventar fechas ni porcentajes.
2. **Mis prácticas.** Servicio, sede, supervisor, periodo y objetivos asignados. Capturar participación real, tiempo y referencia de evidencia; corregir registros devueltos y consultar historial. Mantener validación por supervisor y protección de registros cerrados/revocados.
3. **Mis evaluaciones.** Criterios aplicables y autorizados en consulta, resultados y observaciones propias, con orientación sobre lo que necesita mejorar. Sin controles para evaluar, validar o cerrar ciclos.
4. **Mi avance e informes.** Tiempo enviado y validado claramente separados; progreso respecto a una meta sólo si existe una meta registrada. Informe individual disponible después de su publicación/cierre autorizado; nunca consolidado de otros alumnos. No presentar horas como acreditación automática.
5. **Mi cuenta.** Datos académicos de referencia y cambio de contraseña. Señalar contacto pendiente; una futura edición personal de correo/móvil deberá tener validación y auditoría, sin permitir cambiar matrícula, escuela o carrera libremente.

El directorio público puede mantenerse como enlace secundario de ayuda. Solicitar atención como usuario de servicios es un propósito distinto; no convertir automáticamente la cuenta escolar en cuenta de paciente ni mezclar agendas personales con asignaciones académicas.

## Prioridad de implementación

**Primera entrega: adecuación del espacio del alumno.** Obtener el contexto propio desde backend, con pertenencia académica y capacidades explícitas. Reutilizar datos y permisos actuales. Adaptar inicio, navegación, encabezados, login y mensajes vacíos. Ocultar módulos de operación/administración cuando no exista autorización, incluso al abrir la ruta directamente. No basta ocultar enlaces: conservar controles de API.

Distinguir Alumno, Colaborador y Alumno y colaborador. La clasificación no concede funciones; los nombramientos vigentes determinan el espacio laboral. Una persona con ambos perfiles debe poder cambiar de espacio sin perder sus permisos legítimos y sin cruzar escuelas. No usar la ausencia de acceso a Dirección como único criterio para identificar a un alumno.

**Segunda entrega: claridad académica.** Resumen propio, pendientes de corrección, criterios consultables, resultados e informe individual. Evitar nuevos avisos que prometan mensajería inexistente. Si no hay objetivos, rúbricas o metas institucionales, mostrarlos pendientes de configuración.

**Trabajo de las escuelas, en paralelo.** Definir ciclos y fechas, confirmar denominaciones de carreras, registrar servicios/supervisores, asignar rotaciones, grupos y metas, y completar los contactos pendientes. La importación de cuentas no resuelve estas asignaciones.

## Criterios de aceptación

- Alumno de Salud y de Odontología ve su escuela correcta, identidad propia y sólo navegación académica útil.
- Una cuenta sin asignaciones recibe orientación; no instrucciones administrativas ni porcentajes de avance ficticios.
- Con asignaciones reales puede capturar su práctica, corregir devoluciones y consultar evaluación/informe propio según su estado.
- No puede consultar datos académicos de otro alumno ni crear ciclos, registrar personas, evaluar, validar o cerrar ciclos.
- Administración, Caja, agenda operativa y recuperación institucional no aparecen sin capacidad específica. Escribir la URL no amplía permisos.
- Cuenta con doble perfil conserva funciones laborales autorizadas en un espacio separado. Revocaciones se reflejan sin depender sólo de la clasificación.
- Teclado, móvil, estados vacíos, errores y preservación de borradores verificados.
- Pruebas de API con datos en ambas escuelas, informes consolidados y cambios de rol en PostgreSQL aislado; sin introducir registros de prueba en producción.
- Preparar paquete y pedir autorización específica antes de publicar.

Relacionado parcialmente con ODO-OBJ-09 y ODO-OBJ-11; no declara completo el expediente, la evaluación institucional ni el alcance clínico.
