const fs=require('fs'),assert=require('node:assert/strict'),{chromium}=require('playwright');
const root='http://127.0.0.1:8767/matchamaya/';
const items=[['interview-amsterdam-matcha-local-on-tea','2026-07-amsterdam-matcha-stroopwafel-canal'],['matcha-in-peru-where-incas-meet-green','2026-07-peru-nikkei-highland-matcha']];
(async()=>{const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true,args:['--no-sandbox','--disable-dev-shm-usage']});let results=[];fs.mkdirSync('approved-qa',{recursive:true});
const bind=p=>{let errors=[],bad=[];p.on('pageerror',e=>errors.push(String(e)));p.on('response',r=>{if(r.status()>=400&&r.url().startsWith(root))bad.push([r.status(),r.url()])});return{errors,bad}};
const noOverflow=async p=>{const d=await p.evaluate(()=>({viewport:innerWidth,scrollWidth:document.documentElement.scrollWidth}));assert.ok(d.scrollWidth<=d.viewport,JSON.stringify(d));return d};
const image=async(img,stem,allowed)=>{await img.scrollIntoViewIfNeeded();await img.evaluate(e=>e.decode());const v=await img.evaluate(e=>({currentSrc:e.currentSrc,naturalWidth:e.naturalWidth,width:e.getBoundingClientRect().width,alt:e.alt,src:e.getAttribute('src')}));assert.ok(v.naturalWidth>0&&v.alt&&v.src.endsWith('.svg'));assert.ok(allowed.some(x=>v.currentSrc.endsWith('/'+stem+x)),JSON.stringify(v));return v};
try {for(const width of [390,1366]){for(const [lang,folder,recipe,section] of [['es','articulos','recetas-matcha/','chanoyu-espana'],['pt-br','artigos','receitas-matcha/','chanoyu-espanha']]){
 const ctx=await browser.newContext({viewport:{width,height:844},deviceScaleFactor:1});
 for(const [slug,stem] of items){
 const route=folder+'/2026/07/'+slug+'/';let p=await ctx.newPage(),e=bind(p);assert.equal((await p.goto(root+lang+'/'+route,{waitUntil:'load'})).status(),200);
 assert.equal(await p.locator('h1').count(),1);const fig=p.locator('figure.article-cover picture img');assert.equal(await fig.count(),1);
 const cap=await p.locator('figure.article-cover figcaption').textContent();assert.match(cap,/generada por IA|gerada por IA/);const v=await image(fig,stem,width===390?['-480.webp']:['.webp','-800.webp']);
 assert.ok(v.width<=width);const d=await noOverflow(p);assert.deepEqual(e.errors,[]);assert.deepEqual(e.bad,[]);
 results.push({type:'article-cover',lang,slug,width,v,d});await p.screenshot({path:'approved-qa/'+lang+'-'+slug+'-'+width+'.png',animations:'disabled'});await p.close();
 }
 // Homepage card images are lazy; scroll and decode the actual matching card, use its native link navigation.
 const home=await ctx.newPage(),h=bind(home);assert.equal((await home.goto(root+lang+'/',{waitUntil:'load'})).status(),200);
 const total=await home.locator('#results>.card').count();assert.equal(total,201);
 for(const [slug,stem] of items){
 const rel=folder+'/2026/07/'+slug+'/';const card=home.locator('#results>.card').filter({has:home.locator('h3 a[href="'+rel+'"]')});assert.equal(await card.count(),1);
 const v=await image(card.locator('picture img'),stem,['-480.webp','-800.webp','.webp']);assert.ok(v.width<=width);const link=card.locator('h3 a');assert.equal((await home.request.get(await link.evaluate(a=>a.href))).status(),200);
 results.push({type:'home-card',lang,slug,width,v,d:await noOverflow(home)});
 }
 assert.deepEqual(h.errors,[]);assert.deepEqual(h.bad,[]);await home.close();
 // Exact Spain article revision and useful in-page recipe destination.
 const sp=await ctx.newPage(),se=bind(sp);const spath=folder+'/2026/07/matcha-maya-goes-into-20-biggest-cities/';
 assert.equal((await sp.goto(root+lang+'/'+spath,{waitUntil:'load'})).status(),200);
 const block=sp.locator('#'+section);assert.equal(await block.count(),1);await block.scrollIntoViewIfNeeded();assert.ok(await block.locator('a[href*="md.jpf.go.jp"]').count()>=2);assert.equal(await block.locator('a[href*="minnanokimono.com"]').count(),1);assert.match(await block.textContent(),/2 de enero de 2027|2 de janeiro de 2027/);
 const rlink=block.locator('a[href*="'+recipe+'"]');assert.equal(await rlink.count(),1);assert.equal((await sp.request.get(await rlink.evaluate(a=>a.href))).status(),200);const dimension=await noOverflow(sp);assert.deepEqual(se.errors,[]);assert.deepEqual(se.bad,[]);
 results.push({type:'Spain',lang,width,sourceLinks:await block.locator('a').count(),d:dimension});await sp.screenshot({path:'approved-qa/spain-'+lang+'-'+width+'.png',animations:'disabled'});await sp.close();await ctx.close();
 }}}finally{await browser.close()}
 fs.writeFileSync('approved-qa/results.json',JSON.stringify(results,null,2));console.log(JSON.stringify(results));console.log('PASS',results.length);
})().catch(e=>{console.error(e);process.exit(1)});
