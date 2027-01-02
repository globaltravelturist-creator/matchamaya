const {chromium}=require('playwright');const assert=require('node:assert/strict');
const routes=[
['es/articulos/2026/07/matcha-in-california-sunshine-wellness/',2,'No determina qué cosecha','No debe interpretarse'],
['pt-br/artigos/2026/07/matcha-in-california-sunshine-wellness/',2,'Não determina qual colheita','Não deve ser interpretado'],
['es/articulos/2026/07/round-world-fares-build-matcha-global/',3,'12 mujeres que recibieron polvo encapsulado','no demuestran adelgazamiento sostenido'],
['pt-br/artigos/2026/07/round-world-fares-build-matcha-global/',3,'12 mulheres que receberam pó encapsulado','não demonstram emagrecimento duradouro']];
(async()=>{const b=await chromium.launch({channel:'chrome',headless:true,args:['--no-sandbox']});let cases=0;try{for(const w of [390,1366])for(const [r,n,phrase,faq] of routes){
 const p=await b.newPage({viewport:{width:w,height:900}});let errors=[];p.on('pageerror',e=>errors.push(e.message));await p.goto('http://127.0.0.1:8765/'+r,{waitUntil:'networkidle'});
 assert(await p.locator('main').innerText().then(s=>s.includes(phrase)));
 const links=p.locator('main a[href*="pubmed.ncbi.nlm.nih.gov/33438221"],main a[href*="pubmed.ncbi.nlm.nih.gov/39905973"],main a[href*="pubmed.ncbi.nlm.nih.gov/32875933"],main a[href*="cochrane.org/"][href*="CD008650"]');
 assert.equal(await links.count(),n);for(let i=0;i<n;i++){await links.nth(i).scrollIntoViewIfNeeded();assert(await links.nth(i).isVisible());}
 await p.locator('main details').evaluateAll(ds=>ds.forEach(d=>d.open=true));assert(await p.locator('main').innerText().then(s=>s.includes(faq)));
 assert.equal(await p.locator('link[rel="alternate"][hreflang="es"]').count(),1);assert.equal(await p.locator('link[rel="alternate"][hreflang="pt-BR"]').count(),1);
 const img=p.locator('main img').first();await img.scrollIntoViewIfNeeded();await img.evaluate(e=>e.decode());assert(await img.evaluate(e=>e.naturalWidth>0));
 assert.equal(errors.length,0,errors.join(';'));await p.close();cases++;console.log('PASS',w,r,n,'verified citations');}
 console.log('PASS',cases,'route/viewport cases');}finally{await b.close()}})().catch(e=>{console.error(e);process.exit(1)});
