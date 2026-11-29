import { test, expect } from "@playwright/test";
test("Salud programas: captura de otro espacio externo", async ({ page }) => {
  await page.goto("/personal");
  await page.getByLabel("Usuario", { exact: true }).fill("e2e_health_director");
  await page
    .getByLabel("Contraseña", { exact: true })
    .fill(process.env.E2E_PASSWORD!);
  await page.getByRole("button", { name: "Ingresar", exact: true }).click();
  await expect(
    page.getByRole("button", { name: /Cerrar sesión/ }),
  ).toBeVisible();
  await page.goto("/escuelas");
  const form = page
    .locator("form")
    .filter({
      has: page.getByRole("heading", {
        name: "Registrar servicio, programa o espacio de práctica",
        exact: true,
      }),
    });
  await form.getByLabel("Tipo de actividad").selectOption("academic");
  await expect(
    form.getByText(/Laboratorio de Ciencias del Deporte/),
  ).toBeVisible();
  await form.getByLabel("Incorporar otro espacio externo").check();
  await form
    .getByLabel("Nombre del servicio o programa")
    .fill("Práctica externa de ensayo");
  await form
    .getByLabel("Nombre del espacio externo")
    .fill("Institución de ensayo de navegador");
  await form
    .getByRole("button", { name: "Registrar programa o práctica", exact: true })
    .click();
  await expect(
    page.getByText("Cambio guardado en la escuela seleccionada."),
  ).toBeVisible();
  await expect(
    page
      .getByRole("listitem")
      .filter({ hasText: "Práctica externa de ensayo" }),
  ).toContainText("Académico");
  await page.setViewportSize({ width: 390, height: 844 });
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
});
