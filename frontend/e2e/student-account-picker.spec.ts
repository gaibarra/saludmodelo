import { test, expect } from "@playwright/test";
test("cuenta del alumno: búsqueda integrada orden selección y registro real", async ({
  page,
}) => {
  test.skip(
    process.env.E2E_ACCOUNT_PICKER !== "1",
    "Isolated account fixture required",
  );
  page.setDefaultTimeout(15000);
  await page.goto("/personal");
  await page.getByLabel("Usuario", { exact: true }).fill("e2e_school_admin");
  await page
    .getByLabel("Contraseña", { exact: true })
    .fill(process.env.E2E_PASSWORD!);
  await page.getByRole("button", { name: "Ingresar", exact: true }).click();
  await expect(
    page.getByRole("link", { name: "Cambiar contraseña", exact: true }),
  ).toBeVisible();
  await page.goto("/academico");
  await page
    .getByRole("button", { name: "Configurar núcleo académico" })
    .click();
  const school = page.getByRole("combobox", {
    name: "Escuela para configurar",
  });
  await school.selectOption({ label: "Escuela de Odontología de prueba" });
  const form = page.locator("form").filter({
    has: page.getByRole("heading", { name: "Registrar alumno", exact: true }),
  });
  const picker = form.getByRole("combobox", {
    name: "Cuenta del alumno",
    exact: true,
  });
  await picker.focus();
  const list = page.getByRole("listbox", { name: "Cuentas disponibles" });
  const options = await list.getByRole("option").allTextContents();
  expect(options).toEqual(
    [...options].sort((a, b) =>
      a.localeCompare(b, "es", { sensitivity: "base" }),
    ),
  );
  expect(options).not.toContain("Alumno dental prueba");
  expect(options).not.toContain("Barrera Salud Beatriz");
  await picker.fill("maria alvarez");
  await expect(list.getByRole("option")).toHaveCount(1);
  await expect(list).toContainText("Álvarez López Ána María");
  await form.getByLabel("Matrícula", { exact: true }).fill("DENT-001");
  await form
    .getByLabel("Programa académico", { exact: true })
    .fill("Odontología");
  await form
    .getByRole("button", { name: "Registrar alumno", exact: true })
    .click();
  expect(
    await picker.evaluate((el: HTMLInputElement) => el.checkValidity()),
  ).toBe(false);
  await expect(picker).toHaveValue("maria alvarez");
  await picker.press("ArrowDown");
  await picker.press("Enter");
  await expect(picker).toHaveValue("Álvarez López Ána María");
  expect(await form.locator('input[name="user"]').inputValue()).not.toBe("");
  await expect(form.getByLabel("Correo", { exact: true })).toBeEditable();
  await form
    .getByLabel("Correo", { exact: true })
    .fill("picker@example.invalid");
  await form.getByLabel("Móvil", { exact: true }).fill("9991234567");
  const rejected = page.waitForResponse(
    (r) =>
      r.url().endsWith("/academic/students/") &&
      r.request().method() === "POST",
  );
  await form
    .getByRole("button", { name: "Registrar alumno", exact: true })
    .click();
  expect((await rejected).status()).toBe(400);
  await expect(
    page.getByRole("alert").filter({ hasText: "matrícula" }),
  ).toBeVisible();
  await expect(form.getByLabel("Matrícula", { exact: true })).toHaveValue(
    "DENT-001",
  );
  await expect(
    form.getByLabel("Programa académico", { exact: true }),
  ).toHaveValue("Odontología");
  await expect(picker).toHaveValue("Álvarez López Ána María");
  await picker.fill("zzznocuenta");
  expect(await form.locator('input[name="user"]').inputValue()).toBe("");
  await expect(
    page.getByRole("status").filter({ hasText: "No se encontraron cuentas" }),
  ).toBeVisible();
  await picker.press("Escape");
  await expect(list).toHaveCount(0);
  await picker.fill("perez");
  await list.getByRole("option", { name: "Zapata Pérez Zoé" }).click();
  await expect(picker).toHaveValue("Zapata Pérez Zoé");
  await school.selectOption({ label: "Escuela de Salud de prueba" });
  await expect(picker).toHaveValue("");
  expect(await form.locator('input[name="user"]').inputValue()).toBe("");
  await picker.focus();
  await expect(list).toContainText("Barrera Salud Beatriz");
  await expect(list).not.toContainText("Zapata Pérez");
  await school.selectOption({ label: "Escuela de Odontología de prueba" });
  await picker.fill("ana alvarez");
  await picker.press("ArrowDown");
  await picker.press("ArrowUp");
  await picker.press("Enter");
  await form.getByLabel("Matrícula", { exact: true }).fill("PICKER-NEW");
  await expect(form.getByLabel("Correo", { exact: true })).toBeEditable();
  await form
    .getByLabel("Correo", { exact: true })
    .fill("picker@example.invalid");
  await form.getByLabel("Móvil", { exact: true }).fill("9991234567");
  const saved = page.waitForResponse(
    (r) =>
      r.url().endsWith("/academic/students/") &&
      r.request().method() === "POST",
  );
  await form
    .getByRole("button", { name: "Registrar alumno", exact: true })
    .click();
  expect((await saved).status()).toBe(201);
  await expect(
    page.getByRole("status").filter({ hasText: "Registro académico guardado" }),
  ).toBeVisible();
  await expect(picker).toHaveValue("");
  await picker.focus();
  await expect(list).not.toContainText("Álvarez López");
  await page.reload();
  await page
    .getByRole("button", { name: "Configurar núcleo académico" })
    .click();
  await school.selectOption({ label: "Escuela de Odontología de prueba" });
  await picker.focus();
  await expect(list).not.toContainText("Álvarez López");
  await form.screenshot({
    path: "../docs/capturas/selector-cuenta-alumno-0.42.0.png",
  });
  await page.setViewportSize({ width: 390, height: 844 });
  await picker.fill("zapata");
  await expect(list.getByRole("option")).toHaveCount(1);
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
});
