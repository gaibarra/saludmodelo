# Espacio del alumno — 0.44.0

Estado: **publicado el 28/10/2026 con autorización expresa**. Backend/frontend 0.44.0; worker conservado.

## Comportamiento

El ingreso escolar reconoce un registro académico real y conduce a `/alumno`, con cinco secciones: Mi inicio, Mis prácticas, Mis evaluaciones, Mi avance y Mi cuenta. La identidad muestra apellidos primero, matrícula y escuela del registro propio; la carrera conserva su denominación o código registrado, sin inventarlo.

Mi inicio presenta asignaciones y pendientes de corrección. Sin asignaciones explica que debe consultar a coordinación, permite revisar sus datos y cambiar contraseña, sin mostrar porcentajes ficticios ni instrucciones de administración.

Mis prácticas conserva servicio, sede, supervisor, grupo y fechas; reutiliza las operaciones existentes para captura real, envío, devolución, corrección e historial. El envío conserva una clave de reintento mientras el contenido no cambia. Los formularios permanecen montados al cambiar entre las cinco secciones para conservar lo escrito; no se almacenan borradores en el navegador. La lista propia está paginada y admite filtro por estado. Las observaciones de devolución aparecen directamente junto al registro.

Mis evaluaciones consulta criterios y niveles aplicables a la asignación, resultado y observaciones del supervisor. No ofrece controles de evaluación ni validación. Un resultado previo muestra su versión de criterios; la revisión pendiente se distingue de un nivel logrado.

Mi avance separa tiempo por revisar, devuelto, validado y anulado. Sólo calcula avance frente a una meta cuando está registrada; las horas no acreditan automáticamente el ciclo. Los informes disponibles son individuales y cerrados, con enlace al informe conservado.

Mi cuenta presenta datos de referencia, contacto faltante, cambio de contraseña y seguridad personal adicional. La corrección de contacto continúa mediante la escuela; no se agregó una edición personal ni recuperación de contraseña. La recuperación institucional de autenticadores no aparece en el espacio del alumno. No se cambia la política MFA.

## Permisos y compatibilidad

Cuatro endpoints de lectura privados: `academic/workspace/`, `academic/me/`, `academic/me/practices/` y `academic/me/reports/`. El contexto distingue registro académico y funciones laborales reales; la clasificación Alumno y colaborador no concede permisos. Nombramientos vigentes, facultades institucionales/escolares y acceso real a turnos de caja conservan el espacio laboral cuando corresponde.

Los endpoints personales se limitan al titular incluso si también tiene autoridad escolar. La clasificación, matrícula y escuelas no se aceptan como filtros capaces de ampliar su alcance. Las escrituras reutilizan autorización, CSRF, control de versión e historial existentes. Sin tablas ni migraciones nuevas.

La navegación de un alumno sin funciones laborales evita los módulos administrativos/operativos y redirige sus rutas al espacio académico antes de montar la pantalla. Esta restricción visual complementa, no sustituye, la autorización de los endpoints. Las cuentas con doble perfil pueden alternar explícitamente al espacio laboral; no pierden funciones legítimas.

El catálogo público permanece separado. No se convierte al alumno en usuario de servicios ni se le asignan citas, funciones, ciclos o prácticas automáticamente.

## Operación y pendientes

Dirección debe configurar y asignar ciclos, servicios, supervisores, grupos, metas y criterios reales. Los campus/semestres del Excel no se convierten automáticamente en rotaciones ni en nuevas fichas de inscripción. Conservar la corrección de contactos pendientes y denominaciones de carreras como trabajo institucional.

Aporte parcial ODO-OBJ-09 y ODO-OBJ-11: visibilidad académica individual y permisos. No se declara completado el expediente clínico ni la aceptación institucional.

Publicación propuesta: backend/frontend 0.44.0, conservando worker y todas las cuentas/alumnos importados. Requiere autorización específica, respaldo actualizado y breve interrupción propia. Reversión de imágenes sin restaurar automáticamente una base anterior; toda práctica recibida debe conservarse.

## Verificación

- 37 pruebas de servidor aprobadas con Django/PostgreSQL por socket Unix privado: identidad, alcance propio con y sin autoridad adicional, doble perfil sin permisos automáticos, revocación, paginación, observaciones, ciclos cerrados e informes personales; regresiones de prácticas/evaluación/cierre incluidas.
- Cinco recorridos de navegador aprobados contra API real: portal de usuarios de servicios, separación escolar, alumno sin asignaciones con teclado/móvil, práctica completa con error que conserva captura/corrección/evaluación/informe, y alternancia de doble perfil.
- Django check, ausencia de nuevas migraciones, validación del esquema API y compilación final de Next.js aprobados.
- Capturas de prueba aislada en `docs/capturas/alumno-salud-0.44.0.png` y `docs/capturas/alumno-odontologia-0.44.0.png`. No se crearon cuentas ni registros académicos en producción durante este desarrollo.

Paquete final: `deploy/demo/runtime/releases/0.44.0-20261028T170916Z`. Restauración aislada aprobada: **9,669 filas originales conservadas en 47 tablas con registros**, incluida la importación de alumnos; esquema 0051, sin migraciones nuevas. Imágenes y reversión preparadas, evidencia privada en `validation/`. Pendiente autorización específica para publicar.

## Publicación

Activado el paquete `0.44.0-20261028T170916Z` con respaldo previo, respaldo con backend pausado y copia de archivos privados. Sin migraciones nuevas ni restauración de base. Comprobaciones de imágenes, aislamiento y Django aprobadas; 21 contenedores protegidos intactos, incluido worker.

HTTPS verificado con una cuenta real de alumno de cada escuela: ingreso por matrícula, escuela correcta, cinco secciones, datos propios, redirección de Caja al espacio académico, cambio de contraseña disponible, escritorio/móvil y cierre de sesión. No se crearon cuentas, prácticas ni evaluaciones ni se cambiaron contraseñas. Doble perfil comprobado en las pruebas aisladas; no se inventaron funciones en producción para probarlo. Continúan pendientes las asignaciones académicas reales por Dirección.
