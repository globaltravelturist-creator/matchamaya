const fs=require('fs'),assert=require('assert/strict'),{chromium}=require('playwright');
const root='http://127.0.0.1:8767/matchamaya/',pub='https://globaltravelturist-creator.github.io/matchamaya/';
const sources=['https://gorreana.pt/historia','https://chacamelia.com/catalogue/chas/producao-propria/nosso-cha/','https://chacamelia.com/sobre-nos/'];const uk='https://tregothnan.co.uk/pages/our-tea-story';
const slugs=['interview-lisbon-matcha-local-on-tea','matcha-in-portugal-pasteis-coastlines'];
const routes={es:'es/articulos/2026/07/',"pt-br":'pt-br/artigos/2026/07/'};
(async()=>{const b=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true,args:['--no-sandbox','--disable-dev-shm-usage']});const results=[];fs.mkdirSync('evidence-qa',{recursive:true});try{
for(const width of [390,1366])for(const lang of Object.keys(routes))for(const slug of slugs){
const c=await b.newContext({viewport:{width,height:844}});const p=await c.newPage(),errors=[],missing=[],external=[];const path=routes[lang]+slug+'/';
p.on('pageerror',e=>errors.push(String(e)));p.on('response',r=>{if(r.url().startsWith(root)&&r.status()>=400)missing.push([r.url(),r.status()])});p.on('request',r=>{if(!r.url().startsWith(root)&&!r.url().startsWith('data:'))external.push(r.url())});
const res=await p.goto(root+path,{waitUntil:'load'});assert.equal(res.status(),200);assert.equal(await p.locator('html').getAttribute('lang'),lang);assert.equal(await p.locator('meta[name="robots"]').getAttribute('content'),'index,follow');assert.equal(await p.locator('link[rel=canonical]').getAttribute('href'),pub+path);
const alt=await p.locator('link[rel=alternate][hreflang]').evaluateAll(xs=>Object.fromEntries(xs.map(x=>[x.hreflang,x.href])));assert.deepEqual(alt,{es:pub+routes.es+slug+'/','pt-BR':pub+routes['pt-br']+slug+'/'});for(const u of Object.values(routes)){const r=await p.request.get(root+u+slug+'/');assert.equal(r.status(),200);assert.ok((await r.text()).includes(pub+path))}
const article=p.locator('.article-body');const citation=article.locator('a[href="'+sources[0]+'"]');for(const u of sources){const l=article.locator('a[href="'+u+'"]');assert.equal(await l.count(),1);assert.ok(await l.isVisible());}
const main=await article.textContent();assert.match(main,/Chá Camélia/);assert.match(main,/Vila do Conde/);assert.match(main,lang==='es'?/no pruebas de que los productores elaboren matcha/:/não provas de que os produtores fabricam matcha/);
assert.ok(!main.includes('Los únicos campos de té comerciales de Europa'));assert.ok(!main.includes('único té comercial en Europa'));assert.ok(!main.includes('único chá comercial na Europa'));assert.ok(!main.includes('únicas plantações de chá comerciais na Europa'));assert.ok(!main.includes('únicas plantaciones comerciales de té en Europa'));assert.ok(!main.includes('Arroz en Türkiye'));
assert.ok(await p.locator('a[href="'+uk+'"]').count()>=1);
if(slug===slugs[0]){
 const q=article.locator('h3').filter({hasText:lang==='es'?'¿ Portugal realmente cultiva té?':'Portugal cultiva mesmo chá?'});assert.ok(await q.isVisible());assert.match(await q.evaluate(e=>e.nextElementSibling.textContent),/Chá Camélia/);
 assert.ok(await article.locator('a').filter({hasText:'Rize em Türkiye'}).count()===1 || await article.locator('a').filter({hasText:'Rize en Türkiye'}).count()===1);
}else{
 const q=article.locator('summary').filter({hasText:lang==='es'?'¿ Portugal cultiva té?':'Portugal cultiva chá?'});assert.equal(await q.count(),1);await q.click();const details=q.locator('..');assert.ok(await details.evaluate(e=>e.open));assert.match(await details.textContent(),/Chá Camélia/);
}
for(const im of await p.locator('img').all()){await im.scrollIntoViewIfNeeded();await im.evaluate(i=>Promise.race([i.decode(),new Promise((_,reject)=>setTimeout(()=>reject(Error('image decode timed out '+i.src)),10000))]));}
const photos=await p.locator('img').evaluateAll(xs=>xs.map(i=>({source:i.currentSrc,w:i.naturalWidth,alt:i.alt})));assert.equal(photos.length,2);assert.equal(photos[0].alt,'');assert.ok(photos[1].w>0&&photos[1].alt);
const dims=await p.evaluate(()=>({viewport:innerWidth,scroll:document.documentElement.scrollWidth}));assert.ok(dims.scroll<=dims.viewport,JSON.stringify(dims));await citation.scrollIntoViewIfNeeded();await p.screenshot({path:'evidence-qa/'+lang+'-'+slug+'-'+width+'.png',animations:'disabled'});
assert.deepEqual(errors,[]);assert.deepEqual(missing,[]);assert.deepEqual(external,[]);results.push({lang,path,width,viewport:dims.viewport,scroll:dims.scroll,images:photos,sources:4,faq:true,alternates:2,errors,missing,external});await c.close();
}
}finally{await b.close();fs.writeFileSync('evidence-qa/results.json',JSON.stringify(results,null,2));console.log(JSON.stringify(results,null,2));}assert.equal(results.length,8);console.log('PASS',results.length)})().catch(e=>{console.error(e);process.exit(1)});
