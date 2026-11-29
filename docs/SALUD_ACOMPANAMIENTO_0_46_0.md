# Escuela de Salud: acompañamiento académico · 0.46.0

Solicitud y distribución confirmadas por el usuario el 09/11/2026. Publicada y verificada el 09/11/2026 con autorización específica. No cambia Odontología ni convierte nombramientos existentes.

## Cuatro roles académicos

- **Coordinador**: organiza rotaciones dentro de los servicios/unidades donde tiene nombramiento vigente; consulta prácticas y evaluaciones de ese ámbito. Puede elegir alumnos de Salud para asignarlos; esa selección contiene identidad y programa, no acceso a sus prácticas en otros ámbitos. No crea cuentas/ciclos, no evalúa por ser Coordinador y no cierra ciclos.
- **Asesor**: revisa y evalúa únicamente las rotaciones donde aparece asignado y tiene nombramiento vigente en la unidad. Sin permiso clínico, de caja ni de agenda por este rol.
- **Pasante / Practicante**: etapa formativa por unidad y periodo. Requiere registro académico previo; etapas incompatibles en periodos solapados del mismo servicio. Mantiene registro y consulta propios, sin acceso laboral por la etapa. No se deduce etapa de matrícula o carrera.
- **Dirección** conserva la administración. Las funciones operativas vigentes (por ejemplo, atención y agenda) se conservan separadas de los cuatro roles académicos. Los nombramientos anteriores mantienen su historial y permisos hasta que Dirección los revise; no se sustituyen automáticamente.

Reutiliza nombramientos, vigencia, revocación, suplencias, motivos e historial. Claves nuevas health_coordinator / health_advisor / health_intern / health_trainee. Migración 0052 sólo amplía las opciones; no crea cuentas ni nombramientos. Menús desde capacidades existentes. El Coordinador no recibe los pendientes personales de otros Asesores.

## Nombres y unidades

- Clínica de Fisioterapia pasa a **Unidad de atención en Fisioterapia y Rehabilitación**.
- La Casita pasa a **Unidad de Servicios Comunitarios**; Psicología conserva su identificador y se prepara **Nutrición · Unidad de Servicios Comunitarios** como servicio separado, sin fusionarlo con el Consultorio de Nutrición.
- Ámbitos de práctica externa: **Unidad de atención, enseñanza e investigación Hospital Corea-México** y **Unidad de Atención, enseñanza e investigación HRAE · Hospital Regional de Alta Especialidad**.

Comando configure_health_units con escuela, agrupación administrativa campus y actor explícitos. Por defecto ensaya y revierte la transacción. --apply registra auditoría y aplica idempotentemente. Conserva identificadores e historial de los servicios renombrados. Las unidades nuevas quedan sin confirmar, sin responsables, recursos, contactos ni horarios inventados. Los hospitales usan tipo academic: no reciben solicitudes públicas de atención aunque se confirme después su uso académico. Campus expresa agrupación administrativa propietaria, no ubicación física de los hospitales. Los convenios, enlaces y periodos reales requieren captura institucional.

## Puesta en marcha

1. Publicar backend/frontend con migración aditiva autorizada, respaldos y reversión que mantenga datos recibidos.
2. Ensayar el comando sobre respaldo y revisar las diferencias. Aplicar catálogo sólo con autorización específica de esa actualización.
3. Dirección confirma las unidades de práctica que estén listas y nombra Coordinadores y Asesores con vigencias reales.
4. Dirección registra etapa Pasante/Practicante y el Coordinador organiza rotaciones de su ámbito; el Asesor debe cubrir todo el periodo.
5. Capturar una práctica real, revisar, retroalimentar, corregir, evaluar y consultar el avance. Cierre de ciclo a cargo de Dirección.

No incluye interconexión con hospitales, cuentas de personal externo, convenios firmados, constancias oficiales ni expediente clínico completo. No se promete que estén operativos por aparecer en la presentación. No modifica objetivos de Odontología; conserva separación escolar y regresiones académicas compartidas.

## Presentación

19 diapositivas editables, portada institucional, ilustraciones conceptuales existentes y notas para la Directora. PDF de lectura generado con la misma composición y guion breve. Fuentes: documentación del proyecto, funciones hasta 0.45.1 y definiciones proporcionadas por el usuario; no inventa indicadores de uso ni acuerdos hospitalarios.

## Verificación completada

Pruebas Django/PostgreSQL privadas aprobadas: roles nuevos, revocación y vencimiento, suplencia con titular revocado, separación escolar, Coordinador sin evaluación/anulación, Pasante sin espacio laboral, catálogo idempotente y regresiones de prácticas, evaluación, agenda y administración. Dos recorridos de navegador aprobados, incluida asignación por Coordinador y vista móvil. Compilación Webpack/TypeScript de publicación aprobada. Ensayo desde respaldo real: 9,793 registros originales en 51 tablas conservados tras migración 0052; comando de catálogo ensayado y repetido sin duplicados, sin cambiar nombramientos.

Paquete preparado: `deploy/demo/runtime/releases/0.46.0-20261109T143637Z`. Producción actualizada a 0.46.0 el 09/11/2026. Catálogo aplicado tras autorización; su ensayo previo se realizó exclusivamente en una copia privada. Los nombres y cuatro roles ya están incorporados en la presentación entregable.

Presentación revisada: atención al público separada del acompañamiento académico; desarrollo participativo destacado desde apertura hasta cierre. Dirección de Tecnología de la Información a cargo del Ing. Eduardo Antonio Iza López, conforme a la precisión del usuario. Esta revisión es documental; no constituye autorización de publicación de 0.46.0.

Ampliación documental del catálogo: se incorporan seis servicios de Salud y Clínica Dental por separado. Tras comprobar que sólo Fisioterapia tiene responsable y recurso registrados, el usuario limita su petición a mencionarlos en la presentación. No se modifican servicios, responsables ni recursos de producción.

Por petición posterior del usuario se retira de la presentación la diapositiva de Clínica Dental, conservando los servicios de Salud. Entregables finales: 19 diapositivas, PDF, guion y vista general actualizados.

## Publicación completada

Backend/frontend 0.46.0 activos, migración 0052 y catálogo aplicados el 09/11/2026. Respaldos previo y con backend pausado, copia de archivos privados y reversión conservados. Veintiún contenedores protegidos intactos. Verificación de catálogo confirma conservación de 1,379 cuentas, 1,370 membresías, 1,258 alumnos y cinco nombramientos; sin nuevos nombramientos. HTTPS verifica nombres oficiales, roles en interfaz y recepción de Fisioterapia; navegador autenticado verifica inicio, menú, solicitud concreta y móvil. Nutrición comunitaria y los dos ámbitos externos permanecen sin confirmar; hospitales excluidos de solicitudes públicas. Dirección debe efectuar asignaciones reales. Las presentaciones conservan su corte documental previo a la publicación.
