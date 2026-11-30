# Agenda de atención: primeros pasos

Desde el 30/11/2026, el Consultorio de Fisioterapia 1 de Campus Mérida atiende de lunes a viernes de **08:00 a 12:00 y de 15:00 a 19:00**, hora de Mérida. El directorio público de Salud Modelo y la disponibilidad de agenda usan ese horario. Los demás recursos requieren su configuración propia. [Ficha pública de Fisioterapia](https://plansaludmodelo.online/portal/servicios/fisioterapia)

## Antes de comenzar

Dirección valida quién recibe solicitudes, qué espacios y profesionales se pueden reservar y cuáles son sus horarios. En **Atención y agenda → Disponibilidad** se registran horarios y cierres por recurso. Los recursos compartidos requieren autorización sobre todos los servicios que los utilizan.

## Para atender a una persona

1. Abre **Atención y agenda**. Elige Día, Semana, Mes o Lista; filtra servicio, sede y recurso.
2. Pulsa **Agendar cita** o un horario del calendario. Si hay solicitud, ábrela desde **Por agendar**.
3. Busca la ficha de la persona. Si no existe, registra su nombre y contacto disponible. Quien no tenga correo, móvil o cuenta puede recibir atención; marca que no hay contacto disponible cuando corresponda.
4. Indica sede, recursos, inicio y duración. Puedes buscar horarios disponibles y preparar varias sesiones semanales. Revisa las fechas antes de guardar.
5. Si la persona ya aceptó por teléfono o en recepción, marca su aceptación y registra con quién hablaste y cuándo. Si no ha aceptado, se guarda una propuesta temporal, no una cita confirmada.

## Cambios, llamadas y asistencia

Abre la cita para cancelar o cambiar el horario. También puedes arrastrarla: se abre un formulario para revisar y confirmar el cambio. La cita anterior se conserva hasta que se acepte la alternativa. En una serie puedes elegir esta sesión o las siguientes; el sistema rechaza conflictos sin guardar cambios parciales.

Registra el canal, la persona contactada y el motivo. Si interviene un representante, registra su relación y cómo se comprobó la autorización. Una llamada sin aceptación no confirma una cita. Un aviso posterior al inicio se registra como incidencia, sin alterar la fecha de cancelación.

Para cerrar por teléfono una propuesta pendiente, abre **Confirmar aceptación por teléfono**, escribe quién aceptó, marca su aceptación del horario y guarda. El sistema registra la fecha y hora en ese momento. Disponible desde la versión 0.49.1.

Registra asistencia desde el inicio e inasistencia después del final. Las correcciones requieren motivo y conservan el resultado anterior. Puedes imprimir el comprobante desde el detalle de la cita.

## Si después desea usar su cuenta

La persona genera un código temporal en **Mi cuenta → Mis datos**. El responsable comprueba su identidad y folio antes de vincular la ficha de esa escuela. El sistema no une personas sólo porque tengan el mismo nombre o teléfono.

Las citas y solicitudes de cada escuela permanecen separadas. La agenda no envía automáticamente correos, mensajes de texto ni WhatsApp.

## Concertación breve y continuidad en sala — 0.49.0 publicada

- En **Solicitar cita**, el paciente elige servicio y, si tiene una preferencia, el día, la hora o la sede. Puede enviar desde la misma pantalla y gestionar la respuesta en **Mis solicitudes y citas**.
- Agenda abre el pendiente, utiliza o ajusta la fecha y la duración de 60 minutos y elige **Confirmar cita** después de registrar el canal de aceptación, o **Enviar propuesta** para que la persona acepte desde su cuenta. **Buscar horarios disponibles** ofrece alternativas. **Más opciones** reúne series e instrucciones.
- El terapeuta designado selecciona la sesión del día en **Citas desde sala**, indica el próximo horario y pulsa **Enviar a agenda**. Si la persona lo aceptó allí, puede marcarlo antes de enviar. Agenda abre el pendiente desde **Por agendar**, comprueba el horario y cierra el acuerdo. Si cambia el horario, pide una aceptación nueva.
- Desde el detalle se elige **Cambiar horario**, **Cancelar cita** o la acción de asistencia. Al enviar una alternativa, la cita anterior se mantiene hasta su aceptación. [Piloto y permisos de sala](../deploy/demo/REDEPLOY_0_49_0.md)

## Horarios visibles y bloqueos administrativos

- **Día** y **Semana** muestran los turnos de atención y las citas registradas. **Ver día completo** muestra las 24 horas. **Mostrar horarios de atención** vuelve a la vista abreviada.
- Dirección pulsa **Bloquear horario**, elige los recursos de una sede, indica inicio y fin y escribe la actividad o motivo. En el día completo también puede elegir directamente un horario fuera de atención. El bloqueo impide reservar los recursos en ese intervalo.
- Si ya hay una cita o propuesta vigente, agenda debe resolverla antes de guardar el bloqueo. Para liberar el intervalo, Dirección abre el bloqueo y pulsa **Retirar bloqueo**. El personal de agenda ve el horario bloqueado. El motivo se muestra a quien puede administrar el recurso.

Pasa el ratón sobre una cita o un bloqueo para ver la tarjeta ampliada con el nombre, el horario y el estado. Con el teclado, usa Tab para enfocar la tarjeta y Escape para cerrar la ampliación. Pulsa la tarjeta para abrir el detalle.

Desde 0.49.4, la leyenda del calendario identifica los colores por estado. Las citas confirmadas usan verde en el calendario, en la ampliación y en la bandeja de solicitudes. En **Mis consultas**, la etiqueta pasa de ámbar a azul al responder y a verde al resolver.
