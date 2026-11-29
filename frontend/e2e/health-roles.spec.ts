import { test, expect, Page } from '@playwright/test';
async function login(page: Page, name: string) {
  await page.goto('/personal');
  await page.getByLabel('Usuario', {exact:true}).fill(name);
  await page.getByLabel('Contraseña', {exact:true}).fill(process.env.E2E_PASSWORD!);
  await page.getByRole('button',{name:'Ingresar',exact:true}).click();
  await expect(page.getByRole('button',{name:/Cerrar sesión/})).toBeVisible();
}
test.beforeEach(() => test.skip(process.env.E2E_HEALTH_ROLES !== '1', 'Isolated fixture required'));
test('Salud roles: Coordinador organiza únicamente su ámbito', async ({page}) => {
  await login(page,'e2e_health_coordinator');
  await page.getByRole('link',{name:'Alumnos y prácticas',exact:true}).click();
  await page.getByRole('button',{name:'Configurar núcleo académico',exact:true}).click();
  await expect(page.getByRole('heading',{name:'Nuevo ciclo',exact:true})).toHaveCount(0);
  await expect(page.getByRole('heading',{name:'Registrar alumno',exact:true})).toHaveCount(0);
  const form=page.locator('form').filter({has:page.getByRole('heading',{name:'Asignar rotación y asesor',exact:true})});
  await form.getByLabel('Alumno',{exact:true}).selectOption({label:'ENSAYO-trainee · Ensayo trainee'});
  await form.getByLabel('Ciclo de la rotación',{exact:true}).selectOption({index:1});
  await form.getByLabel('Servicio de la rotación',{exact:true}).selectOption({index:1});
  await form.getByLabel('Asesor',{exact:true}).selectOption({index:1});
  await form.getByLabel('Grupo',{exact:true}).fill('G2');
  const day=new Date().toISOString().slice(0,10);
  await form.getByLabel('Inicio de rotación').fill(day);
  await form.getByLabel('Fin de rotación').fill(day);
  await form.getByRole('button',{name:'Asignar rotación',exact:true}).click();
  await expect(page.getByText('Registro académico guardado.')).toBeVisible();
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
});
test('Salud roles: Asesor encuentra revisión y Pasante su espacio propio',async ({page,browser})=>{
  await login(page,'e2e_health_advisor');
  await expect(page.getByText('Práctica por revisar',{exact:true})).toBeVisible();
  await expect(page.getByRole('link',{name:'Caja',exact:true})).toHaveCount(0);
  const ctx=await browser.newContext();const student=await ctx.newPage();
  await login(student,'e2e_health_intern');
  await expect(student.getByRole('heading',{name:'Mi espacio de alumno',exact:true})).toBeVisible();
  await expect(student.getByText(/Pasante/).first()).toBeVisible();
  await ctx.close();
});
