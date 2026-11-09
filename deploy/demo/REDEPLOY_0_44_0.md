# Espacio del alumno 0.44.0

Estado: publicado el 28/10/2026 con autorización expresa. Respaldos, HTTPS de ambas escuelas, imágenes y Django verificados; 21 contenedores protegidos intactos.

Paquete: `runtime/releases/0.44.0-20261028T170916Z`. Base publicada: 0.43.0.

Alcance: sólo backend y frontend de Salud Modelo. Worker, infraestructura propia, otras aplicaciones y datos existentes conservados. Sin migraciones nuevas, bootstrap ni asignaciones académicas automáticas.

Validación: 37 pruebas backend en PostgreSQL privado y cinco recorridos de navegador aprobados; comprobaciones Django/API y compilación final aprobadas. Restauración del respaldo por socket privado conserva 9,669 filas originales en 47 tablas con registros, incluidas las cuentas importadas. Esquema 0051. Evidencias privadas en `validation/` del paquete.

Revisión funcional: [ESPACIO_ALUMNO_0_44_0.md](../../docs/ESPACIO_ALUMNO_0_44_0.md).

## Comprobación sin publicar

```sh
python3 deploy/demo/redeploy-school-profile.py check deploy/demo/runtime/releases/0.44.0-20261028T170916Z
```

## Publicación sólo después de autorización específica

```sh
python3 deploy/demo/redeploy-school-profile.py activate deploy/demo/runtime/releases/0.44.0-20261028T170916Z
```

El procedimiento toma respaldo actualizado y copia privada con una interrupción breve del backend propio. Comprobar por HTTPS el ingreso de alumnos de ambas escuelas, cinco secciones, identidad escolar, ausencia de enlaces administrativos, datos propios, cambio de contraseña disponible y cierre de sesión. Verificar regreso al espacio laboral de cuentas con función real cuando exista una elegible. No crear prácticas, evaluaciones, cuentas ni asignaciones ficticias en producción. Conservar worker y todos los contenedores ajenos.

## Reversión

```sh
python3 deploy/demo/redeploy-school-profile.py rollback deploy/demo/runtime/releases/0.44.0-20261028T170916Z
```

Revertir imágenes sin restaurar automáticamente una base anterior. Las cuentas, prácticas, evaluaciones e historial recibidos permanecen en el esquema compatible; volverá la navegación anterior. No publicar respaldos, credenciales ni manifiestos privados.
