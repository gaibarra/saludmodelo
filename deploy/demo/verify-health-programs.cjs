// Read-only authenticated checks. No service, program, site or account creation.
const {chromium}=require('../../frontend/node_modules/playwright');
const fs=require('fs'),path=require('path');
(async()=>{
 const folder=path.resolve(process.argv[2]);
 if(!folder.startsWith(path.resolve(__dirname,'runtime/releases')+path.sep))throw Error('Invalid release folder');
 const accounts=JSON.parse(fs.readFileSync(path.join(__dirname,'runtime/releases/0.36.1-20260930T173718Z/bootstrap.json'))).accounts;
 const browser=await chromium.launch({headless:true});const checks=[];
 try{for(const role of ['salud','odontologia']){
 const account=accounts.find(a=>a.role===role),ctx=await browser.newContext(),page=await ctx.newPage();page.setDefaultTimeout(20000);
 await page.goto('https://plansaludmodelo.online/personal');
 await page.getByLabel('Usuario',{exact:true}).fill(account.username);
 await page.getByLabel('Contraseña',{exact:true}).fill(account.password);
 const response=page.waitForResponse(r=>r.url().endsWith('/api/v1/session/')&&r.request().method()==='POST');
 await page.getByRole('button',{name:'Ingresar',exact:true}).click();if(!(await response).ok())throw Error('Login failed; credentials unchanged');
 await page.goto('https://plansaludmodelo.online/escuelas');
 if(role==='salud'){
 const form=page.locator('form').filter({has:page.getByRole('heading',{name:'Registrar servicio, programa o espacio de práctica',exact:true})});
 await form.getByLabel('Tipo de actividad').selectOption('academic');
 await form.getByText(/Laboratorio de Ciencias del Deporte/).waitFor();
 await form.getByLabel('Incorporar otro espacio externo').check();
 await form.getByLabel('Nombre del espacio externo').waitFor();
 if(await form.locator('[name=site]').count())throw Error('Both location fields displayed');
 await form.getByLabel('Incorporar otro espacio externo').uncheck();
 await form.getByLabel('Sede',{exact:true}).waitFor();
 await form.getByLabel('Tipo de actividad').selectOption('service');
 if(await form.getByLabel('Incorporar otro espacio externo').count())throw Error('External public service unexpectedly enabled');
 await form.screenshot({path:path.join(folder,'health-program-form.png')});
 }else{
 await page.getByRole('heading',{name:'Registrar servicio',exact:true}).waitFor();
 if(await page.getByLabel('Tipo de actividad').count())throw Error('Health form leaked to dentistry');
 }
 await page.setViewportSize({width:390,height:844});if(!await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))throw Error('Mobile overflow');
 await page.goto('https://plansaludmodelo.online/personal');await page.getByRole('button',{name:/Cerrar sesión/}).click();
 checks.push({school:role,form:true,mobile:true});await ctx.close();
 }
 const page=await browser.newPage();await page.goto('https://plansaludmodelo.online/portal/servicios/nutricion');
 await page.getByText(/Nutrición cuenta con dos sedes/).waitFor();
 const result={checks,nutrition_two_sites:true,operational_records_modified:0};
 fs.writeFileSync(path.join(folder,'health-programs-https.json'),JSON.stringify(result,null,2),{mode:0o600});console.log(JSON.stringify(result));
 }finally{await browser.close();}
})().catch(e=>{console.error(e.message);process.exit(1)});
