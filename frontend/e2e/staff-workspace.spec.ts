import {test,expect,Page} from '@playwright/test';
async function login(page:Page,username:string){
 await page.goto('/personal');await page.getByLabel('Usuario',{exact:true}).fill(username);await page.getByLabel('Contraseña',{exact:true}).fill(process.env.E2E_PASSWORD!);await page.getByRole('button',{name:'Ingresar',exact:true}).click();
}
test('espacio laboral: pendientes, enlace directo, respuesta y menú de agenda',async({page})=>{
 test.skip(process.env.E2E_STAFF_WORKSPACE!=='1');
 await login(page,'e2e_agenda_salud');
 await expect(page.getByRole('heading',{name:'Mis pendientes',exact:true})).toBeVisible();
 await expect(page.getByText('Ingresa con tu usuario y contraseña.',{exact:true})).toHaveCount(0);
 const nav=page.getByRole('navigation',{name:'Navegación de trabajo'});
 await expect(nav.getByRole('link')).toHaveCount(3);
 await expect(nav.getByRole('link',{name:'Caja',exact:true})).toHaveCount(0);
 await page.screenshot({path:'test-results/staff-home.png',fullPage:true});
 await page.getByRole('link',{name:'Revisar solicitud',exact:true}).click();
 await expect(page).toHaveURL(/\/solicitudes-servicio\?request=[\da-f-]{36}$/);
 const card=page.locator('.portal-request');await expect(card).toHaveCount(1);
 await page.reload();
 await expect(card).toHaveCount(1);
 await card.getByRole('combobox',{name:/Acción/}).selectOption('request_information');
 await card.getByLabel('Motivo o mensaje').fill('Indique disponibilidad para la consulta.');
 await card.getByRole('button',{name:'Pedir información',exact:true}).click();
 await expect(card.getByText('Información pendiente',{exact:true})).toBeVisible();
 await page.getByRole('link',{name:'Mis pendientes',exact:true}).click();
 await expect(page.getByRole('button',{name:'Por atender (0)',exact:true})).toBeVisible();
 await page.getByRole('button',{name:'En espera del usuario (1)',exact:true}).click();
 await expect(page.getByRole('heading',{name:'En espera de información del usuario',exact:true})).toBeVisible();
 await page.setViewportSize({width:390,height:844});expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBeTruthy();
 await page.goto('/caja');await expect(page).toHaveURL(/\/personal\?seccion=pendientes/);
 await expect(page.getByRole('heading',{name:'Mis pendientes',exact:true})).toBeVisible();
});
test('espacio laboral: sin funciones y errores no se presentan como vacío',async({page})=>{
 test.skip(process.env.E2E_STAFF_WORKSPACE!=='1');await login(page,'e2e_work_none');
 await expect(page.getByText('Aún no tienes funciones asignadas.',{exact:true})).toBeVisible();
 await expect(page.getByRole('navigation',{name:'Navegación de trabajo'}).getByRole('link')).toHaveCount(2);
 await page.goto('/solicitudes-servicio?request=00000000-0000-4000-8000-000000000001');
 await expect(page).toHaveURL(/\/personal\?seccion=pendientes/);
 await expect(page.getByText('Aún no tienes funciones asignadas.',{exact:true})).toBeVisible();
 await page.route('**/api/v1/staff/workspace/?group=*',route=>route.abort());
 await page.reload();await expect(page.getByText('No pudimos cargar tus pendientes. Intenta de nuevo.',{exact:true})).toBeVisible();
 await expect(page.getByText('No tienes pendientes en este grupo.',{exact:true})).toHaveCount(0);
 await page.unroute('**/api/v1/staff/workspace/?group=*');await page.getByRole('button',{name:'Reintentar',exact:true}).click();
 await expect(page.getByText('Aún no tienes funciones asignadas.',{exact:true})).toBeVisible();
});
test('espacio laboral: dirección conserva panel y pendientes personales separados',async({page})=>{
 test.skip(process.env.E2E_STAFF_WORKSPACE!=='1');await login(page,'e2e_agenda_direction');
 await expect(page.getByRole('heading',{name:'Panel académico',exact:true})).toBeVisible();
 await page.getByRole('button',{name:'Mis pendientes personales',exact:true}).click();
 await expect(page.getByRole('heading',{name:'Mis pendientes',exact:true})).toBeVisible();
 await expect(page.getByRole('button',{name:'Por atender (0)',exact:true})).toBeVisible();
 await expect(page.getByRole('link',{name:'Atención y agenda · Consulta',exact:true})).toBeVisible();
});
