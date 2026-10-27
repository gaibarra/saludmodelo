import { test, expect, Page } from "@playwright/test";
async function register(page: Page, email: string) {
  page.setDefaultTimeout(15000);
  await page.goto("/portal/cuenta");
  await page.getByLabel("Apellidos", { exact: true }).fill("Pérez López");
  await page
    .getByLabel("Nombre", { exact: true })
    .fill("Usuario del ensayo aislado");
  await page.getByLabel("Correo electrónico").fill(email);
  await page.getByLabel("Teléfono de contacto").fill("9991234567");
  await page
    .getByLabel("Contraseña", { exact: true })
    .fill(process.env.E2E_PASSWORD!);
  await page.getByRole("button", { name: "Crear cuenta", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "Mis solicitudes y citas" }),
  ).toBeVisible();
}
async function chooseBoth(page: Page) {
  await page
    .getByRole("button", { name: "Solicitar servicios", exact: true })
    .click();
  for (const slug of ["odontologia", "psicologia"]) {
    await page
      .getByLabel("Servicio de ensayo " + slug, { exact: true })
      .check();
    const fields = page.getByRole("group", {
      name: "2. Preferencias · Servicio de ensayo " + slug,
    });
    await fields
      .getByLabel("Motivo general, sin historia clínica")
      .fill("Orientación " + slug);
    await fields.getByLabel("Disponibilidad preferida").fill("Tardes");
  }
  await page.getByRole("button", { name: "Revisar solicitudes" }).click();
}
test("portal persistente registra, solicita en ambas escuelas y reingresa", async ({
  page,
}) => {
  test.skip(
    process.env.E2E_PORTAL_PILOT !== "1",
    "Requires isolated portal fixture",
  );
  await register(page, "portal@example.invalid");
  await chooseBoth(page);
  await page
    .getByRole("button", { name: "Enviar solicitudes", exact: true })
    .click();
  await expect(
    page.getByText("Solicitud guardada; aún no hay cita confirmada.", {
      exact: false,
    }),
  ).toHaveCount(2);
  await page
    .getByRole("button", { name: "Mis solicitudes y citas", exact: true })
    .click();
  await page
    .getByRole("button", { name: /^Solicitudes en seguimiento/ })
    .click();
  await expect(page.locator(".portal-request:visible")).toHaveCount(2);
  await page.getByRole("button", { name: "Mis datos y contraseña" }).click();
  await page.getByLabel("Teléfono de contacto").fill("999 222 3344");
  await page.getByRole("button", { name: "Guardar teléfono" }).click();
  await expect(
    page.getByText("Teléfono actualizado.", { exact: true }),
  ).toBeVisible();
  const nextPassword = "Changed!" + process.env.E2E_PASSWORD!;
  await page
    .getByLabel("Contraseña actual", { exact: true })
    .fill(process.env.E2E_PASSWORD!);
  await page.getByLabel("Nueva contraseña", { exact: true }).fill(nextPassword);
  await page
    .getByLabel("Confirmar nueva contraseña", { exact: true })
    .fill(nextPassword);
  await page.getByRole("button", { name: "Actualizar contraseña" }).click();
  await expect(page.getByText(/Contraseña actualizada/)).toBeVisible();
  await page
    .getByRole("button", { name: "Cerrar sesión", exact: true })
    .click();
  await page.getByRole("button", { name: "Ya tengo cuenta" }).click();
  await page.getByLabel("Correo electrónico").fill("portal@example.invalid");
  await page.getByLabel("Contraseña", { exact: true }).fill(nextPassword);
  await page.getByRole("button", { name: "Ingresar", exact: true }).click();
  await page
    .getByRole("button", { name: /^Solicitudes en seguimiento/ })
    .click();
  await expect(page.locator(".portal-request:visible")).toHaveCount(2);
  await page
    .getByRole("button", { name: "Ver detalle y acciones" })
    .first()
    .click();
  const card = page.locator(".portal-detail .portal-request");
  await card.getByRole("combobox", { name: /Acción/ }).selectOption("message");
  await card
    .getByLabel("Motivo o mensaje")
    .fill("Necesito aclarar el punto de recepción.");
  await card.getByRole("button", { name: "Enviar aclaración" }).click();
  await card.getByRole("combobox", { name: /Acción/ }).selectOption("withdraw");
  await card.getByLabel("Motivo o mensaje").fill("Retiro de prueba aislada");
  await card.getByRole("button", { name: "Retirar solicitud" }).click();
  await expect(card.getByText("Retirada", { exact: true })).toBeVisible();
  await page.setViewportSize({ width: 390, height: 844 });
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  await page.screenshot({
    path: "../docs/capturas/portal-cuenta-0.43.0.png",
    fullPage: true,
  });
});
test("portal selección conjunta conserva éxito y error real sin duplicar", async ({
  page,
}) => {
  test.skip(
    process.env.E2E_PORTAL_PILOT !== "1",
    "Requires isolated portal fixture",
  );
  await register(page, "partial@example.invalid");
  await chooseBoth(page);
  const session = await (
    await page.request.get("/api/v1/public/session/")
  ).json();
  const catalogue = await (
    await page.request.get("/api/v1/public/services/")
  ).json();
  const service = catalogue.real_services.find(
    (s: any) => s.name === "Servicio de ensayo odontologia",
  );
  // Real concurrent request, not a mock: the wizard must report one duplicate and one success.
  const created = await page.request.post("/api/v1/public/appointments/", {
    headers: { "X-CSRFToken": session.csrf },
    data: {
      service_id: service.id,
      reason: "Concurrente",
      availability: "Mañanas",
      client_key: crypto.randomUUID(),
    },
  });
  expect(created.status()).toBe(201);
  await page
    .getByRole("button", { name: "Enviar solicitudes", exact: true })
    .click();
  await expect(
    page.getByText("Solicitud guardada; aún no hay cita confirmada.", {
      exact: false,
    }),
  ).toHaveCount(1);
  await expect(page.getByText(/No guardada:.*solicitud abierta/)).toBeVisible();
  await page.getByRole("button", { name: "Reintentar pendientes" }).click();
  await expect(page.getByText(/No guardada:.*solicitud abierta/)).toBeVisible();
  const rows = await (
    await page.request.get("/api/v1/public/appointments/")
  ).json();
  expect(rows.results).toHaveLength(2);
});

test('portal conserva el borrador frente a cambios y recibe respuestas privadas',async({page,browser})=>{
 test.skip(process.env.E2E_PORTAL_PILOT!=='1','Requires isolated portal fixture');
 await register(page,'draft@example.invalid');
 const session=await (await page.request.get('/api/v1/public/session/')).json();
 const catalog=await (await page.request.get('/api/v1/public/services/')).json();
 const service=catalog.real_services.find((s:any)=>s.name==='Servicio de ensayo odontologia');
 const created=await page.request.post('/api/v1/public/appointments/',{headers:{'X-CSRFToken':session.csrf},data:{service_id:service.id,reason:'Orientación',availability:'Tardes',client_key:crypto.randomUUID()}});
 expect(created.status()).toBe(201);const row=await created.json();
 await page.reload();await page.getByRole('button',{name:/^Solicitudes en seguimiento/}).click();await page.getByRole('button',{name:'Ver detalle y acciones'}).click();
 const card=page.locator('.portal-detail .portal-request');await card.getByRole('combobox',{name:/Acción/}).selectOption('message');await card.getByLabel('Motivo o mensaje').fill('Borrador que debe conservarse');
 const staff=await browser.newContext();
 try{
  const url=process.env.E2E_BASE_URL!;
  const before=await (await staff.request.get(url+'/api/v1/session/')).json();
  const login=await staff.request.post(url+'/api/v1/session/',{headers:{'X-CSRFToken':before.csrf},data:{username:'e2e_agenda_odontologia',password:process.env.E2E_PASSWORD!}});expect(login.status()).toBe(200);const auth=await login.json();
  const note=await staff.request.post(url+`/api/v1/staff/appointments/${row.id}/decision/`,{headers:{'X-CSRFToken':auth.csrf},data:{action:'note',version:row.etag,client_key:crypto.randomUUID(),message:'INTERNAL_ONLY_0430'}});expect(note.status()).toBe(200);
  await page.evaluate(()=>document.dispatchEvent(new Event('visibilitychange')));
  await expect(card.getByText(/La solicitud cambió/)).toBeVisible();await expect(card.getByLabel('Motivo o mensaje')).toHaveValue('Borrador que debe conservarse');await expect(card.getByRole('button',{name:'Enviar aclaración'})).toBeDisabled();await expect(page.getByText('INTERNAL_ONLY_0430',{exact:false})).toHaveCount(0);
  await card.getByRole('button',{name:'Ya revisé los cambios'}).click();await card.getByRole('button',{name:'Enviar aclaración'}).focus();await page.keyboard.press('Enter');await expect(card.getByText('Borrador que debe conservarse',{exact:false}).first()).toBeVisible();
  const rows=await (await staff.request.get(url+'/api/v1/staff/appointments/')).json();const current=rows.results.find((r:any)=>r.id===row.id);expect(current.pending_reply).toBe(true);
  const reply=await staff.request.post(url+`/api/v1/staff/appointments/${row.id}/decision/`,{headers:{'X-CSRFToken':auth.csrf},data:{action:'reply',version:current.etag,client_key:crypto.randomUUID(),message:'Acude a recepción para orientación.'}});expect(reply.status()).toBe(200);
  await page.evaluate(()=>document.dispatchEvent(new Event('visibilitychange')));await expect(card.getByText(/Acude a recepción para orientación/).first()).toBeVisible();
 }finally{await staff.close()}
});
