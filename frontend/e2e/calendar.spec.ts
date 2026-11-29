import { test, expect } from "@playwright/test";
import { DateTime } from "luxon";

test("calendario asistido: confirmar desde la solicitud presencial y telefónica", async ({ page }) => {
  test.skip(process.env.E2E_REQUEST_BOOKING !== "1", "Requiere solicitudes sintéticas");
  await page.goto("/personal");
  await page.getByLabel("Usuario", { exact: true }).fill("e2e_agenda_salud");
  await page.getByLabel("Contraseña", { exact: true }).fill(process.env.E2E_PASSWORD!);
  await page.getByRole("button", { name: "Ingresar", exact: true }).click();

  const panel = page.getByRole("complementary", { name: "Detalle y operación de agenda" });
  const date = DateTime.now().setZone("America/Merida").plus({ days: 3 }).set({ hour: 13, minute: 0 });
  for (const [channel, name] of [["in_person", "ENSAYO ELENA"], ["phone", "ENSAYO LUCÍA"]]) {
    await page.getByRole("link", { name: "Revisar solicitud", exact: true }).first().click();
    const card = page.locator(".portal-request");
    await expect(card.getByText(name, { exact: false })).toBeVisible();
    const request = new URL(page.url()).searchParams.get("request");
    if (channel === "in_person") await page.clock.setFixedTime(new Date("2026-11-30T05:40:00Z"));
    await card.getByRole("link", { name: "Agendar y confirmar cita" }).click();
    await expect(page).toHaveURL(`/calendario?solicitud=${request}`);
    await expect(panel.getByRole("heading", { name: "Agendar y confirmar cita" })).toBeVisible();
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
      await expect(panel.getByRole("button", { name: "Revisar disponibilidad y fechas" })).toBeDisabled();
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

    await start.fill(date.toFormat("yyyy-MM-dd'T'HH:mm"));
    await duration.fill("45");
    const acceptance = panel.getByLabel("La persona aceptó estos horarios; confirmar al guardar");
    const review = panel.getByRole("button", { name: "Revisar disponibilidad y fechas" });
    await expect(acceptance).toHaveCount(0);
    await review.click();
    await expect(panel.getByRole("heading", { name: "Fechas para revisar" })).toBeVisible();
    const confirm = panel.getByRole("button", { name: "Confirmar las fechas revisadas" });
    if (channel === "phone") {
      await expect(panel.getByText(/Un recurso ya está reservado/)).toBeVisible();
      await expect(confirm).toHaveCount(0);
      await start.fill(date.plus({ hours: 1 }).toFormat("yyyy-MM-dd'T'HH:mm"));
      await review.click();
    }
    const contactChannel = panel.getByRole("combobox", { name: "Canal", exact: true });
    await expect(contactChannel).toHaveValue("");
    await contactChannel.selectOption(channel);
    await panel.getByLabel("Persona contactada", { exact: true }).fill(name);
    await panel.getByLabel("Observación de la gestión").fill("Aceptó el horario acordado.");
    await expect(acceptance).not.toBeChecked();
    await confirm.click();
    await expect(acceptance).toBeFocused();
    await acceptance.check();
    const booking = page.waitForResponse((response) =>
      response.url().endsWith("/api/v1/staff/calendar/bookings/") && response.status() === 201,
    );
    await confirm.click();
    const { results: [entry] } = await (await booking).json();
    expect(entry).toMatchObject({ status: "confirmed", origin: channel, acceptance: { channel, contact_person: name } });
    await expect(page.getByText("Cita confirmada.", { exact: true })).toBeVisible();
    await expect(panel.getByRole("heading", { name })).toBeVisible();
    await expect(panel.getByText("Confirmada", { exact: true })).toBeVisible();
    await panel.getByRole("link", { name: "Ver solicitud", exact: true }).click();
    await expect(page).toHaveURL(`/solicitudes-servicio?request=${request}`);
    await expect(card.getByText("Sesiones agendadas", { exact: true })).toBeVisible();
    await expect(card.getByRole("link", { name: "Agendar y confirmar cita" })).toHaveCount(0);
    await page.getByRole("link", { name: "Mis pendientes", exact: true }).click();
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
  await panel
    .getByLabel("La persona aceptó estos horarios; confirmar al guardar")
    .check();
  await panel
    .getByLabel("Persona contactada", { exact: true })
    .fill("MARÍA PÉREZ");
  await panel
    .getByLabel("Observación de la gestión")
    .fill("Acepta ambas fechas por teléfono.");
  await panel
    .getByRole("button", { name: "Revisar disponibilidad y fechas" })
    .click();
  await expect(
    panel.getByRole("heading", { name: "Fechas para revisar" }),
  ).toBeVisible();
  await panel
    .getByRole("button", { name: "Confirmar las fechas revisadas" })
    .click();
  await expect(page.getByRole("status")).toContainText("Cambio guardado");
  await page.getByLabel("Vista de calendario").selectOption("dayGridMonth");
  await page.getByLabel("Ir a fecha").fill(date.toISODate()!);
  await page.getByText("PÉREZ ENSAYO MARÍA", { exact: false }).first().click();
  await expect(
    panel.getByRole("heading", { name: "PÉREZ ENSAYO MARÍA" }),
  ).toBeVisible();
  await panel
    .getByRole("combobox", { name: "Gestión", exact: true })
    .selectOption("reschedule");
  await panel
    .getByLabel("Nuevo inicio")
    .fill(date.plus({ hours: 2 }).toFormat("yyyy-MM-dd'T'HH:mm"));
  await panel
    .getByLabel("Nuevo fin")
    .fill(date.plus({ hours: 2, minutes: 45 }).toFormat("yyyy-MM-dd'T'HH:mm"));
  await panel
    .getByLabel("Persona contactada", { exact: true })
    .fill("MARÍA PÉREZ");
  await panel
    .getByLabel("Observación de la gestión")
    .fill("Se ofrece alternativa; pendiente de aceptar.");
  await panel.getByLabel("Motivo y observaciones").fill("Pide otra hora");
  page.once("dialog", (d) => d.accept());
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
