# Piloto clínico de Fisioterapia en Campus Mérida

**Sede inicial:** Fisioterapia, Campus Mérida, Universidad Modelo.  
**Responsable clínica institucional designada por el usuario:** Gladys Guadalupe Marrufo Algarra.  
**Estado al 28/11/2026:** el usuario informa que la documentación y el procedimiento están aprobados. Las referencias aprobadas y el entorno autorizado de activación están por recibir. Las pruebas se realizan con datos sintéticos.

## Apertura de los primeros casos

Usar las citas y el recurso de Fisioterapia del Campus Mérida, cotejados en el entorno que se autorice. Desde el 30/11/2026, la agenda y el directorio de Salud Modelo registran lunes a viernes de 08:00 a 12:00 y de 15:00 a 19:00, hora de Mérida. El reglamento del escaneo se identifica con la Unidad de Servicios Comunitarios y muestra otro horario. Al cargar la política usar el reglamento y el horario aprobados para el Campus Mérida. La función preexistente de gestión de servicio de Gladys y el nombramiento de agenda de Luis se mantienen como antecedentes separados de las funciones clínicas. [Decisiones institucionales](DECISIONES.md) · [Plan de integración](PLAN_EXPEDIENTE_FISIOTERAPIA.md)

| Evidencia para configurar | Dato requerido para Campus Mérida |
| --- | --- |
| Establecimiento | Denominación, domicilio y clave interna verificados en el entorno de destino. Cotejar el servicio y la sede allí. |
| Autorización clínica | Referencia del acuerdo y vigencia de responsables autorizados. La persona que aprueba una asignación y quien la recibe se registran por separado. |
| Documentos al paciente | Texto y versión del reglamento aplicable, aviso de privacidad y consentimiento para atención. Si se usa memoria gráfica, texto de esa finalidad por separado. |
| Custodia y firma | Acuerdo que autoriza el circuito de original autógrafo. Identificar dónde se resguarda y cómo se comprueba su cotejo. |
| Registro digital | Referencia de la determinación institucional sobre el alcance del registro y ruta de conformidad ante la DGIS. |
| Incidentes y continuidad | Referencia del procedimiento ante interrupción o pérdida, custodia, respaldo y ensayo de restauración. |
| Activación | Entorno y fecha autorizados, responsable operativo y aislamiento respecto de las aplicaciones del VPS. |

La clínica registra la asistencia en agenda. El profesional autorizado abre **Expediente clínico → Citas atendidas para abrir expediente**, selecciona la cita y confirma la identidad y la representación, cuando proceda. Registra entrevista, avisos y decisión de tratamiento, crea la nota y la envía a revisión. El profesional responsable abre la hoja de la versión en revisión, recaba la firma en papel y registra el código de la hoja, fecha y referencia del original. Cada hoja debe seguir el procedimiento aprobado de resguardo. El registro informático conserva versión, autor, revisor y huella del cotejo. [NOM-004 §5.10](https://sidof.segob.gob.mx/notas/docFuente/5272787) · [NOM-024](https://sidof.segob.gob.mx/notas/docFuente/5280847)

Para el primer grupo, se propone abrir **valoraciones y seguimiento en Fisioterapia**. La captura móvil y la importación de legajos pueden habilitarse por separado al incorporar su evidencia operativa aprobada. Antes de habilitar video o fotos de pacientes, realizar el ciclo de captura, cuarentena, inspección y consulta en equipos gestionados reales. Para importar originales en papel, completar un ensayo con un legajo sintético y cotejo por una segunda persona.

## Verificación operativa y evaluación objetiva

1. Usar un ensayo con datos sintéticos en el entorno aislado. Completar una persona sin cuenta, una valoración con representación, una devolución de nota y un caso en que el código de cotejo no coincida. Verificar que una cuenta de agenda y una de otra escuela no puedan ver notas ni la hoja impresa.
2. Cargar la configuración aprobada con `configure_clinical` primero en modo de validación. El piloto real usa `CLINICAL_ENABLED=1`, `CLINICAL_REAL_CASES_ENABLED=1` y una política de Fisioterapia para la sede con `rules.signature` igual a `paper_original`. El mapa `rules.live_approvals` referencia `clinical_authority`, `privacy`, `paper_custody`, `dgis_route` e `incident_and_restore`. Para `rules.mobile_capture` o `rules.paper_import` activados se agregan las referencias correspondientes. Las versiones de ensayo quedan fuera del entorno de casos reales.
3. En el destino autorizado, ejecutar `check_clinical_pilot <id-de-política>`. El comando sólo consulta y señala qué falta de la configuración, el horario y los permisos vigentes. La prueba con los originales aprobados, accesos, respaldo y usuarios confirma lo que no se verifica con una consulta a la base.
4. Propuesta de evaluación inicial con los primeros **10 casos consecutivos** de la sede y un corte acordado por Gladys. Identificar cada observación con códigos de piloto como P01 o P02. Conservar cualquier correspondencia interna bajo resguardo de la clínica. Incluir casos incompletos y registrar el motivo operativo sin datos personales.

| Indicador | Cálculo y criterio propuesto |
| --- | --- |
| Apertura | Informar cuántos casos se abrieron y cuántas citas elegibles quedaron sin abrir según el control de agenda local. Revisar todos los pendientes. |
| Entrevista | Informar casos abiertos, entrevistas completas y pendientes. Meta propuesta de mediana de 15 minutos desde la apertura hasta la entrevista guardada con la decisión de revisión de alertas registrada. Exponer el tamaño de muestra. Reportar los casos con pausas o apoyos aparte en la hoja de observación. |
| Integridad del expediente | Revisar en los casos liberados la identidad, el documento o decisión aplicable, la versión de nota, la autoría y el código del original. Meta propuesta de todos los casos liberados cotejados. |
| Privacidad | Cero accesos indebidos en los recorridos de agenda, escuela ajena y practicante con permiso vencido. Si se detecta uno, pausar el flujo afectado y revisar el incidente. |
| Seguimiento | Registrar devoluciones y su causa operativa. Confirmar que una corrección posterior conserva original y adenda, y que la reprogramación conserva la cita anterior hasta la aceptación. |
| Ajustes de usuarios | Registrar paso, tarea y resultado observado. Reproducirlo con datos sintéticos y asociar el cambio a una prueba de aceptación. |

`clinical_pilot_summary <id-de-política> --from AAAA-MM-DD --through AAAA-MM-DD` entrega el resumen del periodo en hora de la sede. Calcula tiempos únicamente de entrevistas completadas y procesadas por los eventos del módulo. El tiempo transcurrido incluye pausas y no mide el tiempo clínico efectivo. Una muestra sin entrevistas completas deja la mediana vacía. El resultado contiene totales por política, sin pacientes, notas ni identificadores de expedientes.

### Formato breve para compartir ajustes

| Código de piloto | Paso | Resultado esperado | Resultado observado | Impacto | Reproducción con datos sintéticos |
| --- | --- | --- | --- | --- | --- |
| P__ |  |  |  | Impide avanzar, retrasa o aclaración |  |

Compartir esta hoja sin nombres, folios clínicos, capturas identificables ni contenido sobre pacientes.

## Resultado del ensayo local

Pasaron 94 pruebas enfocadas con PostgreSQL temporal por socket Unix. La repetición de las siete pruebas clínicas verificó además que una versión impresa pierde vigencia al cambiar la entrevista y que el código actualizado conserva el cotejo correcto. Se validaron migraciones, OpenAPI y la compilación de Next.js. En navegador se completaron dos recorridos con datos sintéticos. El primero abrió desde la lista de citas atendidas, recuperó el borrador y subió una foto hasta cuarentena. El segundo abrió, generó la hoja imprimible, registró su código y llevó el caso a En atención.
