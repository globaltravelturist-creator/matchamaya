const {chromium}=require('playwright');const assert=require('node:assert/strict');
const routes=[
['es/articulos/2026/07/matcha-in-romania-transylvanian-charm/','Un color apagado no demuestra'],
['pt-br/artigos/2026/07/matcha-in-romania-transylvanian-charm/','Uma cor opaca não demonstra'],
['es/articulos/2026/07/matcha-in-sweden-nordic-design-fika-my/','Un color apagado no demuestra'],
['pt-br/artigos/2026/07/matcha-in-sweden-nordic-design-fika-my/','Uma cor opaca não demonstra']];
(async()=>{const b=await chromium.launch({channel:'chrome',headless:true,args:['--no-sandbox']});let cases=0;try{for(const w of [390,1366])for(const [r,phrase] of routes){
 const p=await b.newPage({viewport:{width:w,height:900}});let errors=[];p.on('pageerror',e=>errors.push(e.message));await p.goto('http://127.0.0.1:8765/'+r,{waitUntil:'networkidle'});
 const link=p.locator('main a[href="https://pubmed.ncbi.nlm.nih.gov/39905973/"]');assert.equal(await link.count(),1);const parent=link.locator('xpath=ancestor::details[1]/summary');if(await parent.count()===1){await parent.click();}await link.scrollIntoViewIfNeeded();assert(await link.isVisible());const para=link.locator('xpath=..');assert((await para.innerText()).includes(phrase));assert.equal(await para.locator('a[href="../matcha-grades-explained-ceremonial-vs/"]').count(),1);
 assert.equal(await p.locator('link[rel="alternate"][hreflang="es"]').count(),1);assert.equal(await p.locator('link[rel="alternate"][hreflang="pt-BR"]').count(),1);
 const img=p.locator('main img').first();await img.scrollIntoViewIfNeeded();await img.evaluate(e=>e.decode());assert(await img.evaluate(e=>e.naturalWidth>0));assert.equal(errors.length,0,errors.join(';'));await p.close();cases++;console.log('PASS',w,r,'qualified color claim and citation');}
 console.log('PASS',cases,'route/viewport cases');}finally{await b.close()}})().catch(e=>{console.error(e);process.exit(1)});
