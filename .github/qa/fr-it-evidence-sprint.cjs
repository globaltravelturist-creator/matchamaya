const fs=require('fs'),assert=require('assert/strict'),{chromium}=require('playwright');
const root='http://127.0.0.1:8767/matchamaya/',pub='https://globaltravelturist-creator.github.io/matchamaya/';
const fins='https://finland.fi/pt/vida-amp-sociedade/na-finlandia-as-saunas-a-fumaca-em-locais-isolados-atraem-visitantes-de-todos-os-lugares/';
const doi='https://doi.org/10.3390/nu13051700';
const routes=[
 {lang:'fr',path:'fr/articles/2026/07/matcha-finlande-sauna-helsinki/',src:fins,images:2,omitted:2,claim:/par habitant au monde/,qualifier:/ne confirme pas ce terme ni une tradition nationale/},
 {lang:'it',path:'it/articoli/2026/07/matcha-finlandia-sauna-helsinki/',src:fins,images:2,omitted:2,claim:/pro capite al mondo/,qualifier:/non conferma il termine né una tradizione nazionale/},
 {lang:'fr',path:'fr/articles/2026/07/matcha-tchequie-prague-salons-the/',src:doi,images:3,omitted:1,claim:/51 adultes japonais/,qualifier:/ne démontre pas une absorption plus lente/},
 {lang:'it',path:'it/articoli/2026/07/matcha-cechia-praga-case-te/',src:doi,images:3,omitted:1,claim:/51 adulti giapponesi/,qualifier:/Non dimostra un assorbimento più lento/}];
(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true,args:['--no-sandbox','--disable-dev-shm-usage']});const results=[];fs.mkdirSync('evidence-qa',{recursive:true});
 try{
 for(const width of [390,1366]){
 const c=await b.newContext({viewport:{width,height:844}}); const p=await c.newPage();const errors=[],missing=[],external=[];
 p.on('pageerror',e=>errors.push(String(e)));p.on('response',r=>{if(r.url().startsWith(root)&&r.status()>=400)missing.push([r.url(),r.status()])});p.on('request',r=>{if(!r.url().startsWith(root)&&!r.url().startsWith('data:'))external.push(r.url())});
 for(const x of routes){
 const res=await p.goto(root+x.path,{waitUntil:'load'});assert.equal(res.status(),200);assert.equal(await p.locator('html').getAttribute('lang'),x.lang);assert.equal(await p.locator('meta[name="robots"]').getAttribute('content'),'index,follow');assert.equal(await p.locator('link[rel="canonical"]').getAttribute('href'),pub+x.path);
 const alts=await p.locator('link[rel="alternate"][hreflang]').evaluateAll(xs=>xs.map(a=>[a.hreflang,a.href]));assert.deepEqual(alts.map(a=>a[0]).sort(),['es','fr','it','pt-BR'].sort());
 for(const [lang,url] of alts){const r=await p.request.get(url.replace(pub,root));assert.equal(r.status(),200);assert.ok((await r.text()).includes(pub+x.path))}
 const cite=p.locator('a[href="'+x.src+'"]');assert.equal(await cite.count(),1);assert.ok(await cite.isVisible());assert.match(await cite.locator('..').textContent(),x.qualifier);assert.match(await p.locator('main').textContent(),x.claim);
 const notes=p.locator('.legacy-image-omitted');assert.equal(await notes.count(),x.omitted);for(const n of await notes.all())assert.ok(await n.isVisible()); 
 for(const im of await p.locator('img').all()){await im.scrollIntoViewIfNeeded();await im.evaluate(i=>Promise.race([i.decode(),new Promise((_,reject)=>setTimeout(()=>reject(Error('image decoding timed out '+i.src)),10000))]));}
 const photos=await p.locator('img').evaluateAll(imgs=>imgs.map(i=>({src:i.currentSrc,alt:i.alt,w:i.naturalWidth,h:i.naturalHeight})));assert.equal(photos.length,x.images);assert.equal(photos[0].alt,'');assert.ok(photos.slice(1).every(i=>i.alt&&i.w>0&&i.h>0));
 const d=await p.evaluate(()=>({width:innerWidth,scroll:document.documentElement.scrollWidth}));assert.ok(d.scroll<=d.width);assert.deepEqual(errors,[]);assert.deepEqual(missing,[]);assert.deepEqual(external,[]);
 results.push({width,lang:x.lang,path:x.path,source:x.src,sourceVisible:true,alternates:4,omitted:x.omitted,photos,dimensions:d,errors,missing,external});await cite.scrollIntoViewIfNeeded();await p.screenshot({path:'evidence-qa/'+x.lang+'-'+x.path.split('/').at(-2)+'-'+width+'.png',animations:'disabled'});
 }
 await c.close();
 }
 }finally{await b.close();fs.writeFileSync('evidence-qa/results.json',JSON.stringify(results,null,2));console.log(JSON.stringify(results,null,2))}
 assert.equal(results.length,8);console.log('PASS',results.length);
})().catch(e=>{console.error(e);process.exit(1)});
