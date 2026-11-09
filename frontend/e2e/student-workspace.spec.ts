import { test, expect, Page, BrowserContext } from "@playwright/test";
async function login(page: Page, user: string) {
  await page.goto("/personal");
  await page.getByLabel("Usuario", { exact: true }).fill(user);
  await page
    .getByLabel("Contraseña", { exact: true })
    .fill(process.env.E2E_PASSWORD!);
  await page.getByRole("button", { name: "Ingresar", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "Mi espacio de alumno", exact: true }),
  ).toBeVisible();
}
async function staff(context: BrowserContext, user: string) {
  const base = process.env.E2E_BASE_URL!;
  const s = await (await context.request.get(base + "/api/v1/session/")).json();
  const r = await context.request.post(base + "/api/v1/session/", {
    headers: { "X-CSRFToken": s.csrf },
    data: { username: user, password: process.env.E2E_PASSWORD },
  });
  expect(r.status()).toBe(200);
  return { base, headers: { "X-CSRFToken": (await r.json()).csrf } };
}
test.beforeEach(() =>
  test.skip(
    process.env.E2E_STUDENT_WORKSPACE !== "1",
    "Private student fixture required",
  ),
);
test("alumno: inicio vacío, identidad escolar, rutas y teclado móvil", async ({
  page,
}) => {
  await login(page, "e2e_student_empty");
  await expect(page.locator(".student-eyebrow")).toHaveText(
    "Escuela de Salud de prueba",
  );
  const nav = page.getByRole("navigation", { name: "Mi formación" });
  await expect(nav.getByRole("button")).toHaveCount(5);
  await expect(
    page.getByText(/Tu escuela aún no te asigna una práctica/),
  ).toBeVisible();
  await expect(
    page.getByRole("link", { name: "Caja", exact: true }),
  ).toHaveCount(0);
  await page.goto("/caja");
  await expect(page).toHaveURL(/\/alumno/);
  await expect(
    page.getByRole("heading", { name: "Caja por servicio" }),
  ).toHaveCount(0);
  await nav.getByRole("button", { name: "Mi cuenta", exact: true }).focus();
  await page.keyboard.press("Enter");
  await expect(
    page.getByRole("heading", { name: "Cambiar contraseña" }),
  ).toBeVisible();
  await expect(
    page.getByText("Recuperación excepcional de acceso", { exact: true }),
  ).toHaveCount(0);
  await expect(page.getByText("SAL-002", { exact: true })).toBeVisible();
  await page.setViewportSize({ width: 390, height: 844 });
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  await page.screenshot({
    path: "../docs/capturas/alumno-salud-0.44.0.png",
    fullPage: true,
  });
});
test("alumno: práctica real, error conserva captura, devolución, evaluación e informe propio", async ({
  page,
  browser,
}) => {
  await login(page, "e2e_dental_student");
  await expect(page.locator(".student-eyebrow")).toHaveText(
    "Escuela de Odontología de prueba",
  );
  await page
    .getByRole("button", { name: "Mis prácticas", exact: true })
    .click();
  await page.getByText("Registrar mi práctica", { exact: true }).click();
  const form = page
    .locator("form")
    .filter({
      has: page.getByRole("button", { name: "Enviar a mi supervisor" }),
    });
  await form.getByLabel("Mi práctica asignada").selectOption({ index: 1 });
  await form
    .getByLabel("Actividad realizada")
    .fill("Práctica personal para revisión");
  await form.getByLabel("Fecha de la práctica").fill("2000-01-01");
  await form.getByLabel("Duración de tu participación (minutos)").fill("45");
  await form.getByLabel("Competencia trabajada").fill("Comunicación");
  await form
    .getByLabel("Referencia de evidencia", { exact: true })
    .fill("BIT-PRUEBA-01");
  await form.getByRole("button", { name: "Enviar a mi supervisor" }).click();
  await expect(page.getByRole("alert")).toBeVisible();
  await expect(form.getByLabel("Actividad realizada")).toHaveValue(
    "Práctica personal para revisión",
  );
  await form
    .getByLabel("Fecha de la práctica")
    .fill(new Date().toISOString().slice(0, 10));
  await form.getByRole("button", { name: "Enviar a mi supervisor" }).click();
  await expect(
    page.getByRole("status").filter({ hasText: "Registro guardado" }),
  ).toBeVisible();
  const mine = await (
    await page.request.get("/api/v1/academic/me/practices/")
  ).json();
  const row = mine.results.find(
    (r: any) => r.title === "Práctica personal para revisión",
  );
  expect(row).toBeTruthy();
  const staffContext = await browser.newContext();
  try {
    const a = await staff(staffContext, "e2e_dental_supervisor");
    let r = await staffContext.request.post(
      a.base + `/api/v1/academic/practices/${row.id}/review/`,
      {
        headers: a.headers,
        data: {
          version: row.etag,
          action: "return",
          rationale: "Precisa la evidencia de tu participación.",
        },
      },
    );
    expect(r.status()).toBe(200);
    await page
      .getByRole("button", { name: "Actualizar mi información" })
      .click();
    await expect(page.getByText(/Observación de tu supervisor/)).toBeVisible();
    const card = page
      .locator(".academic-practice")
      .filter({ hasText: "Práctica personal para revisión" });
    await card.getByText("Corregir y volver a enviar", { exact: true }).click();
    await card
      .getByLabel("Qué corregiste")
      .fill("Precisé la referencia de evidencia.");
    await card.getByRole("button", { name: "Enviar corrección" }).click();
    await expect(card.getByText("Por revisar", { exact: true })).toBeVisible();
    const fresh = await (
      await page.request.get("/api/v1/academic/me/practices/")
    ).json();
    const updated = fresh.results.find((r: any) => r.id === row.id);
    r = await staffContext.request.post(
      a.base + `/api/v1/academic/practices/${row.id}/review/`,
      {
        headers: a.headers,
        data: {
          version: updated.etag,
          action: "validate",
          rationale: "Evidencia revisada y participación confirmada.",
        },
      },
    );
    expect(r.status()).toBe(200);
    await page
      .getByRole("button", { name: "Actualizar mi información" })
      .click();
    await page.getByRole("button", { name: "Mi avance", exact: true }).click();
    await expect(page.getByText("2 h 15 min", { exact: true })).toBeVisible();
    await page
      .getByRole("link", { name: /Informe individual, versión/ })
      .click();
    await expect(
      page.getByText("Informe consolidado", { exact: true }),
    ).toHaveCount(0);
    await page.getByRole("link", { name: "← Volver a mis informes" }).click();
    await expect(
      page.getByRole("heading", { name: "Mi avance", exact: true }),
    ).toBeVisible();
    const directionContext = await browser.newContext();
    try {
      const d = await staff(directionContext, "e2e_dental_director");
      const meta = await (
        await page.request.get("/api/v1/academic/me/")
      ).json();
      const p = meta.placements.find((p: any) => p.id === row.placement);
      const rub = await directionContext.request.post(
        d.base + "/api/v1/academic/rubrics/",
        {
          headers: d.headers,
          data: {
            cycle: p.cycle,
            service: p.service,
            program: "",
            code: "COM-ALUMNO",
            version: 0,
            title: "Comunicación académica",
            criterion: "Describe claramente la actividad realizada.",
            levels: [
              {
                label: "En desarrollo",
                description: "Necesita precisar su participación.",
              },
              {
                label: "Logrado",
                description: "Comunica su actividad con evidencia.",
              },
            ],
            required_level: 2,
            required: true,
            rationale: "Criterios sintéticos para revisión personal.",
          },
        },
      );
      expect(rub.status()).toBe(201);
      const rubric = await rub.json();
      const latest = await (
        await page.request.get("/api/v1/academic/me/practices/")
      ).json();
      const practice = latest.results.find((r: any) => r.id === row.id);
      const evaluation = await staffContext.request.post(
        a.base + `/api/v1/academic/placements/${row.placement}/evaluations/`,
        {
          headers: a.headers,
          data: {
            rubric: rubric.id,
            version: 0,
            score: 2,
            rationale: "Participación clara y evidencia revisada.",
            evidence: [{ practice: row.id, version: practice.etag }],
          },
        },
      );
      expect(evaluation.status()).toBe(201);
    } finally {
      await directionContext.close();
    }
    await page.reload();
    await page
      .getByRole("button", { name: "Mis evaluaciones", exact: true })
      .click();
    await expect(
      page.getByText("Comunicación académica", { exact: true }),
    ).toBeVisible();
    await expect(
      page.getByText("Nivel alcanzado", { exact: true }),
    ).toBeVisible();
    await expect(
      page.getByText(/Participación clara y evidencia revisada/),
    ).toBeVisible();
    await page.screenshot({
      path: "../docs/capturas/alumno-odontologia-0.44.0.png",
      fullPage: true,
    });
  } finally {
    await staffContext.close();
  }
});
test("alumno: doble perfil conserva espacio laboral autorizado", async ({
  page,
}) => {
  await login(page, "e2e_student_dual");
  await page
    .getByRole("link", { name: "Ir a mi espacio de colaborador" })
    .click();
  await expect(
    page.getByRole("heading", { name: "Mis pendientes", exact: true }),
  ).toBeVisible();
  await page
    .getByRole("link", { name: "Mi espacio de alumno", exact: true })
    .click();
  await expect(
    page.getByRole("navigation", { name: "Mi formación" }),
  ).toBeVisible();
});
