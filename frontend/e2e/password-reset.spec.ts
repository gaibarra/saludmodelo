import { execFile } from "node:child_process";
import { readdir, readFile } from "node:fs/promises";
import { resolve } from "node:path";
import { promisify } from "node:util";
import { expect, test } from "@playwright/test";

const run = promisify(execFile);

test("portal muestra el enlace de recuperación mientras el envío está desactivado", async ({ page }) => {
  test.skip(
    process.env.PATIENT_PORTAL_ENABLED !== "1" || process.env.E2E_PASSWORD_RESET === "1",
    "Requiere el portal activo y el envío de recuperación desactivado",
  );
  await page.goto("/portal/cuenta?modo=ingresar");
  await expect(page.getByRole("heading", { name: "Ingresar a mi cuenta" })).toBeVisible();
  await page.getByRole("link", { name: "¿Olvidaste tu contraseña?" }).click();
  await expect(page.getByText("La recuperación de contraseña todavía no está disponible.")).toBeVisible();
  await expect(page.getByRole("button", { name: "Enviar enlace" })).toHaveCount(0);
  await page.getByRole("link", { name: "Ingresar a mi cuenta" }).click();
  await expect(page.getByRole("heading", { name: "Ingresar a mi cuenta" })).toBeVisible();
});

for (const device of ["escritorio", "móvil"] as const) {
  test(`portal recupera la contraseña por correo y cierra las sesiones anteriores en ${device}`, async ({
    page,
    browser,
  }) => {
    test.skip(
      process.env.E2E_PASSWORD_RESET !== "1",
      "Requiere buzón sintético aislado",
    );
    const mobileViewport = device === "móvil";
    const email = mobileViewport
      ? "recuperacion-movil@example.invalid"
      : "recuperacion-escritorio@example.invalid";
    const oldPassword = process.env.E2E_PASSWORD!;
    const newPassword = oldPassword + "-nueva";
    await page.goto("/portal/cuenta");
    await page.getByLabel("Apellidos", { exact: true }).fill("Ensayo");
    await page.getByLabel("Nombre", { exact: true }).fill("Recuperación");
    await page.getByLabel("Correo electrónico", { exact: true }).fill(email);
    await page
      .getByLabel("Teléfono de contacto", { exact: true })
      .fill("9990000000");
    await page.getByLabel("Contraseña", { exact: true }).fill(oldPassword);
    await page
      .getByRole("button", { name: "Crear cuenta", exact: true })
      .click();
    await expect(
      page.getByRole("button", { name: "Mis solicitudes y citas" }),
    ).toBeVisible();

    const context = await browser.newContext({
      viewport: mobileViewport
        ? { width: 390, height: 844 }
        : { width: 1280, height: 900 },
      hasTouch: mobileViewport,
    });
    try {
      const mobile = await context.newPage();
      await mobile.goto("/portal/cuenta?modo=ingresar");
      await mobile
        .getByRole("link", { name: "¿Olvidaste tu contraseña?" })
        .click();
      await expect(
        mobile.getByRole("heading", { name: "Recuperar contraseña" }),
      ).toBeVisible();
      await mobile
        .getByLabel("Correo electrónico", { exact: true })
        .fill(email.toUpperCase());
      await mobile.getByRole("button", { name: "Enviar enlace" }).click();
      await expect(mobile.getByRole("status")).toHaveText(
        "Si el correo corresponde a una cuenta, recibirás un enlace para restablecer tu contraseña.",
      );

      const root = resolve("..");
      await run(
        resolve(root, "backend/.venv/bin/python"),
        ["backend/manage.py", "process_patient_password_mail"],
        { cwd: root },
      );
      const outbox = resolve(process.env.E2E_WORKDIR!, "outbox");
      const messages = await Promise.all(
        (await readdir(outbox)).map((name) =>
          readFile(resolve(outbox, name), "utf8"),
        ),
      );
      const link = messages
        .filter((message) => message.includes(`To: ${email}`))
        .join("\n")
        .match(
          /https:\/\/portal-reset\.example\.invalid\/portal\/cuenta\/recuperar#[^\s]+/,
        )?.[0];
      expect(link).toBeTruthy();
      const { pathname, hash } = new URL(link!);
      const response = await mobile.request.get(pathname);
      expect(response.headers()["cache-control"]).toMatch(/no-cache|no-store/);
      await mobile.goto(pathname + hash);
      await expect(
        mobile.getByRole("heading", { name: "Elige una contraseña nueva" }),
      ).toBeVisible();
      expect(new URL(mobile.url()).hash).toBe("");
      await mobile
        .getByLabel("Nueva contraseña", { exact: true })
        .fill(newPassword);
      await mobile.getByLabel("Confirma la nueva contraseña").fill(newPassword);
      await mobile
        .getByRole("button", { name: "Guardar nueva contraseña" })
        .click();
      await expect(mobile.getByRole("status")).toHaveText(
        "Contraseña actualizada. Ya puedes iniciar sesión.",
      );
      const previous = await page.request.get("/api/v1/public/session/");
      expect((await previous.json()).authenticated).toBe(false);

      await mobile.goto(pathname + hash);
      await mobile
        .getByLabel("Nueva contraseña", { exact: true })
        .fill(newPassword);
      await mobile.getByLabel("Confirma la nueva contraseña").fill(newPassword);
      await mobile
        .getByRole("button", { name: "Guardar nueva contraseña" })
        .click();
      await expect(mobile.getByRole("main").getByRole("alert")).toHaveText(
        "El enlace ya no es válido. Solicita uno nuevo.",
      );
      await expect(
        mobile.getByRole("button", { name: "Enviar enlace" }),
      ).toBeVisible();
      await expect(
        mobile.getByRole("link", { name: "Contacta a soporte" }),
      ).toBeVisible();
      expect(
        await mobile.evaluate(() => document.documentElement.scrollWidth),
      ).toBeLessThanOrEqual(mobile.viewportSize()!.width);

      await mobile.getByRole("link", { name: "Ingresar a mi cuenta" }).click();
      await expect(
        mobile.getByRole("heading", { name: "Ingresar a mi cuenta" }),
      ).toBeVisible();
      await mobile
        .getByLabel("Correo electrónico", { exact: true })
        .fill(email);
      await mobile.getByLabel("Contraseña", { exact: true }).fill(oldPassword);
      await mobile
        .getByRole("button", { name: "Ingresar", exact: true })
        .click();
      await expect(mobile.getByRole("main").getByRole("alert")).toHaveText(
        "Correo o contraseña incorrectos.",
      );
      await mobile.getByLabel("Contraseña", { exact: true }).fill(newPassword);
      await mobile
        .getByRole("button", { name: "Ingresar", exact: true })
        .click();
      await expect(
        mobile.getByRole("button", { name: "Mis solicitudes y citas" }),
      ).toBeVisible();
    } finally {
      await context.close();
    }
  });
}
