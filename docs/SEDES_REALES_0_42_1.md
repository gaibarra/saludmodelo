# Sedes reales y retiro de demostración — 27/10/2026

## Captura ya aplicada

Por instrucción expresa se registraron mediante las API existentes, dentro de una transacción:

| Sede | Identificador | Zona horaria |
|---|---:|---|
| Universidad Modelo Campus Merida | 4 | America/Merida |
| Universidad Modelo Campus Valladolid | 5 | America/Merida |
| Universidad Modelo Campus Chetumal | 6 | America/Cancun |
| Plantel Escuela Modelo | 7 | America/Merida |

Se conserva la escritura solicitada y se elimina únicamente el espacio final de Plantel. Cada nueva sede tiene su campus correspondiente bajo la institución existente. No se asignan servicios, profesionales ni permisos automáticamente. La Casita (3) permanece sin cambios, igual que todos los servicios. Ambas escuelas consultan el catálogo institucional de lugares; compartir estos nombres no comparte agendas ni expedientes.

Respaldo y evidencia de alta: `deploy/demo/runtime/sedes-reales-20261027T142735Z/`. Verificación HTTPS autenticada de ambas escuelas aprobada; los 23 contenedores existentes permanecieron idénticos. Las altas no requieren despliegue. Script repetible: `deploy/demo/add-real-sites.py`.

## Retiro preparado, pendiente de publicación

La sede 1, «Sede de demostración», conserva la referencia del servicio archivado «Odontología · DEMO». No se borra físicamente ni se traslada ese historial a una sede real.

0.42.1 agrega `Site.archived_at` mediante migración aditiva 0051, excluye sedes archivadas de administración, escuela, agenda y catálogo público, e impide elegirlas al crear servicios o recursos. El comando `archive_demo_site` exige ID, nombre exacto de demostración y operador institucional activo; inspecciona por defecto y rechaza sedes con servicios, recursos o propuestas/citas activas. Conserva identificadores, auditoría y relaciones y no duplica el evento al repetirlo.

El paquete sólo reemplaza backend. Frontend y worker permanecen con sus imágenes y contenedores actuales. La columna nullable es compatible con el worker existente; el archivo propuesto no tiene recursos, solicitudes ni propuestas. No se ejecuta carga inicial de datos.

## Pendientes de captura

- Confirmar la sede de los servicios que aún indican «Ubicación por confirmar con el servicio»; no se presume que todos estén en Mérida.
- Registrar responsables y recursos reales por escuela/servicio.
- El nombre institucional y los campus históricos no se reescriben en esta operación de sedes.

Aporte parcial a ODO-OBJ-11 y ODO-OBJ-12: conservación de historial y catálogo real de sedes. No completa el expediente ni acredita validación institucional.

## Publicación y reversión

Solicitar autorización específica para publicar 0.42.1 (backend, migración y retiro). Antes de activar, verificar el paquete y respaldar nuevamente. Runner: `deploy/demo/redeploy-site-archive.py`; conserva frontend, worker, infraestructura y aplicaciones ajenas.

Después de activar:

```sh
python manage.py archive_demo_site --site 1 --expected-name 'Sede de demostración' --actor gibarra@modelo.edu.mx --apply
```

Comprobar HTTPS en ambas escuelas: cuatro nuevas sedes y La Casita visibles, sede DEMO ausente. Conservar por ahora la sede pendiente de confirmar.

Revertir únicamente la imagen del backend; mantener base, columna aditiva y todos los registros recibidos. El código anterior volvería a mostrar la sede archivada: advertir ese efecto antes de revertir. No restaurar automáticamente un respaldo antiguo ni eliminar las sedes reales.

## Validación concluida

Paquete revisable: `deploy/demo/runtime/releases/0.42.1-20261027T142940Z`. Imagen backend preparada `02027eef0fa8`; frontend y worker reutilizados sin publicación.

- Restauración en PostgreSQL aislado por socket privado y migración 0051 aprobadas.
- 3,370 filas originales en 45 tablas con datos conservadas, también después de ensayar el retiro dos veces.
- 68 pruebas de Django aprobadas: sedes, agenda, administración, escuelas y portal.
- Comprobaciones de Django y ausencia de migraciones faltantes aprobadas; imagen backend compilada.
- No hay cambios en frontend; no requiere nueva compilación.
- Altas verificadas por HTTPS en ambas escuelas. El ocultamiento en producción sigue pendiente de autorización y publicación.

## Publicada y retiro aplicado — 27/10/2026

Autorización expresa recibida para publicar 0.42.1 sólo backend, con respaldo, migración y breve interrupción propia, y aplicar el retiro. Activación completada; migración 0051 aplicada. Respaldos previo y con backend pausado y copia de archivos privados conservados en el paquete. Sin restaurar la base ni ejecutar carga de demostración.

Sede de demostración (1) archivada a las 14:46:50 UTC. La transacción verificó que servicios, otras sedes y relaciones históricas permanecieron iguales. Se conserva el vínculo del servicio DEMO ya archivado, sin trasladarlo a una sede real.

HTTPS autenticado verificó en Salud y Odontología que las cuatro sedes nuevas y La Casita siguen visibles y que DEMO desaparece de los catálogos de escuela y agenda. Migraciones al día e imágenes/aislamiento comprobados. Los 22 contenedores protegidos permanecieron intactos, incluidos frontend, worker, base, gateway y aplicaciones ajenas. No se modificaron puertos, certificados ni configuración del VPS.

Resuelto el pendiente de publicación y retiro. Continúa pendiente confirmar ubicaciones de servicios aún en «Ubicación por confirmar con el servicio» y registrar recursos y responsables reales. Evidencia: `activated.json`, `site-retirement.json`, `sites-https.json` y `verified-20261027T144621Z.json`.
