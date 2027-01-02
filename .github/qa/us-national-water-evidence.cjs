const fs=require('fs'),assert=require('assert/strict'),{chromium}=require('playwright');
const root='http://127.0.0.1:8767/matchamaya/',pub='https://globaltravelturist-creator.github.io/matchamaya/';
const source='https://www.jstage.jst.go.jp/article/cookeryscience1995/39/4/39_254/_article/-char/en';
const slugs=['matcha-maya-goes-in-every-state-of-usa','matcha-in-all-50-states-complete-us'];
const routes={es:'es/articulos/2026/07/',"pt-br":'pt-br/artigos/2026/07/'};
(async()=>{const b=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true,args:['--no-sandbox','--disable-dev-shm-usage']});const results=[];fs.mkdirSync('evidence-qa',{recursive:true});try{
for(const width of [390,1366])for(const lang of Object.keys(routes))for(const slug of slugs){
const c=await b.newContext({viewport:{width,height:844}});const p=await c.newPage(),errors=[],missing=[],external=[];const path=routes[lang]+slug+'/';
p.on('pageerror',e=>errors.push(String(e)));p.on('response',r=>{if(r.url().startsWith(root)&&r.status()>=400)missing.push([r.url(),r.status()])});p.on('request',r=>{if(!r.url().startsWith(root)&&!r.url().startsWith('data:'))external.push(r.url())});
const res=await p.goto(root+path,{waitUntil:'load'});assert.equal(res.status(),200);assert.equal(await p.locator('html').getAttribute('lang'),lang);assert.equal(await p.locator('meta[name="robots"]').getAttribute('content'),'index,follow');assert.equal(await p.locator('link[rel=canonical]').getAttribute('href'),pub+path);
const alt=await p.locator('link[rel=alternate][hreflang]').evaluateAll(xs=>Object.fromEntries(xs.map(x=>[x.hreflang,x.href])));assert.deepEqual(alt,{es:pub+routes.es+slug+'/','pt-BR':pub+routes['pt-br']+slug+'/'});for(const u of Object.values(routes)){const r=await p.request.get(root+u+slug+'/');assert.equal(r.status(),200);assert.ok((await r.text()).includes(pub+path))}
const article=p.locator('.article-body');const citation=article.locator('a[href="'+source+'"]');assert.equal(await citation.count(),1);assert.ok(await citation.isVisible());const main=await article.textContent();assert.ok(!main.includes('El agua dura une compuestos'));assert.ok(!main.includes('Água dura liga compostos'));assert.ok(!main.includes('para la mayoría de los lectores importa más que la altitud'));assert.ok(!main.includes('importa mais do que altitude para a maioria dos leitores'));
if(slug===slugs[0]){
 assert.match(main,lang==='es'?/disminuyó el volumen de espuma, pero aumentó su estabilidad/:/o volume de espuma diminuiu, mas sua estabilidade aumentou/);
 assert.match(main,lang==='es'?/No supongas que todo un estado comparte/:/Não presuma que todo um estado tenha/);
}else{
 assert.match(main,lang==='es'?/redujo el volumen de espuma, pero mejoró su estabilidad/:/reduziu o volume da espuma, mas melhorou sua estabilidade/);
 assert.match(main,lang==='es'?/más espuma no equivale automáticamente/:/mais espuma não equivale automaticamente/);
}
const q=article.locator('summary').filter({hasText:lang==='es'?'¿Cómo comparar la dureza del agua y la altitud al preparar matcha?':'Como comparar a dureza da água e a altitude ao preparar matcha?'});assert.equal(await q.count(),1);await q.click();const d=q.locator('..');assert.ok(await d.evaluate(e=>e.open));
assert.match(await d.textContent(),slug===slugs[0]?(lang==='es'?/no comparó esos efectos/:/não comparou esses efeitos/):(lang==='es'?/mantén constantes el polvo/:/mantenha constantes o pó/));
for(const im of await p.locator('img').all()){await im.scrollIntoViewIfNeeded();await im.evaluate(i=>Promise.race([i.decode(),new Promise((_,reject)=>setTimeout(()=>reject(Error('image decode timed out '+i.src)),10000))]));}
const photos=await p.locator('img').evaluateAll(xs=>xs.map(i=>({source:i.currentSrc,w:i.naturalWidth,alt:i.alt})));assert.equal(photos.length,2);assert.equal(photos[0].alt,'');assert.ok(photos[1].w>0&&photos[1].alt);
const dims=await p.evaluate(()=>({viewport:innerWidth,scroll:document.documentElement.scrollWidth}));assert.ok(dims.scroll<=dims.viewport,JSON.stringify(dims));await citation.scrollIntoViewIfNeeded();await p.screenshot({path:'evidence-qa/'+lang+'-'+slug+'-'+width+'.png',animations:'disabled'});
assert.deepEqual(errors,[]);assert.deepEqual(missing,[]);assert.deepEqual(external,[]);results.push({lang,path,width,viewport:dims.viewport,scroll:dims.scroll,images:photos,sources:1,faq:true,alternates:2,errors,missing,external});await c.close();
}
}finally{await b.close();fs.writeFileSync('evidence-qa/results.json',JSON.stringify(results,null,2));console.log(JSON.stringify(results,null,2));}assert.equal(results.length,8);console.log('PASS',results.length)})().catch(e=>{console.error(e);process.exit(1)});
