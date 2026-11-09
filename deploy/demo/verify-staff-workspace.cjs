// Read-only verification after specifically authorized publication. Password via stdin.
const {chromium}=require('../../frontend/node_modules/playwright');
const fs=require('fs'),path=require('path');
(async()=>{
 const folder=path.resolve(process.argv[2]||'');
 if(!folder.startsWith(path.resolve(__dirname,'runtime/releases')+path.sep))throw Error('Expected release folder');
 if(!process.env.VERIFY_STAFF_USERNAME)throw Error('Provide authorized existing account');
 let password='';for await(const chunk of process.stdin)password+=chunk;password=password.trim();
 const browser=await chromium.launch({headless:true});
 try{
 const page=await browser.newPage();page.setDefaultTimeout(20000);
 await page.goto('https://plansaludmodelo.online/personal');
 await page.getByLabel('Usuario',{exact:true}).fill(process.env.VERIFY_STAFF_USERNAME);
 await page.getByLabel('Contraseña',{exact:true}).fill(password);
 const login=page.waitForResponse(r=>r.url().endsWith('/api/v1/session/')&&r.request().method()==='POST');
 await page.getByRole('button',{name:'Ingresar',exact:true}).click();if(!(await login).ok())throw Error('Login failed; do not reset account');
 await page.getByRole('heading',{name:'Mis pendientes',exact:true}).waitFor();
 const response=await page.request.get('https://plansaludmodelo.online/api/v1/staff/workspace/');if(!response.ok())throw Error('Workspace unavailable');
 const board=await response.json();
 const nav=page.getByRole('navigation',{name:'Navegación de trabajo'});
 if(await nav.getByRole('link').count()!==board.modules.length)throw Error('Navigation mismatch');
 if(await page.getByText('Ingresa con tu usuario y contraseña.',{exact:true}).count())throw Error('Stale login notice');
 await page.screenshot({path:path.join(folder,'staff-home-desktop.png'),fullPage:true});
 await page.setViewportSize({width:390,height:844});if(!await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))throw Error('Mobile overflow');
 await page.screenshot({path:path.join(folder,'staff-home-mobile.png'),fullPage:true});
 const row=board.results.find(r=>r.kind==='appointment');
 if(row){await page.goto('https://plansaludmodelo.online'+row.href);await page.locator('.portal-request').waitFor();if(await page.locator('.portal-request').count()!==1)throw Error('Direct request did not isolate record');}
 await page.goto('https://plansaludmodelo.online/personal');await page.getByRole('button',{name:/Cerrar sesión/}).click();
 const result={workspace:true,modules:board.modules.map(m=>m.id),direct_request:!!row,mobile:true,operational_records_modified:0};
 fs.writeFileSync(path.join(folder,'staff-https-verification.json'),JSON.stringify(result,null,2)+'\n',{mode:0o600});console.log(JSON.stringify(result));
 }finally{await browser.close();}
})().catch(e=>{console.error(e.message);process.exit(1)});
