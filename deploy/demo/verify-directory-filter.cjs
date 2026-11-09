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
 await box.getByRole('button',{name:'Consultar tabla de registros',exact:true}).waitFor();
 if(await box.locator('table').count())throw Error('Table initially open');
 const response=page.waitForResponse(r=>r.url().includes('/accounts/?'));await box.getByRole('button',{name:'Consultar tabla de registros',exact:true}).click();
 const initial=await (await response).json();const programs=initial.programs;if(!programs.length)throw Error('No program choices');
 const pick=programs[0];const filtered=page.waitForResponse(r=>r.url().includes('/accounts/?')&&new URL(r.url()).searchParams.get('program')===pick);
 await box.getByLabel('Programa académico',{exact:true}).selectOption(pick);const result=await (await filtered).json();
 if(!result.count||result.results.some(u=>u.program!==pick)||result.count>initial.count)throw Error('Filter mismatch');
 await box.getByRole('status').filter({hasText:`${result.count} cuentas encontradas`}).waitFor();
 const cleared=page.waitForResponse(r=>r.url().includes('/accounts/?')&&new URL(r.url()).searchParams.get('program')==='');await box.getByRole('button',{name:'Limpiar búsqueda',exact:true}).click();
 if((await (await cleared).json()).count!==initial.count)throw Error('Clear mismatch');
 await box.screenshot({path:path.join(folder,role+'-directory.png')});
 await page.setViewportSize({width:390,height:844});if(!await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))throw Error('Mobile overflow');
 await page.reload();await page.getByRole('button',{name:'Consultar tabla de registros',exact:true}).waitFor();if(await page.getByRole('region',{name:'Cuentas registradas'}).locator('table').count())throw Error('Table open after reload');
 await page.goto('https://plansaludmodelo.online/personal');await page.getByRole('button',{name:/Cerrar sesión/}).click();if(errors.length)throw Error(errors.join(';'));
 checks.push({school:role,initially_closed:true,filter:true,clear:true,mobile:true,closed_after_reload:true,accounts:initial.count,programs});await context.close();
 }fs.writeFileSync(path.join(folder,'directory-https-verification.json'),JSON.stringify({checks,records_modified:0},null,2),{mode:0o600});console.log(JSON.stringify(checks));}finally{await browser.close();}
})().catch(e=>{console.error(e.message);process.exit(1)});
