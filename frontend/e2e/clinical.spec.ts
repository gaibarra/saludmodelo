import { expect, test } from "@playwright/test";
import { readFileSync } from "node:fs";

test("Expediente clínico: entrevista desde la cita, borrador y consulta móvil", async ({
  page,
  context,
  baseURL,
}) => {
  test.skip(
    process.env.E2E_CLINICAL !== "1",
    "Requiere datos sintéticos aislados",
  );
  const data = JSON.parse(
    readFileSync(process.env.E2E_CLINICAL_FIXTURE!, "utf8"),
  ) as { session: string; appointment: string; proof: string };
  await context.addCookies([
    {
      name: "sessionid",
      value: data.session,
      url: baseURL!,
      httpOnly: true,
      sameSite: "Lax",
    },
  ]);
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/expediente");
  await page.getByRole("link", { name: "Alba Sintética" }).click();
  await expect(page).toHaveURL(new RegExp(data.appointment));
  await page.getByRole("button", { name: "Abrir primera valoración" }).click();
  await expect(
    page.getByRole("heading", { name: "Alba Sintética" }),
  ).toBeVisible();
  await page.getByLabel("Edad si se desconoce la fecha").fill("29");
  await page.getByLabel("Sexo registrado").fill("Registrado");
  await page
    .getByLabel("Domicilio", { exact: true })
    .fill("Domicilio sintético");
  await page.getByLabel("Quién aporta la información").fill("Paciente");
  await page.getByRole("button", { name: "Guardar y continuar" }).click();
  await page
    .getByLabel("¿Qué le trae hoy?")
    .fill("Evaluación funcional sintética");
  await page.getByLabel("¿Refiere dolor?").selectOption("yes");
  await expect(
    page.getByLabel("Zona, irradiación, sensaciones, agravantes y alivio"),
  ).toBeVisible();
  await page.getByLabel("¿Refiere dolor?").selectOption("no");
  await expect(
    page.getByLabel("Zona, irradiación, sensaciones, agravantes y alivio"),
  ).toHaveCount(0);
  await page
    .getByLabel("Revisión profesional de alertas")
    .selectOption("continue");
  await page.getByRole("button", { name: "Guardar y continuar" }).click();
  await expect(
    page.getByRole("button", { name: "Guardar decisión" }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Seguimiento", exact: true }).click();
  await page.getByRole("button", { name: "Nueva nota" }).click();
  await page
    .getByLabel("Subjetivo", { exact: true })
    .fill("Contenido sintético");
  await page.getByRole("button", { name: "Guardar borrador" }).click();
  await expect(
    page.getByRole("button", { name: "Enviar borrador a revisión" }),
  ).toBeVisible();
  await page
    .getByRole("button", { name: "Otros servicios", exact: true })
    .click();
  await expect(
    page.getByText("Sin otras atenciones o citas visibles en esta consulta."),
  ).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBeTruthy();
  await page.reload();
  await expect(
    page.getByRole("heading", { name: "Alba Sintética" }),
  ).toBeVisible();
  await expect(page.getByLabel("¿Qué le trae hoy?")).toHaveValue(
    "Evaluación funcional sintética",
  );
  await page.getByRole("button", { name: "3. Autorizaciones" }).click();
  await page.getByLabel("Documento y finalidad").selectOption("media");
  await page.locator('select[name="decision"]').selectOption("accepted");
  await page.getByLabel("Nombre completo del firmante").fill("Alba Sintética");
  await page
    .getByLabel("Referencia de la constancia firmada")
    .fill("Constancia de ensayo");
  await page.getByRole("button", { name: "Guardar decisión" }).click();
  await expect(
    page.getByText(/Fotos y videos clínicos · Registrada/),
  ).toBeVisible();
  await context.setExtraHTTPHeaders({ "X-Clinical-Device-Proof": data.proof });
  await page.getByRole("button", { name: "Seguimiento", exact: true }).click();
  await page.getByRole("button", { name: /Valoración inicial/ }).click();
  await page.getByLabel("Archivo de la biblioteca gestionada").setInputFiles({
    name: "ensayo.jpg",
    mimeType: "image/jpeg",
    buffer: Buffer.from("ffd8ffd9", "hex"),
  });
  await page
    .getByLabel("Descripción breve")
    .fill("Archivo sintético, pendiente de inspección");
  await page.getByRole("button", { name: "Incorporar captura" }).click();
  await expect(
    page.getByText("Archivo recibido. Queda pendiente de inspección y cotejo."),
  ).toBeVisible();
  await page
    .getByRole("button", { name: "Memoria gráfica y documentos" })
    .click();
  await expect(page.getByText("En inspección", { exact: true })).toBeVisible();
});

test("Expediente clínico con original en papel: imprimir y cotejar", async ({
  page,
  context,
  baseURL,
}) => {
  test.skip(
    process.env.E2E_CLINICAL_PAPER !== "1",
    "Requiere una política sintética de original en papel",
  );
  const data = JSON.parse(
    readFileSync(process.env.E2E_CLINICAL_FIXTURE!, "utf8"),
  ) as { session: string; appointment: string };
  await context.addCookies([
    {
      name: "sessionid",
      value: data.session,
      url: baseURL!,
      httpOnly: true,
      sameSite: "Lax",
    },
  ]);
  await page.goto("/expediente");
  await page.getByRole("link", { name: "Alba Sintética" }).click();
  await page.getByRole("button", { name: "Abrir primera valoración" }).click();
  await page.getByLabel("Edad si se desconoce la fecha").fill("29");
  await page.getByLabel("Sexo registrado").fill("Registrado");
  await page
    .getByLabel("Domicilio", { exact: true })
    .fill("Domicilio sintético");
  await page.getByLabel("Quién aporta la información").fill("Paciente");
  await page.getByRole("button", { name: "Guardar y continuar" }).click();
  await page
    .getByLabel("¿Qué le trae hoy?")
    .fill("Evaluación funcional sintética");
  await page
    .getByLabel("Revisión profesional de alertas")
    .selectOption("continue");
  await page.getByRole("button", { name: "Guardar y continuar" }).click();
  for (const purpose of ["rules", "privacy", "treatment"]) {
    const label =
      purpose === "rules"
        ? "Reglamento interno"
        : purpose === "privacy"
          ? "Aviso de privacidad"
          : "Atención y tratamiento";
    await page.getByLabel("Documento y finalidad").selectOption(purpose);
    await page.locator('select[name="decision"]').selectOption("accepted");
    await page
      .getByLabel("Nombre completo del firmante")
      .fill("Alba Sintética");
    await page
      .getByLabel("Referencia de la constancia firmada")
      .fill("Constancia de ensayo");
    await page.getByRole("button", { name: "Guardar decisión" }).click();
    await expect(
      page.getByText(new RegExp(label + " · Registrada")),
    ).toBeVisible();
  }
  await page.getByRole("button", { name: "Seguimiento", exact: true }).click();
  await page.getByRole("button", { name: "Nueva nota" }).click();
  for (const label of [
    "Subjetivo",
    "Objetivo y exploración",
    "Análisis",
    "Plan e indicaciones",
    "Pronóstico",
    "Objetivos medibles",
  ]) {
    await page.getByLabel(label, { exact: true }).fill("Contenido sintético");
  }
  await page.getByRole("button", { name: "Guardar borrador" }).click();
  await page
    .getByRole("button", { name: "Enviar borrador a revisión" })
    .click();
  const link = page.getByRole("link", {
    name: "Abrir hoja para imprimir y firmar",
  });
  const href = await link.getAttribute("href");
  const sheet = await page.request.get(href!);
  expect(sheet.status()).toBe(200);
  const html = await sheet.text();
  const code = html.match(/Código de cotejo <strong>([0-9A-F]{12})</u)?.[1];
  expect(code).toBeTruthy();
  await page.getByLabel("Código de cotejo").fill(code!);
  await page
    .getByLabel("Referencia y ubicación del original")
    .fill("Archivo de ensayo");
  const settings = {
    timeZone: "America/Merida",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  } as const;
  const date = new Intl.DateTimeFormat("en-CA", settings).format(new Date());
  await page.getByLabel("Fecha de firma").fill(date);
  await page.getByLabel("Cotejé esta versión", { exact: false }).check();
  await page.getByRole("button", { name: "Registrar revisión" }).click();
  await expect(page.getByText(/Cotejó/)).toBeVisible();
  await expect(
    page.getByText(/Fisioterapia de ensayo · .* · En atención/),
  ).toBeVisible();
});
