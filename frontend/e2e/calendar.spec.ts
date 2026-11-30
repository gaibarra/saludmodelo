import { test, expect } from "@playwright/test";
import { DateTime } from "luxon";

test("calendario operativo: horarios de atención, día completo y bloqueos", async ({ page }) => {
  test.skip(process.env.E2E_CALENDAR_BLOCKS !== "1", "Requiere horarios de atención sintéticos");
  await page.goto("/personal");
  await page.getByLabel("Usuario", { exact: true }).fill("e2e_agenda_direction");
  await page.getByLabel("Contraseña", { exact: true }).fill(process.env.E2E_PASSWORD!);
  await page.getByRole("button", { name: "Ingresar", exact: true }).click();
  await expect(page.getByRole("link", { name: "Cambiar contraseña", exact: true })).toBeVisible();
  await page.goto("/calendario");

  const legend = page.getByRole("list", { name: "Estados del calendario" }).locator(".status-badge");
  await expect(legend).toHaveCount(8);
  const contrast = await legend.evaluateAll((badges) => {
      function luminance(color: string) {
        const weights = [0.2126, 0.7152, 0.0722];
        return color.match(/\d+/g)!.map(Number).slice(0, 3)
          .map((channel) => channel / 255)
          .map((value) => value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4)
          .reduce((sum, value, index) => sum + value * weights[index], 0);
      }
      return badges.map((badge) => {
        const { backgroundColor, color } = getComputedStyle(badge);
        return (luminance(backgroundColor) + 0.05) / (luminance(color) + 0.05);
      });
    });
  expect(Math.min(...contrast)).toBeGreaterThanOrEqual(4.5);

  const lanes = (time: string) => page.locator(`.fc-timegrid-slot-lane[data-time="${time}:00"]`);
  await expect(lanes("08:00")).toBeVisible();
  await expect(lanes("00:00")).toHaveCount(0);
  await expect(lanes("12:00")).not.toBeVisible();
  await expect(lanes("16:00")).toBeVisible();
  const morningEnd = (await lanes("11:45").boundingBox())!;
  const eveningStart = (await lanes("16:00").boundingBox())!;
  expect(eveningStart.y - morningEnd.y - morningEnd.height).toBeLessThan(2);
  await page.getByRole("button", { name: "Ver día completo" }).click();
  await expect(lanes("00:00")).toBeVisible();
  await expect(lanes("12:00")).toBeVisible();
  await expect(lanes("21:00")).toBeVisible();
  await page.getByRole("button", { name: "Mostrar horarios de atención" }).click();
  await expect(lanes("12:00")).not.toBeVisible();

  const day = DateTime.now().setZone("America/Merida").plus({ days: 2 }).toISODate()!;
  await page.getByLabel("Ir a fecha").fill(day);
  await page.getByLabel("Vista de calendario").selectOption("timeGridDay");
  await page.getByRole("button", { name: "Bloquear horario", exact: true }).click();
  const panel = page.getByRole("complementary", { name: "Detalle y operación de agenda" });
  await expect(panel.getByLabel("Recurso odontologia")).toBeChecked();
  await panel.getByLabel("Inicio", { exact: true }).fill(day + "T16:00");
  await panel.getByLabel("Fin", { exact: true }).fill(day + "T17:00");
  await panel.getByLabel("Actividad o motivo").fill("Capacitación del equipo");
  await panel.getByRole("button", { name: "Guardar bloqueo" }).click();
  await expect(page.getByText("Horario bloqueado.", { exact: true })).toBeVisible();
  const closure = page.getByRole("button", { name: "Capacitación del equipo, Recurso odontologia" });
  await closure.hover();
  await expect(page.locator(".cal-event-preview")).toContainText("Bloqueado · Recurso odontologia");
  await closure.click();
  await panel.getByRole("button", { name: "Retirar bloqueo" }).click();
  await expect(page.getByText("Bloqueo retirado.", { exact: true })).toBeVisible();
  await expect(page.getByRole("button", { name: /Capacitación del equipo/ })).toHaveCount(0);

  await page.getByRole("button", { name: "Ver día completo" }).click();
  await lanes("21:00").scrollIntoViewIfNeeded();
  const row = (await lanes("21:00").boundingBox())!;
  await page.mouse.click(row.x + row.width / 2, row.y + row.height / 2);
  await expect(panel.getByLabel("Inicio", { exact: true })).toHaveValue(day + "T21:00");
  await panel.getByLabel("Actividad o motivo").fill("Reunión de equipo");
  await panel.getByRole("button", { name: "Guardar bloqueo" }).click();
  const meeting = page.getByRole("button", { name: "Reunión de equipo, Recurso odontologia" });
  await expect(meeting).toBeVisible();
  await page.getByRole("button", { name: "Mostrar horarios de atención" }).click();
  await expect(meeting).toHaveCount(0);
  await page.getByRole("button", { name: "Ver día completo" }).click();
  await expect(meeting).toBeVisible();
});

test("calendario asistido: la sala sugiere y agenda confirma en una acción", async ({ page, browser }) => {
  test.skip(process.env.E2E_REQUEST_BOOKING !== "1", "Requiere sesiones sintéticas");
  const login = async (target: typeof page, username: string) => {
    await target.goto("/personal");
    await target.getByLabel("Usuario", { exact: true }).fill(username);
    await target.getByLabel("Contraseña", { exact: true }).fill(process.env.E2E_PASSWORD!);
    await target.getByRole("button", { name: "Ingresar", exact: true }).click();
  };
  await login(page, "e2e_room_therapist");
  await page.getByRole("link", { name: "Citas desde sala" }).click();
  await page.getByRole("button", { name: /SALA EVA/ }).click();
  const slot = DateTime.now().setZone("America/Merida").plus({ days: 6 }).set({ hour: 9, minute: 0 })
    .toFormat("yyyy-MM-dd'T'HH:mm");
  await page.getByLabel("Fecha y hora en la sede").fill(slot);
  await expect(page.getByLabel("Duración en minutos")).toHaveValue("60");
  await page.getByLabel("La persona aceptó este horario en sala").check();
  await page.getByRole("button", { name: "Enviar a agenda" }).click();
  await expect(page.getByRole("status")).toContainText("Pendiente de confirmación");

  const context = await browser.newContext();
  try {
    const desk = await context.newPage();
    await login(desk, "e2e_agenda_salud");
    await desk.getByRole("link", { name: "Atención y agenda", exact: true }).click();
    const today = DateTime.now().setZone("America/Merida").toISODate()!;
    await desk.getByLabel("Ir a fecha").fill(today);
    const attended = desk.locator(".fc-event").filter({
      has: desk.getByRole("button", { name: "SALA EVA, Asistió", exact: true }),
    });
    await expect(attended).toHaveCSS("background-color", "rgb(219, 234, 254)");
    await desk.getByRole("button", { name: /SALA EVA.*Siguiente cita/ }).click();
    const panel = desk.getByRole("dialog", { name: "Siguiente cita" });
    await expect(panel.getByLabel("Inicio", { exact: true })).toHaveValue(slot);
    await expect(panel.getByText("La persona aceptó este horario en sala.")).toBeVisible();
    await expect(panel.getByLabel("Canal de aceptación")).toHaveCount(0);
    await panel.getByRole("button", { name: "Confirmar cita" }).click();
    await expect(desk.getByText("Cita confirmada.", { exact: true })).toBeVisible();
    await expect(desk.getByRole("button", { name: /SALA EVA.*Siguiente cita/ })).toHaveCount(0);
  } finally {
    await context.close();
  }
});

test("calendario asistido: confirmar desde la solicitud presencial y telefónica", async ({ page }) => {
  test.skip(process.env.E2E_REQUEST_BOOKING !== "1", "Requiere solicitudes sintéticas");
  await page.goto("/personal");
  await page.getByLabel("Usuario", { exact: true }).fill("e2e_agenda_salud");
  await page.getByLabel("Contraseña", { exact: true }).fill(process.env.E2E_PASSWORD!);
  await page.getByRole("button", { name: "Ingresar", exact: true }).click();

  const date = DateTime.now().setZone("America/Merida").plus({ days: 3 }).set({ hour: 13, minute: 0 });
  for (const [channel, name] of [["in_person", "ENSAYO ELENA"], ["phone", "ENSAYO LUCÍA"]]) {
    const card = page.locator(".portal-request");
    const inPerson = channel === "in_person";
    const panel = page.getByRole("dialog", { name: inPerson ? "Agendar y confirmar cita" : "Agendar solicitud" });
    if (inPerson) {
      await page.getByRole("link", { name: "Revisar solicitud", exact: true }).first().click();
      await expect(card.getByText(name, { exact: false })).toBeVisible();
      await page.clock.setFixedTime(new Date("2026-11-30T05:40:00Z"));
      await card.getByRole("link", { name: "Agendar y confirmar cita" }).click();
    } else {
      await page.getByRole("link", { name: "Atención y agenda", exact: true }).click();
      const pending = page.getByRole("button", { name: /ENSAYO LUCÍA/ });
      await pending.click();
      await expect(panel.getByText(name, { exact: true })).toBeVisible();
      await page.keyboard.press("Escape");
      await expect(panel).toHaveCount(0);
      await expect(pending).toBeFocused();
      await pending.click();
    }
    await expect(page).toHaveURL(/calendario\?solicitud=/);
    const request = new URL(page.url()).searchParams.get("solicitud");
    await expect(panel.getByText(name, { exact: true })).toBeVisible();
    const site = panel.getByRole("combobox", { name: "Sede", exact: true });
    await expect(site.locator("option:checked")).toHaveText("Sede del ensayo de portal");
    const resource = panel.getByLabel("Recurso psicologia", { exact: true });
    const start = panel.getByLabel("Inicio", { exact: true });
    const duration = panel.getByLabel("Duración en minutos");
    await expect(resource).toBeChecked();
    await expect(duration).toHaveValue("60");

    if (channel === "in_person") {
      await expect(start).toHaveValue("2026-11-30T00:00");
      await resource.uncheck();
      await duration.fill("45");
      await expect(resource).not.toBeChecked();
      await expect(panel.getByRole("button", { name: "Confirmar cita" })).toBeDisabled();
      await site.selectOption({ label: "Sede Pacífico de ensayo" });
      await expect(start).toHaveValue("2026-11-29T22:00");
      const pacificResources = panel.getByRole("checkbox", { name: /Consultorio Pacífico/ });
      await expect(pacificResources).toHaveCount(2);
      await expect(pacificResources.nth(0)).not.toBeChecked();
      await expect(pacificResources.nth(1)).not.toBeChecked();
      await start.fill("2026-12-01T15:25");
      await site.selectOption({ label: "Sede del ensayo de portal" });
      await expect(start).toHaveValue("2026-12-01T15:25");
      await expect(duration).toHaveValue("45");
      await expect(resource).toBeChecked();
      await page.clock.setFixedTime(new Date());
    }

    const confirm = panel.getByRole("button", { name: "Confirmar cita" });
    await panel.getByRole("combobox", { name: "Canal de aceptación" }).selectOption(channel);
    if (!inPerson) {
      await expect(panel.getByText("15/01/2020 · 16:30", { exact: true })).toBeVisible();
      await expect(panel.getByText("Después de las 16:00", { exact: true })).toBeVisible();
      await expect(start).toHaveValue("2020-01-15T16:30");
      await confirm.click();
      await expect(panel.getByRole("alert")).toContainText("El horario debe ser futuro");
      await expect(panel.getByRole("button", { name: "Enviar propuesta" })).toBeVisible();
    }
    await start.fill(date.toFormat("yyyy-MM-dd'T'HH:mm"));
    await duration.fill("45");
    if (inPerson) {
      await page.setViewportSize({ width: 390, height: 844 });
      await page.clock.setFixedTime(new Date(Date.now() + 60 * 60 * 1000));
      expect(await panel.evaluate((el) => el.scrollWidth <= el.clientWidth + 1)).toBe(true);
    } else {
      await confirm.click();
      await expect(panel.getByRole("alert")).toContainText("Un recurso ya está reservado");
      await start.fill(date.plus({ hours: 1 }).toFormat("yyyy-MM-dd'T'HH:mm"));
    }
    const booking = page.waitForResponse((response) =>
      response.url().endsWith("/api/v1/staff/calendar/bookings/") && response.status() === 201,
    );
    await confirm.click();
    const { results: [entry] } = await (await booking).json();
    expect(entry).toMatchObject({ status: "confirmed", origin: channel, acceptance: { channel, contact_person: name } });
    await expect(page.getByText("Cita confirmada.", { exact: true })).toBeVisible();
    await expect(panel).toHaveCount(0);
    const detail = page.getByRole("complementary", { name: "Detalle y operación de agenda" });
    await expect(detail.getByRole("heading", { name })).toBeVisible();
    await expect(detail.getByText("Confirmada", { exact: true })).toBeVisible();
    await detail.getByRole("link", { name: "Ver solicitud", exact: true }).click();
    await expect(page).toHaveURL(`/solicitudes-servicio?request=${request}`);
    await expect(card.getByText("Sesiones agendadas", { exact: true })).toBeVisible();
    await expect(card.getByRole("link", { name: "Agendar y confirmar cita" })).toHaveCount(0);
    await page.getByRole("link", { name: "Mis pendientes", exact: true }).click();
    if (channel === "in_person") {
      await page.setViewportSize({ width: 1280, height: 900 });
      await page.clock.setFixedTime(new Date());
    }
  }
  await expect(page.getByRole("button", { name: "Por atender (0)", exact: true })).toBeVisible();
});

test("calendario asistido: persona sin cuenta, serie y gestión por teléfono", async ({
  page,
}) => {
  test.skip(process.env.E2E_PORTAL_PILOT !== "1", "Requiere fixtures privados");
  page.setDefaultTimeout(20000);
  await page.goto("/personal");
  await page.getByLabel("Usuario", { exact: true }).fill("e2e_agenda_salud");
  await page
    .getByLabel("Contraseña", { exact: true })
    .fill(process.env.E2E_PASSWORD!);
  await page.getByRole("button", { name: "Ingresar", exact: true }).click();
  await page
    .getByRole("link", { name: "Atención y agenda", exact: true })
    .click();
  await expect(
    page.getByRole("heading", { name: "Tiempo para cuidar" }),
  ).toBeVisible();
  await page
    .getByRole("button", { name: "＋ Agendar cita", exact: true })
    .click();
  const panel = page.getByRole("complementary", {
    name: "Detalle y operación de agenda",
  });
  await panel
    .getByRole("combobox", { name: "Servicio", exact: true })
    .selectOption({ index: 1 });
  await panel
    .getByRole("button", { name: "Registrar persona sin cuenta" })
    .click();
  await panel.getByLabel("Apellidos", { exact: true }).fill("PÉREZ ENSAYO");
  await panel.getByLabel("Nombres", { exact: true }).fill("MARÍA");
  await panel.getByLabel("Sin contacto disponible", { exact: true }).check();
  await panel
    .getByRole("button", { name: "Guardar ficha", exact: true })
    .click();
  await expect(panel.getByText(/Folio/)).toBeVisible();
  await panel
    .getByRole("combobox", { name: "Sede", exact: true })
    .selectOption({ label: "Sede del ensayo de portal" });
  await panel.getByLabel("Recurso psicologia", { exact: true }).check();
  const date = DateTime.now()
    .setZone("America/Merida")
    .plus({ days: 2 })
    .set({ hour: 10, minute: 0, second: 0, millisecond: 0 });
  await panel
    .getByLabel("Inicio", { exact: true })
    .fill(date.toFormat("yyyy-MM-dd'T'HH:mm"));
  await panel.getByLabel("Duración en minutos").fill("45");
  await panel.getByText("Más opciones", { exact: true }).click();
  await panel.getByLabel("Agendar varias sesiones").check();
  await panel
    .getByLabel(
      [
        "Lunes",
        "Martes",
        "Miércoles",
        "Jueves",
        "Viernes",
        "Sábado",
        "Domingo",
      ][date.weekday - 1],
      { exact: true },
    )
    .check();
  await panel.getByLabel("Número máximo de sesiones").fill("2");
  await panel.getByRole("combobox", { name: "Canal de aceptación" }).selectOption("phone");
  await panel.getByRole("button", { name: "Revisar fechas de la serie" }).click();
  await expect(panel.getByRole("heading", { name: "Fechas para revisar" })).toBeVisible();
  await panel.getByRole("button", { name: "Confirmar cita" }).click();
  await expect(page.getByText("Cita confirmada.", { exact: true })).toBeVisible();
  await panel.getByRole("button", { name: "Cerrar panel ×" }).click();
  await page.getByLabel("Ir a fecha").fill(date.toISODate()!);
  const appointment = page.getByRole("button", { name: "PÉREZ ENSAYO MARÍA, Confirmada" }).first();
  await expect(appointment.locator("strong")).toHaveCSS("color", "rgb(20, 83, 45)");
  const gridAppointment = page.locator(".fc-event").filter({ has: appointment }).first();
  await expect(gridAppointment).toHaveCSS("background-color", "rgb(220, 252, 231)");
  const originalSize = await appointment.evaluate((event) => [event.clientWidth, event.clientHeight]);
  await appointment.hover();
  const enlarged = page.locator(".cal-event-preview");
  await expect(enlarged).toBeVisible();
  await expect(enlarged.locator("strong")).toHaveText("PÉREZ ENSAYO MARÍA");
  await expect(enlarged.locator("strong")).toHaveCSS("font-size", "18px");
  await expect(enlarged).toContainText("10:00 – 10:45");
  await expect(enlarged.getByText("Confirmada", { exact: true }))
    .toHaveCSS("background-color", "rgb(220, 252, 231)");
  expect(await appointment.evaluate((event) => [event.clientWidth, event.clientHeight])).toEqual(originalSize);
  const bounds = (await enlarged.boundingBox())!;
  const viewport = page.viewportSize()!;
  expect(bounds.x).toBeGreaterThanOrEqual(0);
  expect(bounds.y).toBeGreaterThanOrEqual(0);
  expect(bounds.x + bounds.width).toBeLessThanOrEqual(viewport.width);
  expect(bounds.y + bounds.height).toBeLessThanOrEqual(viewport.height);
  await enlarged.hover();
  await expect(enlarged).toBeVisible();
  await page.mouse.move(4, 4);
  await expect(enlarged).toHaveCount(0);
  await appointment.focus();
  await expect(enlarged).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(enlarged).toHaveCount(0);
  await expect(appointment).toBeFocused();

  await page.getByLabel("Vista de calendario").selectOption("dayGridMonth");
  await page.getByLabel("Ir a fecha").fill(date.toISODate()!);
  await expect(gridAppointment).toHaveCSS("background-color", "rgb(220, 252, 231)");
  await page.getByText("PÉREZ ENSAYO MARÍA", { exact: false }).first().click();
  await expect(
    panel.getByRole("heading", { name: "PÉREZ ENSAYO MARÍA" }),
  ).toBeVisible();
  await panel.getByRole("button", { name: "Cambiar horario", exact: true }).click();
  await panel.getByLabel("Nuevo inicio").fill(date.plus({ hours: 2 }).toFormat("yyyy-MM-dd'T'HH:mm"));
  await expect(panel.getByLabel("Duración del nuevo horario (minutos)")).toHaveValue("45");
  await panel.getByRole("combobox", { name: "Motivo", exact: true }).selectOption("Solicitud de la persona");
  await panel
    .getByRole("button", { name: "Guardar gestión", exact: true })
    .click();
  await expect(panel).toHaveCount(0);
  await page.screenshot({
    path: "test-results/calendario-escritorio.png",
    fullPage: true,
  });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.getByLabel("Vista de calendario").selectOption("listWeek");
  await expect(appointment.getByText("Confirmada", { exact: true }))
    .toHaveCSS("background-color", "rgb(220, 252, 231)");
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  await page.locator(".cal-event").first().focus();
  await page.keyboard.press("Enter");
  await expect(panel).toBeVisible();
  await expect(
    panel.getByRole("button", { name: "Cerrar panel ×" }),
  ).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(panel).toHaveCount(0);
  await page.screenshot({
    path: "test-results/calendario-movil.png",
    fullPage: true,
  });
});
