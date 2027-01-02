const fs=require('fs'),assert=require('assert/strict'),{chromium}=require('playwright');
const root='http://127.0.0.1:8767/matchamaya/',pub='https://globaltravelturist-creator.github.io/matchamaya/';
const fda='https://www.fda.gov/consumers/articulos-para-el-consumidor-en-espanol/al-grano-cuanta-cafeina-es-demasiada';
const routes={es:'es/articulos/2026/12/matcha-names-decoded-usucha-koicha/',"pt-br":'pt-br/artigos/2026/12/matcha-names-decoded-usucha-koicha/'};
(async()=>{
const b=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true,args:['--no-sandbox','--disable-dev-shm-usage']});
const results=[];fs.mkdirSync('evidence-qa',{recursive:true});
try{
for(const width of [390,1366]){
const c=await b.newContext({viewport:{width,height:844}});const p=await c.newPage(),errors=[],missing=[],external=[];
p.on('pageerror',e=>errors.push(String(e)));p.on('response',r=>{if(r.url().startsWith(root)&&r.status()>=400)missing.push([r.url(),r.status()])});p.on('request',r=>{if(!r.url().startsWith(root)&&!r.url().startsWith('data:'))external.push(r.url())});
for(const [lang,path] of Object.entries(routes)){
 const res=await p.goto(root+path,{waitUntil:'load'});assert.equal(res.status(),200);assert.equal(await p.locator('html').getAttribute('lang'),lang);assert.equal(await p.locator('meta[name="robots"]').getAttribute('content'),'index,follow');assert.equal(await p.locator('link[rel=canonical]').getAttribute('href'),pub+path);
 const alt=await p.locator('link[rel=alternate][hreflang]').evaluateAll(xs=>Object.fromEntries(xs.map(x=>[x.hreflang,x.href])));assert.deepEqual(alt,{es:pub+routes.es,'pt-BR':pub+routes['pt-br']});for(const u of Object.values(routes)){const r=await p.request.get(root+u);assert.equal(r.status(),200);assert.ok((await r.text()).includes(pub+path))}
 const stack=p.locator('#mn-stack');assert.ok(await stack.isVisible());assert.equal(await stack.locator('input,button,select').count(),0);
 assert.match(await stack.textContent(),/55 \+ 63 = 118 mg/);assert.ok((await stack.locator('#mn-picks').textContent()).includes('118 mg'));for(const id of ['mn-total','mn-cups','mn-pct','mn-left'])assert.equal((await stack.locator('#'+id).textContent()).trim(),'—');
 const note=stack.locator('#mn-snote');assert.match(await note.textContent(),lang==='es'?/no es una calculadora interactiva/:/não é uma calculadora interativa/);assert.ok(await note.locator('a[href="'+fda+'"]').isVisible());
 const main=await p.locator('main').textContent();assert.ok(!main.includes('125-135 mg'));assert.ok(!main.includes('media hora de vida'));assert.ok(!main.includes('Muchos cafés usan bajo un gramo'));assert.match(main,lang==='es'?/ejemplos orientativos, no valores medidos/:/exemplos orientativos, não medições/);
 for(const im of await p.locator('img').all()){await im.scrollIntoViewIfNeeded();await im.evaluate(i=>Promise.race([i.decode(),new Promise((_,reject)=>setTimeout(()=>reject(Error('image decode timed out '+i.src)),10000))]));}
 const photos=await p.locator('img').evaluateAll(xs=>xs.map(i=>({source:i.currentSrc,w:i.naturalWidth,alt:i.alt})));assert.equal(photos.length,3);assert.equal(photos[0].alt,'');assert.ok(photos.slice(1).every(x=>x.w>0&&x.alt));
 const dims=await p.evaluate(()=>({viewport:innerWidth,scroll:document.documentElement.scrollWidth}));assert.ok(dims.scroll<=dims.viewport,JSON.stringify(dims));
 await stack.scrollIntoViewIfNeeded();await p.screenshot({path:'evidence-qa/'+lang+'-glossary-'+width+'.png',animations:'disabled'});
 const calc=note.locator('a[href="../../../../calculator/"]');await calc.click();await p.waitForURL(root+lang+'/calculator/');await p.locator('#grams').fill('2');await p.locator('#servings').fill('2');assert.equal(await p.locator('#calc-result').textContent(),'120–140 mg aproximados');await p.locator('#grams').fill('3');await p.locator('#servings').fill('1');assert.equal(await p.locator('#calc-result').textContent(),'90–105 mg aproximados');
 assert.deepEqual(errors,[]);assert.deepEqual(missing,[]);assert.deepEqual(external,[]);results.push({lang,path,width,viewport:dims.viewport,scroll:dims.scroll,images:photos,staticExample:118,calculator:'120–140 / 90–105 mg',sourceVisible:true,alternates:2,errors,missing,external});
}
await c.close();}
}finally{await b.close();fs.writeFileSync('evidence-qa/results.json',JSON.stringify(results,null,2));console.log(JSON.stringify(results,null,2));}
assert.equal(results.length,4);console.log('PASS',results.length)
})().catch(e=>{console.error(e);process.exit(1)});
