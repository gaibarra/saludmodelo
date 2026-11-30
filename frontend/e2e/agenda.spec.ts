import { test, expect } from "@playwright/test";
test("agenda: propuesta, aceptación en cuenta y telefónica con historial", async ({
  page,
  browser,
}) => {
  page.setDefaultTimeout(15000);
  test.skip(
    process.env.E2E_PORTAL_PILOT !== "1",
    "Isolated agenda fixture required",
  );
  await page.goto("/portal/cuenta");
  await page.getByLabel("Apellidos", { exact: true }).fill("Ensayo Agenda");
  await page.getByLabel("Nombre", { exact: true }).fill("Usuario");
  await page.getByLabel("Correo electrónico").fill("agenda@example.invalid");
  await page.getByLabel("Teléfono de contacto").fill("9991234567");
  await page
    .getByLabel("Contraseña", { exact: true })
    .fill(process.env.E2E_PASSWORD!);
  await page.getByRole("button", { name: "Crear cuenta", exact: true }).click();
  await page
    .getByRole("button", { name: "Solicitar cita", exact: true })
    .click();
  await page.getByRole("combobox", { name: "Servicio", exact: true })
    .selectOption({ label: "Servicio de ensayo odontologia" });
  await page.getByRole("button", { name: "Enviar solicitud", exact: true }).click();
  await page
    .getByRole("button", { name: "Ver solicitud", exact: true })
    .click();
  async function showOwn(section = "Necesita tu respuesta") {
    await page.getByRole("button", { name: new RegExp("^" + section) }).click();
    await page
      .getByRole("button", { name: "Ver detalle y acciones" })
      .first()
      .click();
  }
  const staffContext = await browser.newContext();
  const staff = await staffContext.newPage();
  staff.setDefaultTimeout(15000);
  try {
    await staff.goto(process.env.E2E_BASE_URL + "/personal");
    await staff
      .getByLabel("Usuario", { exact: true })
      .fill("e2e_agenda_odontologia");
    await staff
      .getByLabel("Contraseña", { exact: true })
      .fill(process.env.E2E_PASSWORD!);
    await staff.getByRole("button", { name: "Ingresar", exact: true }).click();
    await expect(
      staff.getByRole("link", { name: "Cambiar contraseña", exact: true }),
    ).toBeVisible();
    await staff.goto(process.env.E2E_BASE_URL + "/solicitudes-servicio");
    const card = staff
      .locator(".portal-request")
      .filter({ hasText: "agenda@example.invalid" });
    await expect(
      card.getByRole("button", { name: "Confirmar aceptación por teléfono" }),
    ).toHaveCount(0);
    await card
      .getByRole("combobox", { name: /Acción/ })
      .selectOption("request_information");
    await card.getByLabel("Motivo o mensaje").fill("Indique horario preferido");
    await card
      .getByRole("button", { name: "Pedir información", exact: true })
      .click();
    await expect(
      card.getByText("Información pendiente", { exact: true }),
    ).toHaveCSS("background-color", "rgb(255, 237, 213)");
    await page.reload();
    await showOwn();
    const own = page.locator(".portal-detail .portal-request");
    await own.getByRole("combobox", { name: /Acción/ }).selectOption("respond");
    await own.getByLabel("Motivo o mensaje").fill("Después de las 16 horas");
    await own
      .getByRole("button", { name: "Enviar información", exact: true })
      .click();
    await expect(
      own.getByText("Pendiente de revisión", { exact: true }),
    ).toBeVisible();
    const date = new Date(Date.now() + 3 * 86400000).toISOString().slice(0, 10);
    async function propose() {
      await staff.reload();
      await card
        .getByRole("combobox", { name: /Acción/ })
        .selectOption("propose");
      await card.getByLabel("Inicio", { exact: true }).fill(date + "T16:00");
      await card.getByLabel("Fin", { exact: true }).fill(date + "T17:00");
      await card.getByLabel("Sede", { exact: true }).selectOption({ index: 1 });
      await card.getByLabel("Recurso odontologia", { exact: true }).check();
      await card.getByLabel("Instrucciones").fill("Llegar diez minutos antes");
      await card
        .getByRole("button", { name: "Proponer cita", exact: true })
        .click();
      await expect(
        card.getByText("Propuesta pendiente de aceptación", { exact: true }),
      ).toHaveCSS("background-color", "rgb(255, 244, 206)");
    }
    await propose();
    await page.reload();
    await showOwn();
    await own.getByRole("combobox", { name: /Acción/ }).selectOption("accept");
    await own
      .getByLabel(
        "Confirmo que acepto la fecha, hora, duración y sede de esta propuesta.",
      )
      .check();
    await own
      .getByRole("button", { name: "Aceptar propuesta", exact: true })
      .click();
    await expect(own.getByText("Confirmada", { exact: true })).toBeVisible();
    await expect(own).toContainText("Aceptación: desde la cuenta");
    await own.getByRole("combobox", { name: /Acción/ }).selectOption("cancel");
    await own.getByLabel("Motivo o mensaje").fill("Cambio de disponibilidad");
    await own
      .getByRole("button", { name: "Cancelar cita", exact: true })
      .click();
    await expect(own.getByText("Cancelada", { exact: true })).toBeVisible();
    await own.getByRole("combobox", { name: /Acción/ }).selectOption("reopen");
    await own.getByLabel("Motivo o mensaje").fill("Solicito nueva propuesta");
    await own
      .getByRole("button", { name: "Solicitar reprogramación", exact: true })
      .click();
    await expect(
      own.getByText("Pendiente de revisión", { exact: true }),
    ).toBeVisible();
    await propose();
    await card
      .getByRole("button", {
        name: "Confirmar aceptación por teléfono",
        exact: true,
      })
      .click();
    await expect(
      card.getByText("La fecha y hora de la llamada se registran al confirmar."),
    ).toBeVisible();
    await expect(card.getByLabel("Fecha y hora de llamada")).toHaveCount(0);
    await expect(card.getByLabel("Motivo o mensaje")).toHaveCount(0);
    await expect(
      card.getByLabel("Observación de aceptación expresa"),
    ).toHaveCount(0);
    await card.getByLabel("Persona que aceptó la cita").fill("Usuario titular");
    await card
      .getByLabel(
        "Hablé con el usuario y aceptó expresamente esta fecha, hora y sede.",
      )
      .check();
    await card
      .getByRole("button", {
        name: "Confirmar aceptación por teléfono",
        exact: true,
      })
      .click();
    await expect(card.getByText("Confirmada", { exact: true }))
      .toHaveCSS("background-color", "rgb(220, 252, 231)");
    await expect(
      card.getByRole("button", { name: "Confirmar aceptación por teléfono" }),
    ).toHaveCount(0);
    await card.getByText("Historial de solicitudes y citas", { exact: true }).click();
    await expect(card.getByText("Aceptada", { exact: true }))
      .toHaveCSS("background-color", "rgb(220, 252, 231)");
    await page.reload();
    await showOwn("Próximas citas");
    await expect(own).toContainText("Aceptación: por teléfono");
    await own
      .getByText("Historial de solicitudes y citas", { exact: true })
      .click();
    await expect(own).toContainText("Cambio de disponibilidad");
    await expect(own).toContainText("Sustituye propuesta");
    await own.screenshot({ path: "test-results/portal-agenda.png" });
    await page.setViewportSize({ width: 390, height: 844 });
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBe(true);
  } finally {
    await staffContext.close();
  }
});

test("agenda: Dirección configura recursos y consulta sin operar citas", async ({
  page,
}) => {
  test.skip(
    process.env.E2E_PORTAL_PILOT !== "1",
    "Isolated agenda fixture required",
  );
  page.setDefaultTimeout(15000);
  await page.goto("/personal");
  await page
    .getByLabel("Usuario", { exact: true })
    .fill("e2e_agenda_direction");
  await page
    .getByLabel("Contraseña", { exact: true })
    .fill(process.env.E2E_PASSWORD!);
  await page.getByRole("button", { name: "Ingresar", exact: true }).click();
  await expect(
    page.getByRole("link", { name: "Cambiar contraseña", exact: true }),
  ).toBeVisible();
  const response = await page.request.get("/api/v1/schools/");
  const schools = await response.json();
  const school = schools.results.find(
    (s: { can_manage: boolean }) => s.can_manage,
  );
  expect(school).toBeTruthy();
  await page.goto(`/agenda?school=${school.id}`);
  await expect(
    page.getByRole("heading", { name: "Registrar recurso real" }),
  ).toBeVisible();
  const form = page.locator("form").filter({
    has: page.getByRole("heading", { name: "Registrar recurso real" }),
  });
  await form
    .getByLabel("Nombre", { exact: true })
    .fill("Sillón adicional de ensayo");
  await form.getByLabel("Tipo", { exact: true }).selectOption("chair");
  await form.getByLabel("Sede", { exact: true }).selectOption({ index: 1 });
  await form
    .getByLabel("Servicio de ensayo odontologia", { exact: true })
    .check();
  await form.getByRole("button", { name: "Guardar recurso" }).click();
  await expect(page.getByRole("status")).toContainText(
    "Configuración guardada",
  );
  await page
    .getByRole("button", { name: "Editar Sillón adicional de ensayo" })
    .click();
  const edit = page
    .locator("form")
    .filter({ has: page.getByRole("heading", { name: "Editar recurso" }) });
  await edit.getByLabel("Activo", { exact: true }).uncheck();
  await edit.getByRole("button", { name: "Guardar recurso" }).click();
  await expect(
    page
      .getByRole("button", { name: "Editar Sillón adicional de ensayo" })
      .locator(".."),
  ).toContainText("Inactivo");
  await page.goto("/solicitudes-servicio");
  await expect(
    page.getByText(/Servicio de ensayo odontologia:.*Sólo consulta/),
  ).toBeVisible();
  await expect(page.locator(".portal-request form")).toHaveCount(0);
});
