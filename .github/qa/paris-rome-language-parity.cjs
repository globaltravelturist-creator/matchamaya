const fs=require('fs'),assert=require('assert/strict'),{chromium}=require('playwright');
const root='http://127.0.0.1:8767/matchamaya/';
const paths=['interview-paris-matcha-pastry-chef-on-01269055775','interview-rome-matcha-gelato-maker-on-01122186584'];
(async()=>{const b=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true,args:['--no-sandbox','--disable-dev-shm-usage']});let results=[];fs.mkdirSync('parity-qa',{recursive:true});
try{for(const width of [390,1366]){const ctx=await b.newContext({viewport:{width,height:844}});const p=await ctx.newPage();let errors=[];p.on('pageerror',e=>errors.push(String(e)));for(const [lang,cat] of [['es','articulos'],['pt-br','artigos']])for(const slug of paths){
const route=lang+'/'+cat+'/2026/07/'+slug+'/';const res=await p.goto(root+route,{waitUntil:'load'});assert.equal(res.status(),200);assert.equal(await p.locator('h1').count(),1);assert.equal(await p.locator('meta[name=robots]').getAttribute('content'),'index,follow');
assert.equal(await p.locator('.qa-count').count(),0);const note=await p.locator('article > .note').first().textContent();assert.match(note,/revisada.*original/);assert.match(note,/fictici|fictíci/);assert.match(note,/não houve visita|no hubo visita/);
assert.equal(await p.locator('.article-body a[href*="google.com/books"]').count(),1);
assert.equal(await p.locator('.article-body a[href*="turismoroma.it"],.article-body a[href*="parisjetaime.com"]').count(),1);
await p.locator('.article-cover img').evaluate(x=>x.decode());const d=await p.evaluate(()=>({vw:innerWidth,sw:document.documentElement.scrollWidth,broken:[...document.images].filter(i=>!i.complete||!i.naturalWidth).length}));assert.ok(d.sw<=d.vw);assert.equal(d.broken,0);
const alternates=await p.locator('link[rel=alternate][hreflang]').evaluateAll(x=>x.map(y=>({lang:y.hreflang,url:y.href})));assert.deepEqual(alternates.map(a=>a.lang).sort(),['es','fr','it','pt-BR'].sort());
for(const a of alternates){const u=new URL(a.url);const response=await p.request.get(root+u.pathname.split('/matchamaya/')[1]);assert.equal(response.status(),200);const html=await response.text();assert.ok(html.includes('hreflang="'+(lang==='es'?'es':'pt-BR')+'"'));}
assert.equal(errors.length,0);results.push({width,route,images:d.broken,overflow:d.sw-d.vw,qaCount:0,alternates:4,status:200,errors});await p.screenshot({path:'parity-qa/'+lang+'-'+slug+'-'+width+'.png',animations:'disabled'});
}await ctx.close();}}finally{await b.close();}fs.writeFileSync('parity-qa/results.json',JSON.stringify(results,null,2));console.log(JSON.stringify(results,null,2));console.log('PASS',results.length);})().catch(e=>{console.error(e);process.exit(1)})
