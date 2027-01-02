const fs=require('fs'),assert=require('assert/strict'),{chromium}=require('playwright');
const root='http://127.0.0.1:8767/matchamaya/',pub='https://globaltravelturist-creator.github.io/matchamaya/';
const au='https://www.smartraveller.gov.au/destinations/africa/democratic-republic-congo', fgo='https://www.diplomatie.gouv.fr/fr/information-par-pays/republique-democratique-du-congo/conseils-aux-voyageurs-securite',ca='https://travel.gc.ca/destinations/nigeria',ken='https://www.teaboard.or.ke/kenya-tea/tea-growing',wa='https://www.westernaustralia.com/au/places-to-visit/perth-and-surrounds/fremantle';
const routes=[
 {lang:'fr',path:'fr/articles/2026/07/matcha-kinshasa-gombe-entretien/',src:fgo,extra:au,claim:/ne pas marcher seul à Kinshasa, même de jour/,qualifier:/déconseille le tourisme/,other:/commune de Lingwala/},
 {lang:'it',path:'it/articoli/2026/07/matcha-kinshasa-gombe-intervista/',src:fgo,extra:au,claim:/non camminare da soli a Kinshasa, nemmeno di giorno/,qualifier:/sconsiglia i viaggi turistici/,other:/comune di Lingwala/},
 {lang:'fr',path:'fr/articles/2026/07/matcha-lagos-victoria-island-entretien/',src:ca,claim:/Lagos et Calabar/,qualifier:/déplacements non essentiels sont déconseillés/,other:/erreur 502/},
 {lang:'it',path:'it/articoli/2026/07/matcha-lagos-victoria-island-intervista/',src:ca,claim:/Lagos e Calabar/,qualifier:/viaggi non essenziali sono sconsigliati/,other:/errore 502/},
 {lang:'fr',path:'fr/articles/2026/07/matcha-nairobi-the-kenyan-entretien/',src:ken,claim:/1 500–2 700 mètres/,other:/pas tous les produits de matcha/},
 {lang:'it',path:'it/articoli/2026/07/matcha-nairobi-te-kenyota-intervista/',src:ken,claim:/1.500–2.700 metri/,other:/non tutti i prodotti di matcha/},
 {lang:'fr',path:'fr/articles/2026/07/matcha-perth-fremantle-entretien/',src:wa,claim:/ville portuaire/,other:/Vérifiez les horaires/},
 {lang:'it',path:'it/articoli/2026/07/matcha-perth-fremantle-intervista/',src:wa,claim:/città portuale/,other:/Verificate gli orari/}];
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
 const cite=p.locator('a[href="'+x.src+'"]').first();assert.ok(await cite.isVisible());if(x.extra)assert.ok(await p.locator('a[href="'+x.extra+'"]').first().isVisible());if(x.qualifier)assert.match(await cite.locator('..').textContent(),x.qualifier);const main=await p.locator('main').textContent();assert.match(main,x.claim);assert.match(main,x.other);
 const notes=p.locator('.legacy-image-omitted');assert.equal(await notes.count(),0);
 for(const im of await p.locator('img').all()){await im.scrollIntoViewIfNeeded();await im.evaluate(i=>Promise.race([i.decode(),new Promise((_,reject)=>setTimeout(()=>reject(Error('image decoding timed out '+i.src)),10000))]));}
 const photos=await p.locator('img').evaluateAll(imgs=>imgs.map(i=>({src:i.currentSrc,alt:i.alt,w:i.naturalWidth,h:i.naturalHeight})));assert.ok(photos.length>=2);assert.equal(photos[0].alt,'');assert.ok(photos.slice(1).every(i=>i.alt&&i.w>0&&i.h>0));
 const d=await p.evaluate(()=>({width:innerWidth,scroll:document.documentElement.scrollWidth}));assert.ok(d.scroll<=d.width);assert.deepEqual(errors,[]);assert.deepEqual(missing,[]);assert.deepEqual(external,[]);
 results.push({width,lang:x.lang,path:x.path,source:x.src,sourceVisible:true,alternates:4,photos,dimensions:d,errors,missing,external});await cite.scrollIntoViewIfNeeded();await p.screenshot({path:'evidence-qa/'+x.lang+'-'+x.path.split('/').at(-2)+'-'+width+'.png',animations:'disabled'});
 }
 await c.close();
 }
 }finally{await b.close();fs.writeFileSync('evidence-qa/results.json',JSON.stringify(results,null,2));console.log(JSON.stringify(results,null,2))}
 assert.equal(results.length,16);console.log('PASS',results.length);
})().catch(e=>{console.error(e);process.exit(1)});
