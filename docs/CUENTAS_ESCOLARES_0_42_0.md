# Cuentas escolares: clasificación y contacto — 0.42.0

Implementación solicitada el 26/10/2026. Preparada para revisión; no publicada. Producción permanece en 0.41.1.

## Operación

Crear cuenta solicita Alumno, Colaborador o Alumno y colaborador. Si incluye alumno, exige correo, móvil, matrícula y programa y guarda usuario, membresías y registro académico en una transacción. Una matrícula o usuario duplicado no deja cuentas parciales. Correo y móvil son opcionales para colaboradores; no son únicos ni habilitan ingreso, recuperación o notificaciones. Se mantiene el acceso mediante usuario y contraseña y su política vigente.

El directorio muestra tipo y contacto y permite filtrar por tipo. Editar conserva el motivo, el estado previo y posterior en auditoría. Incorporar la condición de alumno exige datos académicos y contacto; un registro académico existente no se elimina ni pierde su condición por cambiar el tipo. La clasificación no concede ni revoca nombramientos. Matrícula y programa existentes se muestran, sin modificarlos desde esta edición.

Registrar alumno en Académico conserva la selección con búsqueda por apellidos y carga el contacto desde el detalle autorizado de la cuenta. Permite completar correo/móvil y usa su versión para detectar cambios concurrentes. Registrar un colaborador lo convierte en Alumno y colaborador. Los errores conservan el formulario. Se mantienen las restricciones de autoridades, cuentas propias protegidas y cuentas compartidas; ninguna de estas rutas amplía permisos sobre ellas.

## Datos y compatibilidad

Migración aditiva `0050_school_account_profile`: `SchoolMember.account_type` y `SchoolMember.mobile`, con valores por defecto también en PostgreSQL para permitir volver al código anterior sin eliminar columnas. Tipos: `unclassified`, `student`, `collaborator`, `both`. El correo se mantiene en User; no se replica en AcademicStudent. Móvil y clasificación son escolares.

La migración reconoce sólo alumnos cuyo registro corresponde a la escuela e institución de la membresía. Las demás cuentas quedan Por clasificar. No infiere condición de colaborador por un nombramiento, no inventa contacto y no modifica acceso ni registros académicos. Las cuentas antiguas pueden conservar contacto incompleto; se permite corregir nombres o dar de baja sin completarlo. En un alumno no se permite vaciar un dato de contacto que ya estaba registrado.

Se extienden POST `/api/v1/schools/{school}/users/`, GET/PATCH `/api/v1/schools/{school}/accounts/{user}/` y listado con filtro `account_type`. Los campos son `account_type`, `email`, `mobile`, `enrollment` y `program`; matrícula/programa sólo crean el registro académico cuando falta. El detalle añade `has_student` y el registro académico disponible. Para compatibilidad, un cliente anterior que omite clasificación sigue creando una cuenta Por clasificar, sin registro de alumno; el formulario nuevo exige elegir uno de los tres tipos operativos.

POST `/api/v1/academic/students/` admite contacto y `account_version` del detalle. Para enviar cambios de contacto exige versión; si está obsoleta responde 409. El registro escolar exige contacto efectivo completo y no permite crear un segundo AcademicStudent. La ruta heredada sin escuela conserva su contrato y no permite enviar contacto escolar. No se habilita inscripción simultánea entre escuelas.

Móvil: elimina espacios/guiones, convierte diez dígitos a +52 y admite números internacionales con +, primer dígito no cero y entre 8 y 15 dígitos. Se valida correo en Django y se conservan CSRF, las restricciones de gestión y la unicidad de usuario/matrícula. No hay carga inicial de datos.

## Evidencia

- Compilación Next.js y TypeScript correctas.
- 75 pruebas en PostgreSQL privado: cuentas, perfiles, académico, escuelas y agenda; comprobaciones Django, ausencia de migraciones pendientes de generar y validación OpenAPI correctas.
- Tres recorridos de navegador contra Django/PostgreSQL reales: alta conjunta y fallo atómico por matrícula duplicada, edición del móvil y tipo, persistencia, formulario móvil/teclado, directorio/baja/reactivación y registro desde selector académico con contacto. Datos exclusivamente efímeros. Los primeros intentos detectaron etiquetas accesibles imprecisas y expectativas de pruebas antiguas; corregidas y verificadas.
- Restauración de un respaldo propio y migración aislada por socket Unix privado: 3,351 filas originales preservadas en 45 tablas con datos; última migración 0050. No se aplicó la migración en producción.
- Captura: `docs/capturas/cuenta-tipo-contacto-0.42.0.png`.

## Paquete y publicación pendiente

Paquete: `deploy/demo/runtime/releases/0.42.0-20261027T025937Z` (UTC). Contiene respaldo de preparación, informe de ensayo, manifiesto, imágenes fijadas y configuración de reversión. Backend `8ddf0297b883`, frontend `8a521da5fb6b`. Sin activación, semillas ni cuentas ficticias en producción.

Comprobar con `python3 deploy/demo/redeploy-school-profile.py check <paquete>`. La publicación requiere autorización específica para **0.42.0, backend y frontend, migración con respaldo y breve interrupción de Salud Modelo**. El runner sólo detiene/reemplaza backend y reemplaza frontend; conserva worker, base y gateway, y comprueba todos los contenedores protegidos. Recarga únicamente el gateway del proyecto; no cambia configuración del VPS, certificados ni puertos.

La base se respalda antes de la activación y tras pausar backend. El worker de agenda sigue activo; el respaldo es una instantánea consistente de PostgreSQL, no una afirmación de ausencia de escritores. La migración sólo añade campos a membresías y clasifica registros académicos inequívocos; es compatible con el worker anterior.

La reversión repone imágenes anteriores y conserva esquema, cuentas, solicitudes y contacto recibidos. Nunca restaura automáticamente el respaldo sobre producción. El frontend anterior no muestra los campos nuevos; cualquier cuenta/registro académico creado durante una reversión requerirá revisar su clasificación al retomar la versión nueva. Antes de una publicación futura comprobar que las imágenes y los servicios activos coincidan con el manifiesto. Tras publicar, verificar por HTTPS formulario/directorio sin enviar cuentas inventadas.

Contribución parcial a ODO-OBJ-09 (participación académica) y ODO-OBJ-11 (identidades, permisos y trazabilidad). Pendientes: autorización de publicación, revisión de las clasificaciones existentes por Dirección y validación institucional de uso. No completa el expediente odontológico ni esos objetivos.

## Publicación autorizada y verificada

Publicada el 26/10/2026 (27/10 UTC) con autorización expresa. Migración 0050 aplicada, sin pendientes; backend/frontend actualizados y 21 contenedores protegidos sin cambios. Respaldo antes de activación, respaldo con backend pausado y archivos privados conservados. HTTPS con Salud y Odontología verifica tipos, contacto obligatorio condicional, directorio y móvil; acceso a escuela ajena rechazado. No se crearon cuentas/alumnos ni se enviaron cambios de contacto. Comparación de 3,319 filas originales en 99 tablas con el respaldo confirma conservación; se excluyen sesiones, migraciones, último ingreso y columnas nuevas. Evidencias en `profile-https.json`, `preservation-verification.json` y `verified-*.json` del paquete. La revisión institucional de cuentas Por clasificar sigue pendiente.
