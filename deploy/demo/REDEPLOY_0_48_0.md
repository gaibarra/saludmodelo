# Salud Modelo 0.48.0

## Alcance

Paquete de publicación de backend, frontend y worker para el proyecto Compose `salud-modelo-demo` en `plansaludmodelo.online`. Incorpora el expediente de Fisioterapia y Readaptación Deportiva, cotejo de originales y evaluación agregada. Los indicadores `CLINICAL_ENABLED=0` y `CLINICAL_REAL_CASES_ENABLED=0` mantienen el expediente desactivado. Se conserva la agenda operativa y la configuración vigente de atención al público. La apertura del piloto de Campus Mérida requiere una autorización y configuración independientes. [Piloto de Campus Mérida](../../docs/PILOTO_CLINICO_FISIOTERAPIA_MERIDA.md)

La base del paquete es 0.47.0 con migración `0057_multiple_future_sessions`. El esquema final `0061_clinical_appointment_order` incorpora tablas clínicas y columnas aditivas. El paquete carece de altas de cuentas, nombramientos, políticas, citas o expedientes. El worker utiliza la misma imagen que el backend.

## Preparación y verificación

`prepare-clinical.py` verifica las imágenes en ejecución y la compatibilidad de dependencias con 0.47.0. Construye el frontend en un directorio temporal y fija el upstream del paquete al backend de la red interna. Genera imágenes derivadas con un contexto explícito, sin acceso de red durante el empaquetado. El manifiesto fija las imágenes por ID y contiene hashes de configuración y artefactos. El respaldo se toma por una operación de lectura del proyecto. El ensayo usa un clúster PostgreSQL desechable con socket Unix privado y la imagen backend candidata, compara las filas y columnas originales y comprueba que la migración deja vacías las tablas de casos clínicos.

El gateway sigue limitado a `127.0.0.1:3117`. PostgreSQL conserva `network_mode: none` y el socket propio. Backend, frontend y worker carecen de puertos publicados. La preparación compara los contenedores antes y después, incluidas las aplicaciones ajenas. Los archivos del paquete residen en el directorio privado `deploy/demo/runtime/releases`.

El comando `python3 deploy/demo/redeploy-calendar.py check <paquete>` verifica el paquete, los hashes, las imágenes, el inventario actual y las configuraciones de Compose.

## Activación y recuperación

La publicación requiere autorización específica para 0.48.0, sus migraciones y la breve interrupción de backend y worker del proyecto. El runner existente verifica el paquete, respalda la base y los archivos privados, pausa los componentes propios, aplica las migraciones y sustituye backend, frontend y worker. Valida HTTPS y recarga únicamente el gateway del proyecto. Conserva los contenedores de base, los volúmenes, el proxy del VPS y los certificados. El respaldo de preparación es evidencia del ensayo y el respaldo para recuperación se toma justo antes de la publicación.

Ante fallos posteriores a la migración, el manifiesto de contención mantiene las imágenes compatibles, la agenda en modo consulta y ambos indicadores clínicos apagados. Conserva el esquema y todas las escrituras recibidas. Si falla la migración, revisar el estado del proyecto antes de reanudarlo. Una restauración de datos requiere una decisión explícita, un punto de recuperación y conciliación de escrituras. Mantener siempre el aislamiento entre Salud y Odontología.

## Paquete verificado

El paquete **0.48.0-20261128T115310Z** quedó preparado el 28/11/2026 y su comprobación de sólo lectura pasó. La imagen frontend inició en un contenedor desechable con red deshabilitada y respondió con HTTP 200 en portal, calendario y expediente. El ensayo de la imagen backend exacta preservó **9,863 filas originales de 55 tablas pobladas** y llegó a la migración 0061 con cero casos clínicos. Durante la preparación, los 26 contenedores en ejecución conservaron su inventario y la versión activa era 0.47.0.

## Publicación

Publicada con autorización expresa el **28/11/2026**. La migración 0061 quedó aplicada y las comprobaciones de Django y del worker pasaron. Portal, calendario, expediente y catálogo respondieron por HTTPS. La agenda de Fisioterapia está operativa y ambos indicadores clínicos permanecen apagados, con cero políticas y expedientes clínicos. Se verificaron los respaldos previo, con el backend pausado y de archivos privados. Los 23 contenedores protegidos, incluidos PostgreSQL y el gateway del proyecto, conservaron su identidad e inventario. Evidencia en `publication-smoke.json` del paquete privado.
