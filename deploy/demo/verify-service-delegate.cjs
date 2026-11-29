const {chromium}=require('../../frontend/node_modules/playwright');
const fs=require('fs'),path=require('path');
(async()=>{
 const folder=path.resolve(process.argv[2]);if(!folder.startsWith(path.resolve(__dirname,'runtime/releases')+path.sep))throw Error('Invalid folder');
 let password='';for await(const x of process.stdin)password+=x;password=password.trim();
 const browser=await chromium.launch({headless:true});
 try{
 const page=await browser.newPage();page.setDefaultTimeout(20000);
 await page.goto('https://plansaludmodelo.online/personal');
 await page.getByLabel('Usuario',{exact:true}).fill('gladys.marrufo@gmail.com');
 await page.getByLabel('Contraseña',{exact:true}).fill(password);
 const login=page.waitForResponse(r=>r.url().endsWith('/api/v1/session/')&&r.request().method()==='POST');
 await page.getByRole('button',{name:'Ingresar',exact:true}).click();if(!(await login).ok())throw Error('Existing credential not accepted; do not reset');
 await page.getByRole('link',{name:'Administración y cuestionarios',exact:true}).click();
 await page.getByRole('button',{name:'Usuarios y nombramientos',exact:true}).click();
 await page.getByRole('heading',{name:'Aprobar nombramiento',exact:true}).waitFor();
 const data=await (await page.request.get('https://plansaludmodelo.online/api/v1/administration/setup/')).json();
 if(data.services.length!==1||data.services[0].id!==3||data.institutions.length)throw Error('Scope expanded');
 if(!data.users.some(u=>u.username==='ltun@modelo.edu.mx'))throw Error('School colleague unavailable');
 await page.getByLabel('Persona',{exact:true}).selectOption('101');
 await page.getByLabel('Servicio del nombramiento',{exact:true}).selectOption('3');
 // No submit: the existing assignment remains unchanged.
 await page.screenshot({path:path.join(folder,'delegate-form.png'),fullPage:true});
 const grants=await (await page.request.get('https://plansaludmodelo.online/api/v1/administration/assignments/')).json();
 if(grants.results.some(g=>g.service!==3))throw Error('Foreign appointments exposed');
 await page.goto('https://plansaludmodelo.online/personal');await page.getByRole('button',{name:/Cerrar sesión/}).click();
 const result={login:true,assignment_form:true,people_selectable:true,only_service:3,no_institutional_authority:true,operational_records_modified:0};
 fs.writeFileSync(path.join(folder,'delegate-https.json'),JSON.stringify(result,null,2),{mode:0o600});console.log(JSON.stringify(result));
 }finally{await browser.close();}
})().catch(e=>{console.error(e.message);process.exit(1)});
