const {chromium}=require('../../frontend/node_modules/playwright');
const fs=require('fs'),path=require('path');
(async()=>{
 const folder=path.resolve(process.argv[2]);if(!folder.startsWith(path.resolve(__dirname,'runtime/releases')+path.sep))throw Error('Invalid folder');
 const accounts=JSON.parse(fs.readFileSync(path.join(__dirname,'runtime/releases/0.36.1-20260930T173718Z/bootstrap.json'))).accounts;
 const browser=await chromium.launch({headless:true});const checks=[];
 try{for(const role of ['salud','odontologia']){
 const a=accounts.find(a=>a.role===role),context=await browser.newContext(),page=await context.newPage();page.setDefaultTimeout(20000);
 const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto('https://plansaludmodelo.online/personal');await page.getByLabel('Usuario',{exact:true}).fill(a.username);await page.getByLabel('Contraseña',{exact:true}).fill(a.password);
 const login=page.waitForResponse(r=>r.url().endsWith('/api/v1/session/')&&r.request().method()==='POST');await page.getByRole('button',{name:'Ingresar',exact:true}).click();if(!(await login).ok())throw Error('Login failed');
 await page.goto('https://plansaludmodelo.online/escuelas');const box=page.getByRole('region',{name:'Cuentas registradas'});
 await box.getByRole('button',{name:'Consultar tabla de registros',exact:true}).click();
 await box.locator('table tbody tr').first().waitFor();
 if(role==='salud'){
 await box.getByLabel('Buscar por nombre, usuario o correo').fill('melymelitos@hotmail.com');
 const filtered=page.waitForResponse(r=>r.url().includes('/accounts/?')&&new URL(r.url()).searchParams.get('q')==='melymelitos@hotmail.com');
 await box.getByRole('button',{name:'Buscar',exact:true}).click();const data=await(await filtered).json();if(data.count!==1)throw Error('Target not found');
 await box.getByRole('status').filter({hasText:'1 cuentas encontradas'}).waitFor();
 }
 const response=page.waitForResponse(r=>/\/accounts\/\d+\/$/.test(new URL(r.url()).pathname));
 await box.getByRole('button',{name:'Ver',exact:true}).first().click();const detail=await(await response).json();
 const dialog=page.getByRole('dialog');await dialog.getByRole('heading',{name:'Nombramientos en esta escuela',exact:true}).waitFor();
 if(role==='salud'){
 const grant=detail.assignments.find(a=>a.id===5);if(!grant||grant.details.school_name!=='Escuela de Salud')throw Error('Expected assignment missing');
 await dialog.getByRole('heading',{name:'Responsable de atención y agenda',exact:true}).waitFor();
 await dialog.getByText('Clínica de Fisioterapia',{exact:true}).waitFor();
 }else if(!detail.assignments.length)await dialog.getByText('No tiene nombramientos registrados en esta escuela.',{exact:true}).waitFor();
 if(detail.assignments.some(a=>a.details.school_name!==(role==='salud'?'Escuela de Salud':'Escuela de Odontología')))throw Error('Cross-school assignment');
 await dialog.screenshot({path:path.join(folder,role+'-account-assignments.png')});
 await page.setViewportSize({width:390,height:844});if(!await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))throw Error('Mobile overflow');
 await dialog.getByRole('button',{name:'Cerrar detalle',exact:true}).click();
 await page.goto('https://plansaludmodelo.online/personal');await page.getByRole('button',{name:/Cerrar sesión/}).click();if(errors.length)throw Error(errors.join(';'));
 checks.push({school:role,detail:true,assignment_count:detail.assignments.length,school_scoped:true,mobile:true,logout:true});await context.close();
 }fs.writeFileSync(path.join(folder,'account-assignments-https.json'),JSON.stringify({checks,records_modified:0},null,2),{mode:0o600});console.log(JSON.stringify(checks));}finally{await browser.close();}
})().catch(e=>{console.error(e.message);process.exit(1)});
