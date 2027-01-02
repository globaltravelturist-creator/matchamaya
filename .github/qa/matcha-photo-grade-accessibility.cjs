const fs=require('fs'),assert=require('assert/strict'),{chromium}=require('playwright');
const root='http://127.0.0.1:8767/matchamaya/',pub='https://globaltravelturist-creator.github.io/matchamaya/';
const sources=['https://www.maff.go.jp/e/policies/market/dento_syoku/menu/uzi_tea.html','https://doi.org/10.1111/ppl.70103','https://doi.org/10.1111/1750-3841.15571'];
const slugs=['the-matcha-content-gear-guide-cameras','matcha-around-world-from-kyoto-to'];
const routes={es:'es/articulos/2026/08/',"pt-br":'pt-br/artigos/2026/08/'};
(async()=>{const b=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true,args:['--no-sandbox','--disable-dev-shm-usage']});const results=[];fs.mkdirSync('evidence-qa',{recursive:true});try{
for(const width of [390,1366]){
for(const lang of Object.keys(routes))for(const slug of slugs){
 const c=await b.newContext({viewport:{width,height:844}});const p=await c.newPage(),errors=[],missing=[],external=[],legacy=[];
 const path=routes[lang]+slug+'/';
 p.on('pageerror',e=>errors.push(String(e)));p.on('response',r=>{if(r.url().startsWith(root)&&r.status()>=400)missing.push([r.url(),r.status()])});p.on('request',r=>{if(!r.url().startsWith(root)&&!r.url().startsWith('data:'))external.push(r.url())});
 const res=await p.goto(root+path,{waitUntil:'domcontentloaded'});assert.equal(res.status(),200);assert.equal(await p.locator('html').getAttribute('lang'),lang);assert.equal(await p.locator('meta[name="robots"]').getAttribute('content'),'index,follow');assert.equal(await p.locator('link[rel=canonical]').getAttribute('href'),pub+path);
 const alts=await p.locator('link[rel=alternate][hreflang]').evaluateAll(xs=>Object.fromEntries(xs.map(x=>[x.hreflang,x.href])));assert.deepEqual(alts,{es:pub+routes.es+slug+'/','pt-BR':pub+routes['pt-br']+slug+'/'});for(const u of Object.values(routes)){const r=await p.request.get(root+u+slug+'/');assert.equal(r.status(),200);assert.ok((await r.text()).includes(pub+path))}
 const article=p.locator('.article-body');const evidenceDetails=article.locator('details').filter({has: p.locator('a[href="'+sources[0]+'"]')});if(await evidenceDetails.count()){assert.equal(await evidenceDetails.count(),1);await evidenceDetails.locator('summary').click();assert.ok(await evidenceDetails.evaluate(e=>e.open));}for(const u of sources)assert.ok(await article.locator('a[href="'+u+'"]').isVisible());const text=await article.textContent();assert.match(text,lang==='es'?/no se puede autenticar el matcha ni determinar su grado solo por una imagen/:/não é possível autenticar o matcha nem determinar seu grau apenas por uma imagem/);assert.ok(!text.includes('la mitad de esas bebidas son'));assert.ok(!text.includes('metade dessas bebidas são'));assert.ok(!text.includes('jade vívido'));
 assert.ok((await article.locator('a[href="../../07/matcha-grades-explained-ceremonial-vs/"]').count())>=1);
 const photos=[];for(const im of await p.locator('img').all()){
  const src=await im.evaluate(i=>i.src);await im.scrollIntoViewIfNeeded();
  let decoded=false;try{await im.evaluate(i=>Promise.race([i.decode(),new Promise((_,reject)=>setTimeout(()=>reject(Error('decode timeout '+i.src)),8000))]));decoded=true;}catch(e){if(src.startsWith(root))throw e;}
  if(!src.startsWith(root)){assert.ok(src.startsWith('https://blogger.googleusercontent.com/img/'));legacy.push({src,decoded});}
  photos.push({src,decoded});
 }
 if(slug===slugs[0]){
 const name=lang==='es'?'Abrir la ilustración ampliada de Matcha Maya y Luna Caju con cámaras y micrófonos en un plató de cine retro.':'Abrir a ilustração ampliada de Matcha Maya e Luna Caju com câmeras e microfones em um estúdio de cinema retrô.';
 const named=p.getByRole('link',{name,exact:true});assert.equal(await named.count(),1);assert.ok(await named.isVisible());
 assert.match(await named.getAttribute('href'),/s1670\/1970s%20Hollywood/);assert.equal(await named.locator('img').getAttribute('alt'),name);assert.equal(await named.getAttribute('aria-label'),null);await named.focus();assert.ok(await named.evaluate(e=>document.activeElement===e));assert.equal(await p.locator('a.brand img').getAttribute('alt'),'');
 console.log('ACCESSIBLE LINK',lang,width,name);
 }
 assert.equal(photos.filter(x=>x.src.startsWith(root)).length,2);assert.equal(legacy.length,slug===slugs[0]?1:2);
 const dims=await p.evaluate(()=>({viewport:innerWidth,scroll:document.documentElement.scrollWidth}));assert.ok(dims.scroll<=dims.viewport,JSON.stringify(dims));
 await article.locator('a[href="'+sources[0]+'"]').scrollIntoViewIfNeeded();await p.screenshot({path:'evidence-qa/'+lang+'-'+slug+'-'+width+'.png',animations:'disabled'});
 assert.deepEqual(errors,[]);assert.deepEqual(missing,[]);assert.ok(external.every(x=>legacy.some(l=>l.src===x)),JSON.stringify(external));
 results.push({lang,path,width,viewport:dims.viewport,scroll:dims.scroll,photos,sources:3,alternates:2,errors,missing,legacy,external});await c.close();
}}
}finally{await b.close();fs.writeFileSync('evidence-qa/results.json',JSON.stringify(results,null,2));console.log(JSON.stringify(results,null,2));}assert.equal(results.length,8);console.log('PASS',results.length)})().catch(e=>{console.error(e);process.exit(1)});
