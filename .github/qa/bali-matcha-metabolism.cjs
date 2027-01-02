const fs=require('fs'),assert=require('assert/strict'),{chromium}=require('playwright');
const root='http://127.0.0.1:8767/matchamaya/',pub='https://globaltravelturist-creator.github.io/matchamaya/';
const wiley='https://doi.org/10.14814/phy2.70896',rct='https://pubmed.ncbi.nlm.nih.gov/29345213/',fda='https://www.fda.gov/consumers/articulos-para-el-consumidor-en-espanol/al-grano-cuanta-cafeina-es-demasiada',co='/evidence/CD008650_green-tea-weight-loss-and-weight-maintenance-overweight-or-obese-adults';
const routes=[
 {lang:'es',path:'es/articulos/2026/07/interview-with-samara-european-bali/',srcs:[rct,wiley,'https://www.cochrane.org/es'+co,fda],claim:/13 mujeres observó mayor oxidación de grasa/,qualifier:/no pérdida de peso a largo plazo/,faq:/no existe una cifra universal por porción/,prior:/pendiente de revisión editorial/},
 {lang:'pt-br',path:'pt-br/artigos/2026/07/interview-with-samara-european-bali/',srcs:[rct,wiley,'https://www.cochrane.org/pt'+co,fda],claim:/13 mulheres observou maior oxidação de gordura/,qualifier:/não emagrecimento a longo prazo/,faq:/não existe uma quantidade universal por porção/,prior:/aguardando revisão editorial/}];
(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true,args:['--no-sandbox','--disable-dev-shm-usage']});const results=[];fs.mkdirSync('evidence-qa',{recursive:true});
 try{
 for(const width of [390,1366]){
 const c=await b.newContext({viewport:{width,height:844}}); const p=await c.newPage();const errors=[],missing=[],external=[];
 p.on('pageerror',e=>errors.push(String(e)));p.on('response',r=>{if(r.url().startsWith(root)&&r.status()>=400)missing.push([r.url(),r.status()])});p.on('request',r=>{if(!r.url().startsWith(root)&&!r.url().startsWith('data:'))external.push(r.url())});
 for(const x of routes){
 const res=await p.goto(root+x.path,{waitUntil:'load'});assert.equal(res.status(),200);assert.equal(await p.locator('html').getAttribute('lang'),x.lang);assert.equal(await p.locator('meta[name="robots"]').getAttribute('content'),'index,follow');assert.equal(await p.locator('link[rel="canonical"]').getAttribute('href'),pub+x.path);
 const alts=await p.locator('link[rel="alternate"][hreflang]').evaluateAll(xs=>xs.map(a=>[a.hreflang,a.href]));assert.deepEqual(alts.map(a=>a[0]).sort(),['es','pt-BR'].sort());
 for(const [lang,url] of alts){const r=await p.request.get(url.replace(pub,root));assert.equal(r.status(),200);assert.ok((await r.text()).includes(pub+x.path))}
 const cite=p.locator('a[href="'+x.srcs[0]+'"]');assert.equal(await cite.count(),1);assert.ok(await cite.isVisible());assert.match(await cite.locator('..').textContent(),x.qualifier);for(const u of x.srcs){const link=p.locator('a[href="'+u+'"]');assert.equal(await link.count(),1);const detail=link.locator('xpath=ancestor::details[1]'); if(await detail.count()&&!await link.isVisible())await detail.locator('summary').click();assert.ok(await link.isVisible());}
 const main=await p.locator('main').textContent();assert.match(main,x.claim);assert.match(main,x.faq);assert.match(main,x.prior);assert.ok(!main.includes('4-6 horas'));assert.ok(!main.includes('70mg por porção'));
 for(const im of await p.locator('img').all()){await im.scrollIntoViewIfNeeded();await im.evaluate(i=>Promise.race([i.decode(),new Promise((_,reject)=>setTimeout(()=>reject(Error('image decoding timed out '+i.src)),10000))]));}
 const photos=await p.locator('img').evaluateAll(imgs=>imgs.map(i=>({src:i.currentSrc,alt:i.alt,w:i.naturalWidth,h:i.naturalHeight})));assert.equal(photos.length,2);assert.equal(photos[0].alt,'');assert.ok(photos.slice(1).every(i=>i.alt&&i.w>0&&i.h>0));
 const d=await p.evaluate(()=>({width:innerWidth,scroll:document.documentElement.scrollWidth}));assert.ok(d.scroll<=d.width);assert.deepEqual(errors,[]);assert.deepEqual(missing,[]);assert.deepEqual(external,[]);
 results.push({width,lang:x.lang,path:x.path,sourceLinks:x.srcs.length,sourceVisible:true,alternates:2,photos,dimensions:d,errors,missing,external});await cite.scrollIntoViewIfNeeded();await p.screenshot({path:'evidence-qa/'+x.lang+'-'+x.path.split('/').at(-2)+'-'+width+'.png',animations:'disabled'});
 }
 await c.close();
 }
 }finally{await b.close();fs.writeFileSync('evidence-qa/results.json',JSON.stringify(results,null,2));console.log(JSON.stringify(results,null,2))}
 assert.equal(results.length,4);console.log('PASS',results.length);
})().catch(e=>{console.error(e);process.exit(1)});
