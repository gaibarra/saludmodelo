import { test, expect } from "@playwright/test";
test("perfil escolar: alta conjunta contacto tipos y conservación ante error", async ({
  page,
}) => {
  page.setDefaultTimeout(15000);
  await page.goto("/personal");
  await page.getByLabel("Usuario", { exact: true }).fill("e2e_dental_director");
  await page
    .getByLabel("Contraseña", { exact: true })
    .fill(process.env.E2E_PASSWORD!);
  await page.getByRole("button", { name: "Ingresar", exact: true }).click();
  await page
    .getByRole("link", { name: "Cambiar contraseña", exact: true })
    .waitFor();
  await page.goto("/escuelas");
  const area = page.getByRole("region", { name: "Cuentas registradas" }),
    dialog = page.getByRole("dialog");
  await area
    .getByRole("button", { name: "＋ Crear cuenta", exact: true })
    .click();
  await dialog.getByLabel("Apellidos", { exact: true }).fill("Álvarez Perfil");
  await dialog.getByLabel("Nombre", { exact: true }).fill("Ana");
  await dialog.getByLabel("Usuario", { exact: true }).fill("profile-test");
  await dialog
    .getByLabel("Tipo de cuenta", { exact: true })
    .selectOption("collaborator");
  await expect(dialog.getByLabel("Matrícula", { exact: true })).toHaveCount(0);
  await dialog
    .getByLabel("Tipo de cuenta", { exact: true })
    .selectOption("both");
  await dialog
    .getByLabel("Correo", { exact: true })
    .fill("profile@example.invalid");
  await dialog.getByLabel("Móvil", { exact: true }).fill("999 123-4567");
  await dialog.getByLabel("Matrícula", { exact: true }).fill("DENT-001");
  await dialog
    .getByLabel("Programa académico", { exact: true })
    .fill("Odontología");
  await dialog
    .getByLabel("Contraseña inicial", { exact: true })
    .fill(process.env.E2E_PASSWORD!);
  const rejected = page.waitForResponse(
    (r) => r.url().endsWith("/users/") && r.request().method() === "POST",
  );
  await dialog
    .getByRole("button", { name: "Crear cuenta", exact: true })
    .click();
  expect((await rejected).status()).toBe(400);
  await expect(dialog.getByLabel("Correo", { exact: true })).toHaveValue(
    "profile@example.invalid",
  );
  await expect(dialog.getByLabel("Matrícula", { exact: true })).toHaveValue(
    "DENT-001",
  );
  await dialog.getByLabel("Matrícula", { exact: true }).fill("PROFILE-NEW");
  const saved = page.waitForResponse(
    (r) => r.url().endsWith("/users/") && r.request().method() === "POST",
  );
  await dialog
    .getByRole("button", { name: "Crear cuenta", exact: true })
    .click();
  expect((await saved).status()).toBe(201);
  await expect(dialog).toHaveCount(0);
  await area.getByLabel("Tipo de cuenta", { exact: true }).selectOption("both");
  const row = area.getByRole("row").filter({ hasText: "profile-test" });
  await expect(row).toContainText("+529991234567");
  await row.getByRole("button", { name: "Editar", exact: true }).click();
  await expect(
    dialog.getByLabel("Tipo de cuenta").locator('option[value="collaborator"]'),
  ).toHaveAttribute("disabled", "");
  await expect(dialog).toContainText("PROFILE-NEW");
  await dialog.getByLabel("Móvil", { exact: true }).fill("+34 612-345-678");
  await dialog
    .getByLabel("Motivo del cambio")
    .fill("Contacto confirmado en prueba aislada");
  await dialog
    .getByRole("button", { name: "Guardar cambios", exact: true })
    .click();
  await expect(dialog).toContainText("+34612345678");
  await page.setViewportSize({ width: 390, height: 844 });
  expect(
    await dialog.evaluate(
      (el) => el.getBoundingClientRect().width <= innerWidth,
    ),
  ).toBe(true);
  await page.keyboard.press("Tab");
  expect(
    await dialog.evaluate((el) => el.contains(document.activeElement)),
  ).toBe(true);
  await dialog.screenshot({
    path: "../docs/capturas/cuenta-tipo-contacto-0.42.0.png",
  });
  await page.keyboard.press("Escape");
  await page.reload();
  await expect(
    area.getByRole("row").filter({ hasText: "profile-test" }),
  ).toContainText("+34612345678");
  await page.goto("/academico");
  const response = await page.request.get("/api/v1/academic/students/");
  expect(response.ok()).toBe(true);
  expect(
    (await response.json()).results.some(
      (s: any) => s.enrollment === "PROFILE-NEW",
    ),
  ).toBe(true);
});
