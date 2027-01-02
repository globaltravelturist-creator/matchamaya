const fs=require('fs'),assert=require('assert/strict'),{chromium}=require('playwright');
const root='http://127.0.0.1:8767/matchamaya/', pub='https://globaltravelturist-creator.github.io/matchamaya/';
const routes={es:'es/articulos/2026/12/travel-matcha-kit-guide-how-to-pack/',"pt-br":'pt-br/artigos/2026/12/travel-matcha-kit-guide-how-to-pack/'};
const src=['https://www.jstage.jst.go.jp/article/cha1953/2002/93/2002_93_1/_article/-char/en','https://pubmed.ncbi.nlm.nih.gov/41785770/','https://www.maff.go.jp/e/data/publish/attach/pdf/index-143.pdf'];
(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true,args:['--no-sandbox','--disable-dev-shm-usage']});
 const results=[];fs.mkdirSync('fr-it-qa',{recursive:true});
 try{
 for(const width of [390,1366]){
 const c=await b.newContext({viewport:{width,height:844}}); const p=await c.newPage();const errors=[],missing=[],external=[];
 p.on('pageerror',e=>errors.push(String(e)));p.on('response',r=>{if(r.url().startsWith(root)&&r.status()>=400)missing.push([r.url(),r.status()])});p.on('request',r=>{if(!r.url().startsWith(root)&&!r.url().startsWith('data:'))external.push(r.url())});
 for(const [lang,path] of Object.entries(routes)){
  const response=await p.goto(root+path,{waitUntil:'load'});assert.equal(response.status(),200);
  assert.equal(await p.locator('html').getAttribute('lang'),lang);
  assert.equal(await p.locator('meta[name="robots"]').getAttribute('content'),'index,follow');
  assert.equal(await p.locator('link[rel="canonical"]').getAttribute('href'),pub+path);
  const alt=await p.locator('link[rel="alternate"][hreflang]').evaluateAll(xs=>Object.fromEntries(xs.map(x=>[x.hreflang,x.href])));
  assert.deepEqual(alt,{es:pub+routes.es,'pt-BR':pub+routes['pt-br']});
  for(const u of Object.values(routes)){const r=await p.request.get(root+u);assert.equal(r.status(),200);assert.ok((await r.text()).includes(pub+path))}
  const first=p.locator('a[href="'+src[0]+'"]').locator('..');assert.ok(await first.isVisible());
  const note=await first.textContent();assert.match(note,/37\s*°C/);assert.match(note,lang==='es'?/No hay un plazo universal.*condiciones experimentales.*no establecen un plazo de seguridad alimentaria/s:/Não há um prazo universal.*condições experimentais.*não estabelecem um prazo de segurança alimentar/s);
  for(const url of src){const link=p.locator('a[href="'+url+'"]');assert.equal(await link.count(),1);assert.ok(await link.isVisible());assert.ok(await link.textContent());}
  const faq=p.locator('p').filter({hasText:lang==='es'?'No existe un número de semanas que valga para todas las latas.':'Não existe um número de semanas que valha para todas as latas.'});assert.equal(await faq.count(),1); const disclosure=faq.locator("xpath=ancestor::details[1]"); if(await disclosure.count()&&!await faq.isVisible()) await disclosure.locator("summary").click(); assert.ok(await faq.isVisible());assert.match(await faq.textContent(),lang==='es'?/no establecen un plazo de seguridad/:/não estabelecem um prazo de segurança/);
  for(const im of await p.locator('img').all()){await im.scrollIntoViewIfNeeded();await im.evaluate(i=>Promise.race([i.decode(),new Promise((_,reject)=>setTimeout(()=>reject(Error('image decoding timed out '+i.src)),10000))]));} const photos=await p.locator('img').evaluateAll(imgs=>imgs.map(i=>({src:i.currentSrc,alt:i.alt,w:i.naturalWidth,h:i.naturalHeight})));
  assert.equal(photos.length,3);assert.equal(photos[0].alt,'');assert.ok(photos[0].src.endsWith('/logo.svg'));assert.ok(photos.slice(1).every(x=>x.alt&&x.w>0&&x.h>0));assert.ok(/\.(svg|webp)$/.test(photos[1].src)); assert.ok((await p.locator('img').nth(1).getAttribute('src')).endsWith('.svg'));assert.ok(photos[2].src.endsWith('.webp'));
  const d=await p.evaluate(()=>({width:innerWidth,scroll:document.documentElement.scrollWidth}));assert.ok(d.scroll<=d.width);
  assert.deepEqual(errors,[]);assert.deepEqual(missing,[]);assert.deepEqual(external,[]);
  const hrefs=await p.locator('a[href]').evaluateAll((els,args)=>[...new Set(els.map(a=>a.href).filter(u=>u.startsWith(args[0])||u.startsWith(args[1])).map(u=>u.replace(args[1],args[0]).split('#')[0]))],[root,pub]);
  for(const u of hrefs){const r=await p.request.get(u);assert.equal(r.status(),200,u)}
  results.push({width,lang,route:path,status:200,sourceLinks:src.length,note:true,faq:true,localLinks:hrefs.length,images:photos,dimensions:d,errors,missing,external});
  await first.scrollIntoViewIfNeeded();await p.screenshot({path:'fr-it-qa/'+lang+'-'+width+'.png',animations:'disabled'});
 }
 await c.close();
 }
 }finally{await b.close();fs.writeFileSync('fr-it-qa/results.json',JSON.stringify(results,null,2));console.log(JSON.stringify(results,null,2))}
 assert.equal(results.length,4);console.log('PASS',results.length);
})().catch(e=>{console.error(e);process.exit(1)});
