# Backlog trazable y estado

Ningún módulo asistencial está aceptado. Este backlog conserva el alcance íntegro; los códigos de paquete son internos, no códigos inventados del plan.

**Prioridad central confirmada el 30/09/2026:** Dirección debe consultar durante todo el ciclo y obtener al cierre la información completa de las prácticas de cada alumno en todos los servicios. Las seis áreas públicas son iniciales; el seguimiento debe admitir el catálogo institucional completo. El portal y las solicitudes son una entrada a este proceso, no evidencia de práctica realizada. Véanse decisiones 147–151.

Próximo desarrollo transversal dentro de P18, conectado con P09–P17 y P20: expediente académico por alumno/ciclo, asignación de rotación y supervisor, registro de participación y evidencia, revisión del supervisor, tablero de Dirección e informes individuales/consolidados de cierre. Estado: núcleo de alumnos/ciclos/rotaciones, captura, revisión, historial y consulta transversal implementados en 0.33; rúbricas, evaluaciones y versiones de informes individuales/consolidados con cierre documental y reapertura implementados en 0.34. Metas, contenidos de competencias/rúbricas y reglas formales de acreditación por confirmar institucionalmente. No reutilizar automáticamente horas de tareas administrativas como horas de prácticas acreditadas.

| Paquete | Fuente | Resultado / aceptación | Estado |
|---|---|---|---|
| P01 | Preguntas comunes, nueve unidades, C03–C11, C12/C13/C15 | Inventario literal, enlaces, 120+54+3 registros, códigos y conciliación | Implementado; vista previa generada, importación aprobada probada con datos sintéticos |
| P02 | C27; prompt §§3,7,16.2–4,8 | Acceso, alcance de servicio vigente, captura versionada, conflicto 409, revisión por otra persona | Implementado para recorrido inicial; nombramientos y revocación desde interfaz implementados en 0.2; MFA implementado en 0.9; suplencias temporales de nombramientos implementadas en 0.20; integración con tareas del titular y avisos internos implementada en 0.21; reservas y redistribución explícita por cambios aprobados implementadas en 0.28; recuperación excepcional MFA de cuentas institucionales elegibles implementada en 0.30; contraseña olvidada/cuentas técnicas o compartidas y validación operativa pendientes |
| P03 | C27; prompt §§4–5,16.1,14 | 177 fichas específicas completas y revisadas, entrevista y usabilidad por servicio | Editor, historial, revisión y publicación implementados; 177 borradores específicos con referencias y consultas privadas incorporados en 0.3. Paquete offline de 177 fichas y protocolo de revisión preparados (ENTREGA_VALIDACION_INSTITUCIONAL.md); adaptación y aceptación humana pendientes (0 revisadas institucionalmente) |
| P04 | C13,C15,C16; prompt §§6,16.5–7,13 | Documentos privados, extractores aislados, localizadores, OCR, vigencia, retención y antivirus | TXT/CSV, PDF, DOCX, XLSX, PNG/JPEG y OCR implementados con límites; antivirus, sandbox, localizadores y cotejo humano en 0.5. Retención y corpus institucional pendientes |
| P05 | C01–C20, N01–N60, F01–F17 | Matriz norma/numeral → obligación → proceso → pregunta → evidencia → prueba → aprobación | Matriz versionada, catálogo N01–N60/C01–C20, trazabilidad, pruebas, revisión independiente y exportación JSON implementados en 0.7. Vigencia/aplicabilidad y aceptación institucional por verificar |
| P06 | C25,C27; prompt §§9,16.6,11–12 | OpenAI/DeepSeek, contratos, políticas de salida, citas verificadas, cuotas, fallos y corpus | Adaptadores, contrato, cola, políticas, cuotas por servicio/usuario, cancelación/rechazo, citas y borradores implementados en 0.6; entrevista privada persistente con aclaraciones autorizadas implementada en 0.10; corpus sintético offline de 54 casos y evaluador implementados (EVALUACION_IA.md); acciones explícitas suggest/explain/interview/extract y autorización por acción en 0.11; review con autorización independiente de texto versionado implementado en 0.12; comparación de contradicciones entre fragmentos autorizados implementada en 0.13; borrador de informe por pregunta y antecedente guardado autorizado para guía implementados en 0.14; informes integrales, memoria entre preguntas/servicios y evaluación humana pendientes; sin llamadas reales |
| P07 | C21–C26; prompt §§10–11 | Calendario C22, línea base 354 h, tareas, dependencias, métricas y avisos hábiles | Tablero, calendario/dependencias por servicio, propuestas y aprobación de línea base, horas, cierre independiente y avisos hábiles implementados en 0.8. Informe semanal local y exportación implementados en 0.14; registro de decisiones con resolución independiente e historial e integración semanal en 0.15; capacidad/ausencias y distribución entre servicios con aprobación independiente implementadas en 0.16; versiones fijas y aprobación independiente de informes implementadas en 0.17, retiro/sustitución con historial en 0.18; avisos de decisiones consultables y acuse personal en 0.19; generación programada de borradores implementada en 0.22 y recuperación explícita de semanas omitidas en 0.23; distribución interna explícita y acuse personal implementados en 0.24; correcciones versionadas de minutos por su autor implementadas en 0.26; comparación diaria de carga de tareas y capacidad/ausencias aprobadas implementada en 0.27; reservas/presupuestos, redistribución explícita, dependencias entre servicios e historial paginado implementados en 0.28; correcciones administrativas de minutos con revisión independiente implementadas en 0.29; archivo de informes e historial de borradores completamente paginados en 0.31; captura/aprobación institucional, canal externo, otras frecuencias y casos excepcionales de acceso pendientes |
| P08 | C15,C18,R12; prompt §14 | Despliegue, MFA, respaldos cifrados, restauración RPO 1 h/RTO 4 h y monitoreo | Plantillas sin instalar; respaldo age y restauración sintética aislada implementados y probados (RECUPERACION.md). MFA y recuperación con segundo factor implementados en 0.9; monitoreo y alertas locales implementados (MONITOREO.md); recuperación excepcional MFA acotada implementada en 0.30; supervisión externa/5xx, recuperación de contraseña/cuentas excluidas, copia externa, PITR/retención y RPO/RTO de producción pendientes |
| P09 | R01–R04, C15,C18 | Identidad, representación, agenda concurrente, privacidad y supervisión | Cuenta de paciente, solicitudes propias y confirmación manual por servicio implementadas en 0.32 detrás de bandera apagada; verificación de correo, representación, agenda concurrente y políticas de privacidad/retención pendientes |
| P10 | OD01–OD10,R05,C03 | Tratamiento dental, odontograma, consentimientos y cobro | Pendiente |
| P11 | FI01–FI10,R06,C04,C15,C18 | Expediente de Fisioterapia, entrevista inicial, continuidad y archivo histórico | [Plan de integración](PLAN_EXPEDIENTE_FISIOTERAPIA.md) preparado el 28/11/2026. Validación institucional e implementación pendientes |
| P12 | NU01–NU08,R07,C05 | Mediciones, fórmulas versionadas y planes | Pendiente |
| P13 | PS01–PS09,R08,C06 | Casos, participantes, crisis, privacidad | Pendiente |
| P14 | DE01–DE09,C07 | Pruebas, protocolos, resultados y equipos | Pendiente |
| P15 | AP01–AP08,C08 | Actos confirmados, primera atención y referencias | Pendiente |
| P16 | SC01–SC09,C09 | Comunidad, laboral, educativo y convenios | Pendiente |
| P17 | JU01–JU08,C10 | Jurídico condicionado, conflictos, custodia y plazos | Pendiente de confirmación e implementación |
| P18 | TR01–TR12,R09–R11,C11; prioridad de Dirección 30/09/2026 | Referencias, finanzas, caja, docencia, recursos y administración | Núcleo docente inicial implementado en 0.33: alumnos, ciclos, rotaciones/supervisores, participaciones y revisión, historial y resumen transversal. Rúbricas/evaluaciones e informes individuales y consolidados con cierre documental/reapertura implementados en 0.34. Acreditación formal, evidencias adjuntas, sustitución de supervisores, integración clínica y demás subáreas pendientes |
| P19 | Identidad visual y landing; C14,C18,C21 | Landing/portal con contenidos aprobados y pruebas por unidad | Portal inicial con seis áreas y pestañas implementado en 0.32; textos y sedes propuestos requieren revisión institucional, prueba humana y publicación separada |
| P20 | C18,C22,C26,C27; prompt §17 | Exportaciones, actas, paquetes Codex, pruebas E2E, evaluación humana y aceptación | Recorrido E2E del gestor y acceso móvil probados; paquete de revisión, acta y 27 plantillas de usabilidad preparados; ejecución humana y aceptación pendientes |

Punto 4 atendido en 0.8: seguimiento y calendario por servicio, dentro de los límites de ENTREGA_0_8.md. Punto 5: preparación técnica de la validación institucional realizada mediante paquete offline verificable (177 fichas, servicios, responsables, reglas y protocolo de usabilidad); decisiones y pruebas con personas todavía pendientes. Punto 6 iniciado: cifrado y ensayo de restauración sintética implementados y probados; MFA implementado en 0.9 con activación, recuperación y revocación de sesiones. Monitoreo y alertas locales implementados con señal del trabajador y plantillas sin instalar. Se conservan supervisión externa, agregación de errores web, canales autorizados, recuperación excepcional y operación de claves como pendientes. Entrevista persistente incorporada en 0.10; Evaluación offline preparada con 54 casos sintéticos, verificación de contratos y rúbrica humana (EVALUACION_IA.md); siguen pendientes corpus específico autorizado, salidas reales y evaluación institucional. Acciones iniciales explícitas incorporadas en 0.11 (ENTREGA_0_11.md). Review con autorización específica y versionada del texto implementado en 0.12 (ENTREGA_0_12.md). Comparación de contradicciones entre fuentes autorizadas incorporada en 0.13 (ENTREGA_0_13.md). Informes por pregunta y antecedente autorizado acotado incorporados en 0.14; resumen semanal local calculado desde registros reales. Siguen pendientes informes integrales, memoria entre preguntas/servicios y validación humana; se conservan todos los pendientes operativos. Copia externa, custodia/retención y RPO/RTO de producción siguen pendientes; siempre usar recursos aislados y no activar producción. Se conservan ampliaciones pendientes de P07. El punto 3, matriz de cumplimiento, se implementó en 0.7. Los pendientes de entrevista de 0.6 se atienden parcialmente en ENTREGA_0_10.md; se conservan evaluación humana, nuevas acciones y memoria externa autorizada. La base de IA con políticas de salida y citas verificadas está implementada en 0.6. Documentos binarios y OCR implementados en 0.5 dentro de sus límites. Extracción TXT/CSV y revisión documental implementadas en 0.4; no declarar soporte documental completo. Borradores específicos y consulta humana implementados en 0.3. Administración inicial, nombramientos, revisión/publicación de ayudas y recorrido Playwright quedaron implementados en 0.2. Las 177 propuestas siguen pendientes de adaptación y revisión institucional; no declarar cobertura del 100 % por disponer del editor. Conservar historial al introducir cada cambio. La actualización de una segunda fuente cuenta desde 0.28 con propuesta, revisión independiente y retiro explícito de publicación/validación; la importación sigue siendo explícita y no constituye aceptación institucional.

Continuación 0.15: registro de decisiones por servicio implementado y probado; conserva resolución independiente, historial, reintentos y vínculo de tarea sin ejecutar cambios. Ver ENTREGA_0_15.md. Permanecen capacidad/ausencias, ampliaciones de avisos, validación institucional y el alcance clínico íntegro pendiente.

Continuación 0.16: capacidad y ausencias diarias por persona e institución implementadas con distribución entre servicios, revisión independiente e historial. Ver ENTREGA_0_16.md. Quedan captura y aprobación de datos reales, suplencias, avisos, informes aprobados/programados y los pendientes institucionales, clínicos y operativos anteriores. No hay comprobación de capacidad entre instituciones ni reserva automática de tareas.

Continuación 0.17: informes semanales conservados con huella de contenido, revisión independiente y exportación de versión y resolución. Ver ENTREGA_0_17.md. Quedan programación/envío por canal autorizado, sustitución/retiro formal de informes, suplencias, avisos y todos los pendientes clínicos, institucionales y operativos anteriores.

Continuación 0.18: retiro y sustitución formal de informes implementados con motivo, actor, fecha y vínculo histórico; contenido y resolución original preservados. Ver ENTREGA_0_18.md. Pendiente programación/envío, suplencias, avisos y validación institucional; sin cambios al estado de los módulos clínicos ni operación de producción.

Continuación 0.19: avisos personales de decisiones pendientes con calendario confirmado, niveles 0/2/3 días hábiles y acuse por persona/versiones/nivel. Ver ENTREGA_0_19.md. Son avisos al consultar, sin cola ni envío: permanecen programación, canales autorizados, suplencias, configuración de umbrales y los demás pendientes institucionales, clínicos y operativos.

Continuación 0.20: suplencia temporal vinculada a nombramiento, mismo servicio/rol, vigencia acotada y revocación vinculada implementadas. Ver ENTREGA_0_20.md. No transfiere tareas ni avisos ni autoriza salida de datos a IA por herencia; integraciones automáticas, informes programados y pendientes clínicos/institucionales/operativos permanecen abiertos.

Continuación 0.21: suplencias vigentes integradas con actuación en tareas del titular, avisos de atraso/dependencia y avisos personales de decisiones; identidad propia, trazabilidad y revisión independiente conservadas. Ver ENTREGA_0_21.md. Quedan coordinación/capacidad/ausencias automáticas, informes programados, canales externos y demás pendientes clínicos/institucionales/operativos.

Continuación 0.22: programación por servicio de borradores semanales conservados, con revalidación de autorización, pausa, control de duplicados e identificación de origen automático. Ver ENTREGA_0_22.md. Trabajador/temporizador no activado en producción. Quedan distribución y seguimiento de entrega, semanas omitidas, otras frecuencias y los demás pendientes del plan.

Continuación 0.23: recuperación explícita de una semana completa omitida, con autorización actual, motivo, origen distinguible y unicidad compartida con generación automática. Ver ENTREGA_0_23.md. Sin reconstrucción histórica del estado, distribución ni activación de producción. Otras frecuencias, canales autorizados, capacidad/ausencias, piloto y alcance clínico/administrativo siguen pendientes.

Continuación 0.24: distribución interna explícita de informes aprobados, bandeja personal, permisos actuales y acuse de lectura implementados. Ver ENTREGA_0_24.md y CIERRE_PILOTO_GESTOR.md. No activa canales externos ni producción; piloto requiere responsables, contenido revisado y ejecución humana. Se mantiene el alcance clínico/administrativo pendiente.

Continuación 0.25: paginación por identificador de destinatarios, entregas e informes recibidos; selección conservada entre páginas y autorización vigente en cada consulta. Ver ENTREGA_0_25.md. Se elimina el límite total de 500 en esos listados; páginas de hasta 100. No resuelve paginación de otros módulos ni cambia los pendientes institucionales, clínicos y operativos.

Continuación 0.26: ajustes de minutos por el autor original, historial y anulación sin borrado, versión concurrente y totales efectivos en tablero e informes nuevos. Ver ENTREGA_0_26.md. Traslado de fecha/tarea requiere anular y registrar aparte; autorización administrativa sobre horas ajenas, paginación del historial, capacidad/reserva y los pendientes institucionales, clínicos y operativos se conservan.

Continuación 0.27: diagnóstico semanal por titular y día entre estimaciones de tareas comprometidas abiertas y capacidad aprobada asignada al servicio, considerando ausencias/calendario y vigencia del nombramiento. Ver ENTREGA_0_27.md. No reserva minutos ni reasigna; reserva explícita, simulación de propuestas, redistribución y consumo de reserva institucional permanecen pendientes, junto con piloto, clínica y operación.

Continuación 0.28: reservas por tarea integradas con aprobación/simulación, control institucional de presupuestos base/reserva y consumo real por categoría de cada entrada, redistribución explícita mediante cambios aprobados, dependencias entre servicios con autoridad en ambos, historial completo paginado y actualización de fuente con revisión independiente/retirada de publicación y validación. Ver ENTREGA_0_28.md. Piloto por definir en Teams el 29/09/2026 a las 10:00 con Carla Amira Leon Pinto; presupuestos/usuarios reales, canal externo y sus datos/autorización, procedimientos excepcionales, activación aislada y aceptación institucional permanecen pendientes. No se declara cerrado el gestor en operación ni el alcance clínico.

Continuación 0.29: solicitudes administrativas de corrección de minutos ajenos, revisión por otra persona de Dirección distinta del autor, revalidación de autoridad/versión, límite diario entre servicios, historial paginado y acceso desde interfaz implementados. Ver ENTREGA_0_29.md. Las solicitudes no alteran totales hasta aprobar; originales e informes conservados permanecen intactos. Procedimiento sujeto a confirmación institucional, sin activación de producción. Continúan recuperación excepcional de acceso, canales externos, retención, ampliaciones de IA/informes, operación, piloto y módulos clínicos.

Continuación 0.30: recuperación excepcional MFA para cuentas activas de una sola institución, con dos responsables de mandato institucional, MFA reciente, referencias de verificación, código temporal de un uso, canje con contraseña y reinscripción obligatoria vinculada a sesión. Revocación de autorización y de reinscripción pendiente, historial paginado y registro de finalización implementados; deshabilitado por defecto. Ver ENTREGA_0_30.md. Quedan recuperación de contraseña, cuentas técnicas/compartidas y acuerdo operativo; no se activa producción ni se cierran canales externos, retención, ampliaciones IA/informes, piloto o alcance clínico.

Continuación 0.31: eliminada la barrera de 500 informes conservados mediante páginas de 50 (máximo 100), filtros para sustitutos aprobados del mismo período y navegación independiente de candidatos; historial completo de borradores programados/recuperados accesible más allá del resumen de veinte. API e interfaz adaptadas, permisos revalidados por página y condiciones de sustitución vigentes al confirmar. Ver ENTREGA_0_31.md. Sin migración, sin producción/envíos; frecuencias adicionales, informes IA integrales, retención, casos de acceso excluidos, piloto y clínica continúan pendientes.

Demostración para Dirección (29/09/2026): entorno propio desplegado internamente para Odontología, con datos ficticios, MFA, seis preguntas, tareas/capacidad/ausencias, avisos y guía de reunión. Build, 25 pruebas de seguimiento/MFA y ensayo local de navegador aprobados. **Pendiente inmediato:** el administrador debe ejecutar `deploy/demo/activate-domain.sh` con sudo para habilitar exclusivamente `plansaludmodelo.online` y su certificado; después verificar el navegador contra HTTPS público y ensayar con el presentador. El puerto 49153 es SSH; gateway propio en loopback 3117. No se han modificado sitios ni contenedores ajenos. Véase `deploy/demo/VERIFICACION.md`. Esta demo no cierra aceptación institucional, operación con datos reales, canales externos ni módulos clínicos.

Activación pública de la demostración (29/09/2026): `plansaludmodelo.online` ya tiene HTTPS válido, 4 cuentas con MFA ensayadas mediante navegador externo lógico (`smoke.mjs public`, sin enrutamiento local), servicio de Odontología con 6 preguntas originales y tareas/capacidad/informes. Temporizador propio de renovación habilitado. Se cierra exclusivamente el pendiente de exposición de la demo; validación humana de contenidos, definición/aceptación del piloto, datos reales, canales externos y alcance clínico siguen pendientes.

Continuación 0.32: el usuario definió portal para pacientes y público con cuenta propia, seis áreas visibles y solicitud de cita sujeta a confirmación del servicio. Páginas `/portal`, seis rutas de servicio y `/portal/cuenta`, más bandeja `/solicitudes-servicio`. Captura clínica, agenda automática y avisos externos siguen fuera de este incremento. `PATIENT_PORTAL_ENABLED=0` por defecto; activación institucional y despliegue pendientes. Ver `docs/PORTAL_PACIENTES_0_32.md`.

Continuación 0.33: núcleo académico común para todos los servicios configurados. Dirección organiza ciclos y rotaciones; alumnos registran participaciones y supervisores asignados revisan con historial. Resúmenes autorizados completos por filtros; las referencias textuales de evidencia no equivalen a documentos adjuntos. Ver ENTREGA_0_33.md para alcance, pendientes y recorrido. Desarrollo aislado, sin actualización del dominio público.

Continuación 0.34: competencias por ciclo/servicio/programa con rúbricas versionadas, evaluación por supervisor ligada a prácticas validadas y consulta de historial. Informes individuales/consolidados conservados e imprimibles en PDF, con pendientes explícitos, cierre documental de Dirección al término del ciclo y reapertura con motivo. No acredita automáticamente al alumno ni expide constancias oficiales. Ver ENTREGA_0_34.md; sin actualización de producción.

Preparación de redespliegue 0.34 (30/09/2026): resumen diario, imágenes nuevas, copias privadas, ensayo de restauración y migraciones, manifiesto, comprobación previa y comandos de activación/reversión listos. Conservación verificada de 2.650 registros de 39 tablas; cinco contenedores propios y once ajenos sin cambios. **Pendiente: ejecutar la activación preparada y verificar el recorrido autenticado público**, seguido de ejemplos académicos sintéticos si se requieren para presentación. No volver a activar el dominio ni Certbot. Ver deploy/demo/REDEPLOY_0_34.md; la demo publicada permanece en 0.31. Continúan los pendientes institucionales, académicos y clínicos descritos en ENTREGA_0_34.md.

**Prioridad nueva — escuelas independientes (30/09/2026):** Salud y Odontología al mismo nivel, dashboard y administración propios, consulta académica de Odontología por Salud sin escritura. Incorporar escuela/autoridad acotada, revisar accesos heredados en todos los módulos, informes identificados por escuela y pruebas de aislamiento/revocación. Especificación: docs/ESCUELAS_INDEPENDIENTES.md. El paquete 0.34 anterior ya no está listo para activar y fue marcado como superado; preparar una nueva entrega tras implementar y verificar esta separación. Directorio odontológico aportado conservado, pendiente de confirmación para publicación.

Continuación 0.35: implementados propiedad escolar, mandatos limitados, consulta académica compartida con vigencia/revocación, dashboards y administración de cuentas/servicios/colaboradores propios; filtros y permisos académicos por escuela e informes identificados. Portal actualizado para escuelas pares. Clasificación explícita mediante configure_schools, sin inventar pertenencias. **Pendiente operativo:** revisar cuentas y pertenencias de la demo, ensayar/aplicar ese plan, configurar la consulta de Salud a Odontología y preparar un nuevo manifiesto/activación 0.35; la demo sigue 0.31 y la entrega 0.34 continúa bloqueada. Capacidad/presupuesto/calendario y recuperación excepcional institucional quedan reservados a la administración universitaria; su eventual delegación escolar requiere un incremento específico. Se conservan los pendientes clínicos, escolares e institucionales de ENTREGA_0_35.md.

Actualización operativa 0.35 (30/09/2026): **cerrados** los pendientes de migraciones, creación de las tres cuentas solicitadas, clasificación de escuelas/servicio dental, consulta académica compartida, respaldo/ensayo, manifiesto, activación y comprobación pública. Activa 0.35; migrate --check sin pendientes. Cada titular debe inscribir su autenticador MFA al primer ingreso. Continúan la carga y validación de datos académicos institucionales y los pendientes funcionales/clínicos detallados en ENTREGA_0_35.md. Guía: deploy/demo/REDEPLOY_0_35.md.

Corrección publicada 0.35.1 (30/09/2026): cerrado el error de entrada que mostraba el gestor/MFA al abrir el dominio. `/` ahora muestra la portada con seis servicios; `/personal` contiene el acceso del personal. Verificación de sesión pendiente de MFA, móvil, pestañas y permisos aprobada; sin migraciones ni cambios en cuentas. Las solicitudes reales continúan deshabilitadas y se conservan los pendientes institucionales/clínicos anteriores. Detalle operativo: `deploy/demo/REDEPLOY_0_35_1.md`.

Actualización publicada 0.35.2: acceso del personal alineado visualmente con la portada, escuelas independientes visibles, explicación del trabajo académico y pasos de acceso. Verificación y cambio de cuenta comprobados; sin cambios de permisos, cuentas o esquema. La autenticación institucional sigue requiriendo MFA. Operación: `deploy/demo/REDEPLOY_0_35_2.md`. Se conservan los pendientes clínicos e institucionales anteriores.

0.35.3 — Por autorización expresa del usuario, demostración con usuario y contraseña publicada; autenticador temporalmente dispensado, configuraciones conservadas. Cerrado el ajuste de acceso para pruebas. **Pendiente obligatorio antes de datos reales:** retirar `MFA_DEMO_PASSWORD_ONLY`, verificar bloqueo sin segundo factor, completar/revisar autenticadores de los titulares y ensayar recuperación. El modo temporal se ignora si se habilita el portal de pacientes. No cambia los pendientes clínicos ni la aceptación institucional. Ver `deploy/demo/REDEPLOY_0_35_3.md`.

0.35.4 — Cerrada la actualización del inicio autenticado: panel académico con escuelas autorizadas, indicadores derivados de registros, accesos a prácticas/evaluaciones/informes y estado vacío explícito. Cuestionarios y operación anterior disponibles en `/personal/plan`. Publicado sólo frontend; continúan acceso temporal con contraseña, reactivación de MFA previa a información real, carga/validación académica e institucional y pendientes clínicos. Ver `deploy/demo/REDEPLOY_0_35_4.md`.

0.36 — Incorporados a la base y publicados en las interfaces seis servicios del directorio institucional, con horarios, contactos, destinatarios y procedencia. Migración 0043 y carga idempotente aplicadas; pruebas y respaldo/restauración aprobados. **Pendientes de contenido/operación:** confirmar teléfono de Fisioterapia, ubicación física y responsables de cada servicio; adscripción de la Unidad de Atención y Prevención; oferta/contacto independiente de Psicología; confirmación operativa de las seis nuevas filas antes de asignar prácticas o habilitar citas. No se alteran historial DEMO ni permisos, no se habilitan solicitudes reales. Los pendientes académicos/clínicos/MFA previos se conservan. Ver `deploy/demo/REDEPLOY_0_36.md` y `docs/SERVICIOS_INSTITUCIONALES_0_36.md`.

0.36.1 — Cerrado el ajuste de prioridad a captura en Escuelas: directorio institucional plegado al entrar, desplegable a demanda. Sin cambios de datos, permisos o migraciones; permanecen los pendientes de 0.36.

0.37.0 — Psicología incorporada en código/dataset a la ficha existente de La Casita bajo Salud, con área adicional Atención Comunitaria y fuente estatal. Migración 0044, importador idempotente y UI probados; sin duplicación de servicios ni cambios de permisos. **Pendiente: autorización explícita y activación del paquete `0.37.0-20261001T163004Z`; control automático rechazó despliegue, por lo que producción conserva 0.36.1/0043.** Horarios, responsables y modalidades específicos aún requieren validación institucional. La existencia documental del servicio deja de ser pendiente; no se declara lista la captura clínica ni las citas reales. Ver PSICOLOGIA_0_37.md.

0.37.0 publicada el 01/10/2026: cerrados autorización, despliegue, migración 0044 e incorporación en la base publicada de Psicología / USC Casita bajo Salud. Ficha compartida entre áreas sin duplicados, HTTPS/móvil y ausencia de migraciones pendientes comprobados. Once aplicaciones ajenas intactas. Persisten validación de responsables/horarios/modalidades, habilitación operativa según acuerdos y los pendientes clínicos/seguridad anteriores.

0.37.1 preparada — Atención Comunitaria separada de Psicología, ambas en La Casita. Resuelve la ausencia en la lista para confirmación: nuevo servicio pendiente, sin copiar confirmación ni asignaciones; Psicología conserva historial. Código, imágenes, respaldo y ensayo aprobados. **Pendiente autorización explícita y activación** del paquete `0.37.1-20261001T164502Z`; control automático rechazó publicación por autorización anterior específica de 0.37.0. Sin nuevas migraciones. Ver deploy/demo/REDEPLOY_0_37_1.md.

0.37.1 publicada el 01/10/2026 — Cerrados autorización y despliegue correctivo. Atención Comunitaria independiente ya disponible en Salud para confirmar; Psicología conserva identidad/confirmación e historial. Sede La Casita compartida, servicios separados. No hay migraciones pendientes. Pendiente institucional: revisar y confirmar operación del nuevo servicio y asignar responsables, sin habilitar solicitudes reales por este incremento.

0.38.0 preparada — Cerrado desarrollo y ensayo del directorio CRUD de cuentas por escuela, con búsqueda y bajas reversibles que preservan prácticas. Falta autorización/publicación y comprobación de lectura en HTTPS. Paquete `0.38.0-20261001T181715Z`; sin migraciones nuevas ni modificación automática de cuentas. Ver CUENTAS_ESCOLARES_0_38.md y deploy/demo/REDEPLOY_0_38.md. Producción conserva 0.37.1.

## Actualización 01/10/2026 — 0.38.1 publicada

Separación completa de permisos internos Salud/Odontología implementada y publicada. Sin consultas académicas cruzadas ni posibilidad de autorizarlas; migración 0045 revoca concesiones históricas. El superusuario institucional mantiene ambas escuelas. CRUD/búsqueda de cuentas de 0.38.0 incorporados en esta publicación; ya no pendiente de publicar. Véase docs/SEPARACION_ESCUELAS_0_38_1.md.

## Caja por servicio — 0.39.0 preparada

Implementados turnos/responsables, efectivo MXN, cobros/ingresos/retiros/devoluciones, arqueos con diferencias, cierre, auditoría y monitoreo institucional/escolar sin accesos cruzados. 45 pruebas backend (incluida concurrencia), navegador y build aprobados. Migración 0046 ensayada preservando registros existentes. **Pendiente autorización explícita y publicación 0.39.0**: revisión automática rechazó activar, producción conserva 0.38.1. Otros medios de pago para fase posterior. Operación: asignar responsables/turnos por servicio; definir procedimiento excepcional de sustitución en caja abierta, tarifas y conciliación institucional fuera de este incremento. Ver docs/CAJA_0_39.md.

## Caja 0.39.0 publicada — 01/10/2026

Cerrados autorización, publicación y migración 0046. HTTPS /caja, permisos institucionales/escolares y ausencia de migraciones pendientes verificados; cero datos monetarios ficticios y once contenedores ajenos intactos. Pendiente operativo: asignar responsables/turnos por servicio y realizar aperturas con fondo contado. Se conservan ampliaciones posteriores a otros medios, conciliación institucional y procedimiento excepcional de sustitución en turno abierto descritas en docs/CAJA_0_39.md.

## Interfaz de cuentas con modales — 0.39.1 preparada

Rediseño de directorio escolar y modales de creación/consulta/edición/baja/reactivación. Conserva API y permisos; no requiere migración. Pendiente publicación con autorización específica, sólo frontend. Capturas sintéticas y guía: docs/CUENTAS_UX_0_39_1.md.

0.39.1 publicada el 01/10/2026 — Cerrados autorización y despliegue del directorio/modal de cuentas. Interfaz verificada con sesión autenticada en HTTPS, lectura/alta sin envío, Escape y móvil; no hubo cambios de cuentas. Sólo frontend reemplazado, 15 contenedores protegidos intactos. Se conservan pendientes funcionales y operativos anteriores.

## Logo institucional — 0.39.2 preparada

Logo original incorporado en portal, personal, módulos internos, modales, reportes académicos/semanales e impresión. Build y navegador público/interno/móvil/PDF aprobados. Pendiente autorización/publicación sólo frontend; sin migraciones ni cambios de datos. Producción conserva 0.39.1. Véase deploy/demo/REDEPLOY_0_39_2.md.

0.39.2 publicada el 01/10/2026 — Cerrados autorización y despliegue del logo institucional. Archivo original íntegro en HTTPS, carga visual pública/autenticada y modales/móvil verificados. Sólo frontend reemplazado; 15 contenedores protegidos intactos, sin migraciones ni cambios de cuentas. Se conservan pendientes operativos/funcionales previos.

01/10/2026 — Retiradas de operación/directorios las cinco cuentas DEMO a solicitud del usuario. Credenciales inutilizadas, funciones revocadas y once sesiones cerradas; cuentas institucionales intactas. No se realizó borrado físico de identidades porque sus relaciones protegidas sostienen importaciones/tareas/auditoría; se conservaron referencias históricas. Respaldo realizado sin interrupción ni despliegue. Esta limpieza no habilita por sí misma operación clínica real.

## Corrección de nombres — 0.39.3 preparada

Implementado modal «Corregir nombre» para autoridades elegibles/cuenta propia sin permitir cambios de acceso. Edición habitual de colaboradores conservada. Pruebas, compilación y restauración aprobadas; pendiente autorización/publicación 0.39.3, sin migraciones. No se han corregido nombres reales automáticamente. Ver deploy/demo/REDEPLOY_0_39_3.md.

0.39.3 publicada el 01/10/2026 — Cerrados autorización y despliegue de corrección limitada de nombres. Modal verificado por HTTPS con cuenta institucional en ambas escuelas, sin cambiar datos reales. Respaldos conservados, sin migraciones pendientes ni cambios en once contenedores ajenos. Cuentas DEMO continúan retiradas.

0.40.0 — Registro y solicitudes persistentes autorizados el 06/10/2026, cuenta común de usuario de servicios y operación escolar separada. Código y pruebas listos; excepción explícita de contraseña para personal según elección del usuario. Pendiente operativo por escuela: vincular servicios internos con áreas públicas y nombrar responsables vigentes antes de recibir solicitudes. Ver docs/PORTAL_USUARIOS_0_40.md y estado de despliegue en deploy/demo/REDEPLOY_0_40.md. No se cierra el alcance clínico ni se implementan verificación de correo/recuperación de contraseña.

0.40.0 publicada y verificada el 06/10/2026. Resuelto el despliegue del registro persistente. Permanecen pendientes operativos los enlaces y responsables por servicio: ninguna área recibe solicitudes todavía. Cuenta única de usuarios compartida; permisos de personal y operación separados por escuela.

0.40.1 — 13/10/2026: creadas las 56 cuentas de colaboradores de Odontología solicitadas, Mario excluido y cuentas existentes conservadas. Publicado y verificado el cambio de contraseña personal en `/seguridad`, accesible desde `/personal`. Relación de usuarios entregada en CSV sin contraseñas. ODO-OBJ-11: identidad/trazabilidad de cuentas parcialmente atendidas; permisos clínicos, asignaciones por servicio y protección integral del expediente siguen pendientes. No se otorgaron funciones automáticamente. Ver docs/CUENTAS_ODONTOLOGIA_0_40_1.md.

13/10/2026 — Completadas 53 altas de colaboradores de Salud desde Excel, excluyendo a Carla y conservando las 65 cuentas existentes. Acceso y cambio de contraseña personal verificados; CSV de usuarios entregado. Asignaciones operativas y permisos clínicos por servicio siguen pendientes de Dirección; no se otorgaron automáticamente. No se modificó Odontología ni se realizó despliegue. Ver docs/CUENTAS_SALUD_2026_10_13.md.

0.40.2 — Selector de Persona con búsqueda y orden alfabético implementado y compilado; paquete sólo frontend preparado. Pendiente autorización de publicación. Conserva separación escolar y asignaciones; no modifica registros. Ver docs/SELECTOR_PERSONAS_0_40_2.md.

0.40.2 publicada el 13/10/2026 tras autorización: selector de Persona con búsqueda y orden alfabético verificado por HTTPS en ambas escuelas. Resuelto pendiente de publicación. Sólo frontend actualizado; backend, base y demás contenedores intactos.

0.40.3 — Apellidos antes de nombres implementado en presentación de personas y formularios; portal con captura separada y compatibilidad histórica. Sin reescritura de cuentas/informes. Paquete preparado; pendiente autorización de publicación. Los nombres completos antiguos sin separación requieren corrección explícita, no inferencia automática. Ver docs/APELLIDOS_PRIMERO_0_40_3.md.

0.40.3 publicada y verificada el 13/10/2026 tras autorización expresa. Resuelto despliegue de apellidos antes de nombres en la aplicación. Se mantienen por corregir explícitamente los nombres antiguos guardados sin separación; no se modifican snapshots ni documentos históricos. Ver docs/APELLIDOS_PRIMERO_0_40_3.md.

0.40.4 — Preparado retiro operativo de `Odontología · DEMO`, conservando historial y Clínica Dental como servicio real. Migración, filtros, comando auditado, respaldo y ensayo privado listos. Pendientes autorización específica, publicación del backend y archivo del servicio 1 con verificación HTTPS; producción aún sin cambios. No se cierra alcance clínico ni validación de ODO-OBJ-11. Ver docs/ARCHIVO_SERVICIOS_DEMO_0_40_4.md.

0.40.4 publicada y retiro aplicado el 13/10/2026 tras autorización expresa. Cerrado pendiente de publicación/archivo de DEMO: Odontología muestra sólo Clínica Dental; servicios de Salud, cuentas e historial conservados. Verificación HTTPS aprobada, sin afectar aplicaciones ajenas. Los pendientes clínicos e institucionales previos continúan abiertos.

0.41.0 — Implementado flujo de atención y agenda por servicio: responsable específico, recursos/sede, propuestas temporales, aceptación en cuenta o telefónica, información adicional, cancelación/reprogramación y asistencia auditada. En validación y preparación de paquete; no publicado. Después de autorización/publicación, Dirección debe nombrar titulares/suplentes y registrar recursos reales para habilitar solicitudes. Pendientes validación institucional de ODO-OBJ-11/12/13 y alcance clínico restante; sin recordatorios externos. Ver docs/ATENCION_AGENDA_0_41_0.md.

0.41.0 — Validación y preparación concluidas: 111 pruebas, tres recorridos reales de navegador, build y restauración de 3.331 registros aprobados. Paquete definitivo listo, producción 0.40.4 intacta. Pendiente autorización para publicar backend/frontend/worker propios; después Dirección debe configurar titulares/suplentes y recursos reales. Ver docs/ATENCION_AGENDA_0_41_0.md.

0.41.0 publicada y verificada el 26/10/2026 tras autorización expresa. Cerrado pendiente de despliegue: migraciones/worker correctos, HTTPS y aislamiento de ambas escuelas aprobados, cuentas e historial conservados, 18 contenedores ajenos intactos. Pendiente para recibir solicitudes: Dirección debe registrar recursos reales y nombrar responsables de atención y agenda. No se otorgan funciones automáticamente; validación institucional y alcance clínico siguen abiertos.

0.41.1 — Selector de cuenta del alumno con búsqueda integrada, orden por apellidos y navegación por teclado/ratón implementado y validado. Registro y error de matrícula comprobados con PostgreSQL aislado; compilación y 14 pruebas académicas aprobadas. Paquete sólo frontend preparado; pendiente autorización/publicación. Producción continúa en 0.41.0; no se registraron alumnos ficticios en vivo. Ver docs/SELECTOR_CUENTA_ALUMNO_0_41_1.md.

- 0.41.1 publicada con autorización expresa: selector Cuenta del alumno verificado por HTTPS en Salud y Odontología; pendiente de publicación resuelto. Backend, worker, base y aplicaciones ajenas conservados; no se crearon alumnos de prueba en producción.

- **0.42.0 preparada, pendiente de autorización de publicación:** tipos de cuenta escolares, contacto y alta académica conjunta; backend/frontend con migración aditiva 0050, worker conservado. 75 pruebas backend, tres recorridos de navegador y restauración aislada aprobados. Ver `docs/CUENTAS_ESCOLARES_0_42_0.md`.
- **Dirección, después de publicar 0.42.0:** revisar cuentas Por clasificar y completar contacto de alumnos antiguos según datos confirmados; no inferir nombramientos ni inventar teléfonos/correos. Validación institucional de uso pendiente. ODO-OBJ-09/11 siguen siendo objetivos más amplios, no completados por este incremento.

- **0.42.0 publicada con autorización expresa:** migración 0050 y backend/frontend activos, verificación HTTPS en ambas escuelas aprobada; resuelto pendiente de publicación. Se mantienen pendientes la clasificación por Dirección y completar contacto confirmado de alumnos antiguos. Worker y 21 contenedores protegidos conservados; sin cuentas de prueba en producción.

- Guías independientes de captura 0.42.0 entregadas en Word/Markdown para Salud y Odontología. Pendiente de cada Dirección: asignar personas y fechas en su hoja de control A1–A11, comprobar captura real por servicio y registrar incidencias. La elaboración del documento no acredita que esos datos ya se hayan capturado.

- **27/10/2026, sedes reales capturadas:** las cuatro sedes solicitadas están disponibles para ambas escuelas; La Casita y servicios conservados. Verificación HTTPS aprobada, sin cambios de permisos.
- **0.42.1 preparada:** pendiente autorización específica para publicar sólo backend, migración 0051 y archivar Sede de demostración (1), conservando su historial. 68 pruebas y recuperación privada aprobadas; frontend/worker conservados. Ver `docs/SEDES_REALES_0_42_1.md`.
- **Captura pendiente:** Dirección debe confirmar sede real de los servicios aún en «Ubicación por confirmar con el servicio», registrar recursos y responsables de su escuela. No se trasladaron automáticamente servicios a las nuevas sedes. ODO-OBJ-11/12 continúan abiertos.

- **0.42.1 publicada y retiro aplicado — 27/10/2026:** resuelto pendiente de autorización/publicación y archivo de la sede DEMO. Cuatro sedes nuevas y La Casita verificadas por HTTPS en ambas escuelas; historial conservado. Sólo backend reemplazado, migración 0051 aplicada y 22 contenedores protegidos intactos. Continúa pendiente confirmar ubicaciones de servicios y configurar recursos/responsables reales.

- **27/10/2026, nombre institucional corregido:** Universidad Modelo sustituye el rótulo de entorno de demostración; selector académico verificado por HTTPS. Respaldo/auditoría conservados, sin despliegue ni cambios de registros académicos.

- **Plantilla Excel de arranque de Salud entregada (27/10/2026):** Dirección completa y valida primero Personas, Servicios, Responsables y Recursos; después datos académicos y caja si aplica. La captura en aplicación queda pendiente de recibir y revisar información real; el archivo no importa ni asigna permisos automáticamente. Ruta: entregables/salud/Captura_Arranque_Escuela_de_Salud.xlsx.

- **Excel de Salud prellenado (27/10/2026):** 55 cuentas activas incluidas en Personas. Dirección debe confirmar clasificación, completar el correo faltante y los móviles (ninguno registrado al corte). Los datos no se modificaron en la aplicación; utilizar la copia `Captura_Arranque_Escuela_de_Salud_Prellenado.xlsx` para revisión.

- **Plantilla guiada de Salud entregada:** ayudas por campo y listas ampliadas con las opciones conocidas; usuario de responsable derivado de la persona seleccionada. Completar Ciclos antes de seleccionarlos y Evaluación antes de los códigos en Niveles. Continúan pendientes clasificación/contacto y validación de responsables por Dirección.

- **Regla de cuentas de alumnos (27/10/2026): usuario = matrícula**, tanto Alumno como Alumno y colaborador. Incorporada en plantilla guiada con señalamiento de diferencias. Pendiente trasladar la regla a validaciones/formularios de la aplicación y definir regularización de cuentas preexistentes discrepantes, conservando identidad e historial. Ninguna cuenta modificada automáticamente.

Continuación 0.43.0 — Mi cuenta de usuarios de servicios implementada: selección múltiple con resultados independientes, bandejas paginadas, aclaraciones/respuestas, edición de teléfono y contraseña, y bloqueo transaccional de citas simultáneas del mismo usuario. Separación escolar conservada; detalle en PORTAL_USUARIO_0_43_0.md. Pendiente autorización específica de publicación backend/frontend, validación institucional y captura real de responsables de atención y agenda, sedes y recursos de cada servicio. Sin designaciones automáticas, nuevos expedientes, notificaciones externas ni recuperación de contraseña. Avance parcial de ODO-OBJ-11/12/13. La regla escolar usuario = matrícula de la decisión 229 permanece como pendiente separado.

Publicación 0.43.0 completada el 27/10/2026 con autorización expresa: backend/frontend y verificación HTTPS aprobados, worker conservado. Cerrado únicamente el pendiente de publicación del incremento. Permanecen captura de responsables/recursos y validación institucional: ningún servicio aparece todavía habilitado para recibir solicitudes. Se conservan los demás pendientes de 0.43.0 y la regla escolar usuario = matrícula.

- Alta de alumnos desde Alumnos.xlsx (28/10/2026): revisión lista para 1,258 alumnos únicos; pendiente confirmación Clave Pago = matrícula, criterio para contactos faltantes/inválidos y contraseña inicial. Revisar coincidencia de correo existente sin fusionar automáticamente. Después de respuestas: preparar importación transaccional e idempotente, ensayar con PostgreSQL privado y respaldo, incorporar únicamente datos confirmados y conservar datos originales de campus/cohorte para futura vinculación académica. Ninguna alta realizada todavía. Ver decisión 232 y entregables/alumnos/Revision_Alta_Alumnos_2026-10-28.xlsx.

- Alta de alumnos completada 28/10/2026 (decisión 233): 717 Salud y 541 Odontología, usuario = matrícula, registro académico y contacto válido incorporados. Ensayo, respaldo y HTTPS aprobados. Pendientes: corregir 43 correos y 1,001 móviles, confirmar nombres oficiales de carreras, definir ficha de campus/cohorte y realizar asignaciones reales de ciclos/prácticas/supervisores. Datos de campus, semestre, grupo, año y periodo conservados en auditoría, sin nueva pantalla de inscripción. No cambia todavía la validación general usuario = matrícula en formularios. Excepción de contacto limitada a este lote.

- Experiencia del alumno auditada (28/10/2026): priorizar inicio y navegación propios, identidad escolar correcta, ingreso por matrícula explícito y mensajes sin asignaciones orientados al alumno. Ocultar módulos operativos/administrativos por capacidades y proteger rutas/API; conservar doble perfil con funciones autorizadas. Después, resumen propio, criterios de evaluación y progreso/informe individual. Completar asignaciones reales de ciclos, servicios y supervisores; cero rotaciones al corte. Análisis y 30 pruebas aprobados, implementación pendiente. Ver REVISION_EXPERIENCIA_ALUMNOS_2026_10_28.md.

- Espacio del alumno 0.44.0 implementado y probado: cinco secciones personales, identidad escolar, mensajes de orientación, captura/corrección de prácticas, criterios/evaluación, avance e informes propios y cambio de contraseña. Doble perfil según funciones reales y rutas administrativas excluidas para alumno sin funciones. Cerrado pendiente técnico de la revisión 234 dentro de este alcance. Pendientes: autorización de publicación, asignaciones académicas reales y validación institucional; contacto, denominaciones de carreras y ficha de campus/cohorte mantienen sus pendientes. Las correcciones de ciclos cerrados se conservan en historial sin anunciarse como envíos pendientes. Ver ESPACIO_ALUMNO_0_44_0.md.

- Publicación 0.44.0 completada el 28/10/2026 con autorización expresa y verificación HTTPS de ambas escuelas. Cerrado el pendiente de despliegue del espacio del alumno. Persisten asignaciones reales de ciclos, servicios, supervisores, metas y criterios; corrección de contactos, denominaciones oficiales de carreras y validación institucional. Ninguna asignación se generó por el despliegue.

- Plantilla guiada de Salud actualizada 28/10/2026: 717 alumnos activos seleccionables por apellidos/matrícula, usuario automático, 1,500 filas de asignación y 102 campos explicados con forma de captura y objetivo. Conserva personal y registros anteriores. Pendientes institucionales: revisar contacto de alumnos, confirmar códigos/denominaciones y capturar ciclos, supervisores y asignaciones reales en la aplicación. El Excel reúne información; no importa ni asigna automáticamente.

Continuación 0.44.1: ficha completa de nombramientos y disponibilidad implementada y probada, publicación backend/frontend pendiente de autorización. Fisioterapia necesita recursos reales activos asociados a sede y servicio; cobertura de agenda vigente hasta 30/11/2026. Dirección debe completar configuración y revisar ubicación institucional pendiente. No se inventan designaciones; ODO-OBJ-11/12 parciales. Ver NOMBRAMIENTOS_0_44_1.md.

0.44.1 publicada el 02/11/2026 con autorización, respaldos y corrección verificada del artefacto frontend; cerrado pendiente de publicación de ficha. Permanece captura institucional de recursos y sede real de Fisioterapia; no se habilita por tener únicamente nombramiento.

0.44.2 preparada: directorio escolar cerrado inicialmente; compilación aprobada. Pendiente autorización de publicación sólo frontend.

Ampliación 0.44.2: filtro de programa académico implementado y probado; incluye directorio plegado. Sustituye alcance de publicación sólo frontend: pendientes autorización y publicación de backend/frontend, sin migraciones. Datos reales y permisos intactos.

0.44.2 publicada y verificada el 03/11/2026: directorio cerrado inicialmente y filtro de programa en ambas escuelas. Cerrado pendiente de publicación; validación institucional y demás pendientes académicos/clínicos continúan abiertos.

0.44.3 preparada: nombramientos de servicio visibles en Detalle de cuenta, limitados a su escuela; pruebas backend y compilación aprobadas. Publicación backend/frontend pendiente de autorización específica.

0.44.3 publicada y verificada el 03/11/2026: nombramientos de servicio visibles en Detalle de cuenta. Cerrado pendiente de publicación; restantes objetivos académicos/clínicos e institucionales permanecen abiertos.

0.45.0 implementada: Mis pendientes para colaboradores, capacidades reales, solicitud directa, separación Dirección/alumno, pendientes personales y suplencias revalidadas. Pruebas backend/navegador y build aprobados. Pendientes autorización de publicación backend/frontend, validación humana del inicio y configuración real de cada servicio. ODO-OBJ-09/11/12 parciales; alcance clínico sigue abierto.

0.45.0 publicada y verificada el 03/11/2026 con autorización: Mis pendientes, menú por funciones y apertura directa de solicitud comprobados por HTTPS. Cerrado pendiente de publicación backend/frontend. Continúan validación institucional del inicio, configuración real de servicios y alcance académico/clínico pendiente; ODO-OBJ-09/11/12 parciales.

0.45.1: confirmación telefónica visible implementada y probada; pendiente publicación autorizada exclusivamente frontend y validación institucional. Conserva aceptación expresa y permisos existentes; ODO-OBJ-11/12 parciales.

0.45.1 publicada y verificada el 03/11/2026 con autorización específica: botón de confirmación telefónica visible en propuestas vigentes. Cerrado pendiente de publicación; validación institucional y objetivos clínicos siguen abiertos.

0.46.0 Salud: cuatro roles académicos implementados y probados; nomenclatura/unidades preparadas y ensayadas sobre respaldo privado. Presentación de Dirección con acompañamiento en Escuela y hospitales externos terminada. Pendientes: autorización de publicación backend/frontend y catálogo; revisión institucional de nombramientos anteriores, asignación de Coordinadores/Asesores y etapas Pasante/Practicante, confirmación de unidades, ciclos/rotaciones/criterios y acuerdos/enlaces externos. No se inventan designaciones ni convenios, ni se habilita acceso hospitalario o expediente clínico.

0.46.0 publicada y verificada el 09/11/2026: cuatro roles académicos disponibles, nombres oficiales y ámbitos de práctica externa incorporados; cerrado pendiente de publicación backend/frontend y catálogo. Siguen pendientes nombramientos reales, etapas de alumnos, recursos, confirmación de unidades, rotaciones y acuerdos externos. Sólo Fisioterapia recibe solicitudes; no se habilitaron los demás servicios automáticamente.

Observaciones de Dirección de Salud recibidas por captura de correo: completar nombres, actividades y responsables de los programas de Coordinación Académica y Laboratorio de Ciencias del Deporte; identificar otros espacios externos cuando se definan. Presentación ajustada. Revisar posteriormente representación operativa de Nutrición como servicio en dos sedes sin fusionar historial automáticamente.

0.46.1 — Observaciones de Dirección trasladadas al código: captura de programas y otros espacios académicos externos, y dos sedes de Nutrición explícitas. Pendiente publicación autorizada backend/frontend, captura de nombres oficiales de programas y responsables, revisión operativa de sede del Consultorio de Nutrición y acuerdos externos. La clasificación académica impide solicitudes públicas; no se fusionaron registros ni se cambiaron permisos por defecto.

0.46.1 publicada y verificada el 09/11/2026 con autorización específica. Cerrado pendiente de despliegue backend/frontend; no se alteraron worker ni aplicaciones ajenas. Continúan pendientes nombres y captura de programas, sedes/responsables reales, acuerdos externos y configuración operativa de Nutrición. Ninguna designación ni habilitación pública automática.

20/11/2026 — Agenda de Fisioterapia: sustituido nombramiento de prueba de Gloria Mely por designación expresa de Luis Rey Tun Martínez, vigente hasta 31/12/2026. Revisar continuidad antes de finalizar diciembre. Confirmar institucionalmente el recurso físico registrado y completar roles académicos; no se infiere validación de recursos por el nombramiento.

20/11/2026 — Gladys designada para gestión de funciones en Fisioterapia hasta 31/12/2026 (nombramiento 9); Luis conserva agenda. Pendiente publicar corrección backend 0.46.2 del selector de personas para delegados de servicio; sin ella el nombramiento está vigente pero el formulario no permite escoger personas. Revisar renovación de ambas designaciones antes de terminar diciembre.

0.46.2 publicada el 20/11/2026: resuelto el selector de personas para Gladys, verificado por HTTPS en su cuenta con alcance exclusivo a Fisioterapia. Cerrado pendiente de publicación de la corrección; permanece revisión de continuidad de nombramientos antes de finalizar diciembre y captura institucional de funciones académicas reales.

## 0.47.0 — Calendario y atención asistida (publicado 20/11/2026)

- Implementado: calendario Día/Semana/Mes/Lista, ficha escolar sin cuenta, teléfono/presencial, series hasta 52 sesiones, revisión de conflictos, reprogramación con aceptación, horarios/bloqueos, asistencia e historial, vínculo expreso con cuenta y convivencia con propuestas antiguas.
- Verificado técnicamente: permisos, separación escolar, concurrencia, errores atómicos, vencimiento, contención de escrituras, navegador y restauración aislada.
- Publicado con autorización expresa: backend/frontend/worker, migraciones 0053–0057, respaldos y comprobación HTTPS. Paquete `0.47.0-20261120T151617Z`; los 20 contenedores protegidos permanecen intactos.
- Pendiente institucional: validar recursos reales, capturar horarios y cierres, revisar vigencia de nombramientos, practicar llamadas/recepción en Fisioterapia y evaluar adopción antes de ampliar. No habilitar automáticamente servicios sin cobertura.
- ODO-OBJ-11, ODO-OBJ-12 y ODO-OBJ-13: avance parcial; validación institucional y alcance integral del expediente siguen pendientes. No incluye mensajería externa ni funciones clínicas nuevas.

Actualización operativa 20/11/2026: Fisioterapia tiene registrados en su recurso existente los horarios oficiales de lunes a viernes 08:00–13:00 y 16:00–20:00. Captura autorizada y auditada; sin asignar disponibilidad a otros recursos/servicios. Continúan validación institucional, cierres extraordinarios y piloto operativo.

## 28/11/2026 — Expediente clínico de Fisioterapia

- Planificación de P11 registrada en [Plan de integración del expediente clínico de Fisioterapia](PLAN_EXPEDIENTE_FISIOTERAPIA.md) y decisión 267.
- Validación institucional pendiente de reglamento y horario por sede, representación y supervisión, formatos y firma, consentimientos y privacidad, estudio y tarifas, custodia y ruta DGIS.
- Desarrollo pendiente de primera valoración, notas y continuidad, reglas de asistencia, carga histórica con cotejo y piloto aislado. La incorporación de legajos reales y la puesta en marcha requieren su aceptación específica.

### Ampliación y avance local de Fisioterapia y Readaptación Deportiva

- P11 y alcance clínico de P14 implementados localmente como núcleo compartido de valoración, sesión, revisión, continuidad y cierre. Se añadió memoria gráfica desde dispositivos gestionados, carga de legajos con cotejo y coordinación de otros servicios de Salud en la agenda. Véase [plan ampliado](PLAN_EXPEDIENTE_FISIOTERAPIA.md) y decisión 268.
- Pendiente institucional por sede: confirmar identificación del establecimiento, reglamentos y tarifas, responsables y recursos, formatos clínicos y de consentimiento y ruta DGIS y firma oficial. Verificar la pasarela de dispositivos con TI y comprobar grabación, inspección y resguardo en perfiles iOS y Android reales antes del piloto. Se conserva pendiente el alcance no clínico de P14.
- Migraciones locales, pruebas aisladas y guías de configuración preparadas. Activación de producción, carga de legajos reales y ejercicio de restauración con infraestructura institucional pendientes.

### Primer piloto con casos reales

- Confirmados por usuario Fisioterapia en Campus Mérida y Gladys Guadalupe Marrufo Algarra como responsable clínica. El usuario informa aprobación y compartirá las referencias. Continúan pendientes la recepción de documentos y acuerdos aprobados, el entorno autorizado y la aplicación por sede.
- Preparados el flujo de apertura desde citas atendidas, el cotejo del original autógrafo y la evaluación con indicadores agregados. El enlace móvil y los lotes históricos tienen habilitación separada. Ver [piloto de Campus Mérida](PILOTO_CLINICO_FISIOTERAPIA_MERIDA.md).

- La versión 0.48.0 se publicó con autorización el 28/11/2026. Backend, frontend, worker y migraciones 0058–0061 verificados. La agenda de Fisioterapia y la atención pública siguen operativas y el expediente clínico permanece deshabilitado. Continúan pendientes la configuración aprobada de Campus Mérida y la activación específica del piloto. [Redeploy 0.48.0](../deploy/demo/REDEPLOY_0_48_0.md)

### 0.48.1 — Revisar solicitud desde Mis pendientes

- Publicada con autorización el 28/11/2026. La revisión desde «Mis pendientes» y el envío de respuesta se comprobaron con datos sintéticos. Se verificaron el enlace y el control de acceso publicados por HTTPS. [Redeploy 0.48.1](../deploy/demo/REDEPLOY_0_48_1.md)

### 0.48.2 — Confirmación asistida desde la solicitud

- Publicada con autorización el 29/11/2026. Verificadas por HTTPS la opción de agendar desde la ficha y la entrega del formulario. La confirmación presencial y telefónica se comprobó con solicitudes sintéticas. Queda pendiente la evaluación del recorrido con personal institucional. [Redeploy 0.48.2](../deploy/demo/REDEPLOY_0_48_2.md)

### 0.48.3 — Valores iniciales de la cita asistida

- Publicada con autorización el 29/11/2026. Se verificaron por HTTPS los valores iniciales publicados y con datos sintéticos el comportamiento del formulario. Queda pendiente la evaluación con personal institucional. [Redeploy 0.48.3](../deploy/demo/REDEPLOY_0_48_3.md)

### 0.48.4 — Hora del contacto y lectura del panel

- Publicada con autorización el 29/11/2026. Se verificaron por HTTPS las correcciones y con datos sintéticos la recuperación de errores de confirmación. [Redeploy 0.48.4](../deploy/demo/REDEPLOY_0_48_4.md)

### 0.48.5 — Modal y preferencias de la solicitud

- Publicada con autorización el 29/11/2026. Se verificaron por HTTPS los accesos al modal y sus archivos. Se probaron con datos sintéticos la carga de preferencias y la revisión de disponibilidad. [Redeploy 0.48.5](../deploy/demo/REDEPLOY_0_48_5.md)

### 0.49.0 — Concertación breve y siguiente sesión

- Publicada con autorización el 29/11/2026 con migración 0062. Se verificaron por HTTPS el portal, la agenda y la ruta de sala. Quedan pendientes los nombramientos de sala y la evaluación institucional en Fisioterapia de Campus Mérida. [Redeploy 0.49.0](../deploy/demo/REDEPLOY_0_49_0.md)

### 0.49.1 — Aceptación telefónica

- Publicada con autorización el 29/11/2026. Se verificó por HTTPS el formulario simplificado y con datos sintéticos el recorrido de confirmación. Queda pendiente la evaluación con personal institucional. [Redeploy 0.49.1](../deploy/demo/REDEPLOY_0_49_1.md)

### 0.49.2 — Horarios de atención y bloqueos

- Publicada con autorización el 29/11/2026. Verificada por HTTPS la entrega del calendario y la protección de la API de bloqueos. El recorrido de bloqueo y retiro se comprobó con datos sintéticos. Queda pendiente la evaluación institucional. [Redeploy 0.49.2](../deploy/demo/REDEPLOY_0_49_2.md)

### 0.49.3 — Lectura de citas en el calendario

- Publicada con autorización el 29/11/2026. Se comprobó por HTTPS la entrega de la interfaz y, con una cita sintética en el navegador, el contraste y la ampliación con ratón y teclado. Queda pendiente la evaluación institucional. [Redeploy 0.49.3](../deploy/demo/REDEPLOY_0_49_3.md)

### 0.49.4 — Colores de citas y consultas

- Publicada con autorización el 30/11/2026. Se comprobó por HTTPS la paleta del calendario, la bandeja del personal y Mis consultas con datos sintéticos en el navegador. Queda pendiente la evaluación institucional. [Redeploy 0.49.4](../deploy/demo/REDEPLOY_0_49_4.md)

### 0.50.0 — Recuperar contraseña del portal

- Publicada con autorización el 30/11/2026 con la migración 0063. Se verificaron por HTTPS el portal, la agenda y el estado desactivado de la recuperación. Quedan pendientes la configuración institucional del remitente y soporte, y la prueba de entrega al buzón autorizado. [Redeploy 0.50.0](../deploy/demo/REDEPLOY_0_50_0.md)

### 0.50.1 — Enlace para recuperar contraseña

- Publicada con autorización el 30/11/2026. Se verificó por HTTPS el enlace en escritorio y móvil. La habilitación del envío se gestiona con los pendientes de 0.50.0. [Redeploy 0.50.1](../deploy/demo/REDEPLOY_0_50_1.md)

### Horario operativo de Fisioterapia en Campus Mérida

- Desde el 30/11/2026, el Consultorio de Fisioterapia 1 recibe citas de lunes a viernes de 08:00 a 12:00 y de 15:00 a 19:00, hora de Mérida. Verificados el horario publicado en Salud Modelo y su aplicación a nuevas reservas. Las dos reservas vigentes caben en los nuevos turnos. Pendiente la actualización del directorio externo de la Universidad, que sigue mostrando el horario anterior. [Decisión 298](DECISIONES.md) · [Ficha pública](https://plansaludmodelo.online/portal/servicios/fisioterapia)
