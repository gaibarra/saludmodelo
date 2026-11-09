# Alta de alumnos desde Alumnos.xlsx

Estado: **aplicada y verificada el 28/10/2026**. 1,258 cuentas activas y registros académicos creados: 717 Salud y 541 Odontología.

El usuario confirmó el 28/10/2026 que **Clave Pago es la matrícula y el usuario de ingreso**, autorizó una excepción puntual de contacto incompleto y definió la contraseña provisional. Esta excepción no relaja las validaciones de las altas ordinarias.

Se revisaron 1,263 filas: cinco repeticiones idénticas se omiten y quedan 1,258 alumnos, 717 de Salud (ESA) y 541 de Odontología (ECD). No hay nombres completos repetidos entre esos alumnos.

Se incorporan nombre y apellidos separados, matrícula como usuario, clasificación Alumno, escuela, correo válido, móvil válido normalizado y código de carrera original. Cada cuenta tiene un registro académico; no se conceden funciones, permisos de administración, ciclos, rotaciones ni supervisores.

Hay 964 móviles ausentes, 37 incompletos, 36 correos ausentes y siete con formato inválido. Los valores faltantes o inválidos quedan vacíos para corregir; se conserva el archivo original y la revisión privada, sin inventar dígitos o direcciones. Un correo coincide con un colaborador de nombre distinto: no se fusionan identidades ni se modifica la cuenta existente. El correo no es identificador único ni credencial de ingreso de alumnos.

Campus, departamento, escuela, carrera, semestre, grupo, año y periodo se conservan como procedencia del alta en el historial de auditoría. Sus códigos permanecen literales: no se inventan denominaciones ni se transforma el periodo 3 en un ciclo con fechas supuestas. Estos antecedentes no constituyen todavía una ficha de inscripción por campus/cohorte visible en el módulo académico. Sexo se conserva en la fuente y revisión, sin crear un campo ajeno al modelo académico actual.

Procedimiento: respaldo, restauración en PostgreSQL aislado por socket Unix privado, ensayo de importación, reversión transaccional ante fallo, repetición sin duplicados, comprobación de permisos y contraseñas. Aplicación con respaldo actualizado y transacción única; sin desplegar, migrar ni reiniciar componentes. El historial del alta incluye huella del archivo y fila de origen; la contraseña no forma parte del historial.

Aporte parcial a ODO-OBJ-09 (identidad y registro académico) y ODO-OBJ-11 (separación escolar, trazabilidad y conservación). No acredita prácticas ni completa el expediente clínico.

Pendientes: corrección de contactos por cada escuela; denominaciones oficiales de carreras; vinculación explícita a ciclos/servicios/supervisores; evaluación de una ficha académica de campus/cohorte; regla general usuario = matrícula en formularios ordinarios y regularización de cuentas antiguas, independiente de esta importación.

## Resultado verificado

Restauración del respaldo en PostgreSQL privado, reversión ante fallo e idempotencia aprobadas. Tras aplicar, se cotejaron las 1,258 cuentas, matrículas, escuelas, contactos, contraseñas protegidas y eventos de auditoría contra el lote autorizado. Las 121 cuentas originales conservaron sus datos; los 23 contenedores permanecieron intactos. Sin despliegue, migración ni reinicio.

Comprobación HTTPS con una nueva cuenta real de cada escuela: ingreso mediante matrícula, consulta exclusiva de su registro académico, ausencia de acceso a administración escolar, opción de cambio de contraseña y cierre de sesión aprobados. No se cambiaron las contraseñas. El primer intento de cierre desde la herramienta de verificación fue rechazado; se completó por la interfaz normal sin cambiar la aplicación.

Contacto pendiente: Salud, 32 correos y 689 móviles; Odontología, 11 correos y 312 móviles. Se incluyen faltantes e inválidos. Los informes independientes están en `entregables/alumnos/Cuentas_Alumnos_Salud_2026-10-28.xlsx` y `entregables/alumnos/Cuentas_Alumnos_Odontologia_2026-10-28.xlsx`. No contienen contraseñas.

Respaldos, fuente normalizada, resultados del ensayo, auditoría y verificaciones privadas en `deploy/demo/runtime/alumnos-20261028/`. No distribuir estos archivos privados. El original Alumnos.xlsx no fue modificado.
