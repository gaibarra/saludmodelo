import { expect, test, type Page } from "@playwright/test";

test("consultas: el color cambia al responder y resolver", async ({ page, browser }) => {
  test.skip(process.env.E2E_CONSULTATION_COLORS !== "1", "Requiere una consulta sintética");
  async function openConsultation(target: Page, username: string) {
    await target.goto("/personal");
    await target.getByLabel("Usuario", { exact: true }).fill(username);
    await target.getByLabel("Contraseña", { exact: true }).fill(process.env.E2E_PASSWORD!);
    await target.getByRole("button", { name: "Ingresar", exact: true }).click();
    await expect(target.getByRole("link", { name: "Cambiar contraseña", exact: true })).toBeVisible();
    await target.goto("/consultas");
    await target.getByRole("button", { name: "Abrir consultas" }).click();
    return target.getByRole("article", {
      name: "Consulta: Consulta sintética sobre la reserva de un recurso",
    });
  }

  const author = await openConsultation(page, "e2e_matrix_author");
  await expect(author.getByText("Pendiente de respuesta", { exact: true }))
    .toHaveCSS("background-color", "rgb(255, 244, 206)");

  const reviewerContext = await browser.newContext();
  try {
    const reviewer = await openConsultation(await reviewerContext.newPage(), "e2e_matrix_reviewer");
    await reviewer.getByLabel("Mensaje de seguimiento").fill("Respuesta del ensayo.");
    await reviewer.getByRole("button", { name: "Enviar seguimiento" }).click();
    await expect(reviewer.getByText("Respondida", { exact: true }))
      .toHaveCSS("background-color", "rgb(219, 234, 254)");
  } finally {
    await reviewerContext.close();
  }

  await page.getByRole("button", { name: "Actualizar consultas" }).click();
  await author.getByLabel("Cómo quedó resuelta la duda").fill("Resolución del ensayo.");
  await author.getByRole("button", { name: "Marcar duda resuelta" }).click();
  await page.setViewportSize({ width: 390, height: 844 });
  const resolved = author.getByText("Resuelta", { exact: true });
  await expect(resolved).toBeVisible();
  await expect(resolved).toHaveCSS("background-color", "rgb(220, 252, 231)");
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
});
