const {chromium}=require('../../frontend/node_modules/playwright');
const fs=require('fs'),path=require('path');
(async()=>{
 const folder=path.resolve(process.argv[2]);if(!folder.startsWith(path.resolve(__dirname,'runtime/releases')+path.sep))throw Error('Invalid folder');
 let password='';for await(const x of process.stdin)password+=x;password=password.trim();
 const browser=await chromium.launch({headless:true});
 try{
  const page=await browser.newPage();page.setDefaultTimeout(20000);
  await page.goto('https://plansaludmodelo.online/personal');
  await page.getByLabel('Usuario',{exact:true}).fill('ltun@modelo.edu.mx');
  await page.getByLabel('Contraseña',{exact:true}).fill(password);
  const login=page.waitForResponse(r=>r.url().endsWith('/api/v1/session/')&&r.request().method()==='POST');
  await page.getByRole('button',{name:'Ingresar',exact:true}).click();if(!(await login).ok())throw Error('Existing credential not accepted; do not reset');
  const feed=page.waitForResponse(r=>r.url().includes('/api/v1/staff/calendar/?'));
  await page.getByRole('link',{name:'Atención y agenda',exact:true}).click();
  await page.getByRole('heading',{name:'Tiempo para cuidar'}).waitFor();
  const response=await feed;if(!response.ok())throw Error('Calendar API failed');const data=await response.json();
  if(data.services.length!==1||data.services[0].id!==3||!data.services[0].can_operate)throw Error('Unexpected scheduler scope');
  await page.getByLabel('Vista de calendario').selectOption('dayGridMonth');
  await page.getByRole('button',{name:'＋ Agendar cita',exact:true}).click();
  const panel=page.getByRole('complementary',{name:'Detalle y operación de agenda'});
  await panel.getByRole('heading',{name:'Nueva cita'}).waitFor();
  await panel.getByRole('combobox',{name:'Servicio',exact:true}).selectOption('3');
  await panel.getByRole('button',{name:'Registrar persona sin cuenta'}).waitFor();
  await panel.getByRole('button',{name:'Cerrar panel ×'}).click();
  // No person, request, resource, schedule or appointment is created or modified.
  await page.screenshot({path:path.join(folder,'calendar-https.png'),fullPage:true});
  await page.goto('https://plansaludmodelo.online/personal');await page.getByRole('button',{name:/Cerrar sesión/}).click();
  const result={login:true,calendar:true,new_booking_form:true,scope_service:3,resources:data.resources.length,resources_with_hours:data.resources.filter(r=>r.configured).length,operational_records_modified:0};
  fs.writeFileSync(path.join(folder,'calendar-https.json'),JSON.stringify(result,null,2),{mode:0o600});console.log(JSON.stringify(result));
 }finally{await browser.close();}
})().catch(e=>{console.error(e.message);process.exit(1)});
