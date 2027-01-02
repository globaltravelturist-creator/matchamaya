const assert=require('node:assert/strict'),{chromium}=require('playwright'),{execSync}=require('node:child_process');
const base='25263dc8ab9690c2712007aab9aa0e023914f3fd',root='http://127.0.0.1:8767/matchamaya/';
const changed=execSync('git diff --name-only '+base+' HEAD',{encoding:'utf8'}).trim().split('\n');
const added=execSync('git diff --name-only --diff-filter=A '+base+' HEAD',{encoding:'utf8'}).trim().split('\n');
let routes=changed.filter(x=>x.endsWith('index.html')).map(x=>x.replace(/index\.html$/,''));
const newArticles=added.filter(x=>/^(fr\/articles|it\/articoli)\/.*\/index.html$/.test(x)).map(x=>x.replace(/index\.html$/,''));
const coverSlugs=['foshan-heritage-matcha-matcha-maya','interview-barcelona-matcha-local-on-tea','interview-marrakech-matcha-local-on-tea','interview-oslo-matcha-cafe-founder-on','jeddah-red-sea-matcha-matcha-maya','tianjins-green-vibe-matcha-maya-vlogs'];
const coverRoutes=coverSlugs.flatMap(slug=>['es/articulos/2026/07/'+slug+'/','pt-br/artigos/2026/07/'+slug+'/']);
assert.equal(coverRoutes.length,12); const changedRouteCount=routes.length; routes=[...new Set([...routes,...coverRoutes])];
function observe(p,errors){p.on('pageerror',e=>errors.push(String(e)));p.on('response',r=>{if(r.status()>=400&&r.url().startsWith(root))errors.push(r.status()+' '+r.url())});}
async function verifyArticle(p,route,w,errors){
 const before=errors.length;const response=await p.goto(root+route,{waitUntil:'load'});assert.equal(response.status(),200,route);
 const h=await p.locator('h1').count();assert(h>=1,route+' heading missing');
 const d=await p.evaluate(()=>({width:document.documentElement.scrollWidth,inner:innerWidth,canonical:document.querySelector('link[rel=canonical]')?.href,robots:document.querySelector('meta[name=robots]')?.content,alt:Array.from(document.querySelectorAll('link[rel=alternate][hreflang]')).map(x=>x.href)}));
 assert(d.width<=w,route+' overflow '+JSON.stringify(d));assert.equal(d.robots,'index,follow');assert(d.canonical.endsWith('/matchamaya/'+route),route+' canonical');
 if(/^(es\/articulos|pt-br\/artigos|fr\/articles|it\/articoli)\//.test(route)){
  assert(d.alt.length>=2,route+' alternates');
  const pic=p.locator('figure.article-cover img');assert.equal(await pic.count(),1,route+' cover');
  await pic.scrollIntoViewIfNeeded();await pic.evaluate(i=>i.decode());
  const v=await pic.evaluate(i=>({src:i.currentSrc,alt:i.alt,title:i.title,width:i.getBoundingClientRect().width,natural:i.naturalWidth,old:i.getAttribute('src')}));
  assert(v.alt&&v.natural>0&&v.width<=w,route+' '+JSON.stringify(v));
  if(coverRoutes.includes(route)){
   assert(v.title&&v.old.endsWith('.svg')&&v.src.includes('/assets/cinematic/'));assert.match(v.src,w===390?/-480\.webp$/:/(?<!-480)(?<!-800)\.webp$/);
   assert.match(await p.locator('figure.article-cover figcaption').innerText(),/IA/);
  }
  for(const alt of d.alt){const l=alt.split('/matchamaya/')[1];assert(l!==undefined,alt);assert.equal((await p.request.get(root+l)).status(),200,alt);}
  // Confirm visible newly added/updated body illustrations decode without overflow.
  for(const img of await p.locator('.article-body img[src*="assets/"]').all()){
   await img.scrollIntoViewIfNeeded();await img.evaluate(i=>i.decode());
   const v=await img.evaluate(i=>({w:i.getBoundingClientRect().width,n:i.naturalWidth}));assert(v.n>0&&v.w<=w,route+' body image');
  }
 }
 assert.equal(errors.length,before,route+' '+JSON.stringify(errors.slice(before)));console.log('PASS page '+w+' '+route);
}
(async()=>{const b=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true,args:['--no-sandbox']});let pagePass=0,cardPass=0,regPass=0;
 for(const w of [390,1366]){
  // Split across three independent contexts to limit browser runtime and preserve stable viewport.
  await Promise.all([0,1,2].map(async worker=>{const ctx=await b.newContext({viewport:{width:w,height:844},deviceScaleFactor:1});const p=await ctx.newPage(),errors=[];observe(p,errors);for(const [i,r] of routes.entries())if(i%3===worker){await verifyArticle(p,r,w,errors);pagePass++}await ctx.close();}));
  for(const lang of ['es','pt-br','fr','it']){
   // Separate cold context: desktop article selection cannot bleed full-size resources into card test.
   const ctx=await b.newContext({viewport:{width:w,height:844},deviceScaleFactor:1});const p=await ctx.newPage(),errors=[];observe(p,errors);await p.goto(root+lang+'/',{waitUntil:'load'});
   const cards=p.locator('#results>.card');const count=await cards.count();assert.equal(count,lang==='es'||lang==='pt-br'?201:28+newArticles.filter(r=>r.startsWith(lang+'/')).length);
   const list=[...coverRoutes,...newArticles].filter(r=>r.startsWith(lang+'/'));
   for(const route of list){const rel=route.slice(lang.length+1);const c=cards.filter({has:p.locator('h3 a[href="'+rel+'"]')});assert.equal(await c.count(),1,route);const img=c.locator('.editorial-card-image img');await img.scrollIntoViewIfNeeded();await img.evaluate(i=>i.decode());const v=await img.evaluate(i=>({src:i.currentSrc,w:i.getBoundingClientRect().width,n:i.naturalWidth,old:i.getAttribute('src'),doc:document.documentElement.scrollWidth,alt:i.alt}));assert(v.alt&&v.w<=w&&v.n>0&&v.doc<=w,route+' '+JSON.stringify(v));if(coverRoutes.includes(route))assert(v.src.endsWith('-480.webp')&&v.old.endsWith('.svg'),route);assert.equal((await p.request.get(root+route)).status(),200);
    // Search matching the exact card's title and ensure it remains usable.
    const title=(await c.locator('h3 a').innerText()).trim();await p.locator('#search').fill(title);await p.waitForTimeout(200);assert(await c.isVisible(),route+' invisible on search');await p.locator('#search').fill('');await p.waitForTimeout(200);
    cardPass++;console.log('PASS card '+w+' '+route);
   }
   assert.deepEqual(errors,[]);await ctx.close();
  }
  for(const lang of ['es','pt-br']){
   const ctx=await b.newContext({viewport:{width:w,height:844},deviceScaleFactor:1});const p=await ctx.newPage();const errors=[];observe(p,errors);await p.goto(root+lang+'/'+(lang==='es'?'recetas-matcha':'receitas-matcha')+'/');assert(await p.locator('[data-taste-finder]').isVisible());await p.locator('[name=taste-flavor][value="3"]').check();assert.match(await p.locator('[data-taste-idea]').innerText(),/vainilla|baunilha/);assert.deepEqual(errors,[]);regPass++;await ctx.close();
  }
 }
 await b.close();assert.equal(pagePass,routes.length*2);assert.equal(cardPass,(12+newArticles.length)*2);assert.equal(regPass,4);
 console.log('PASS TOTAL '+pagePass+' changed and regression page viewport tests, '+cardPass+' image card/search tests, '+regPass+' prior Taste Finder checks; '+newArticles.length+' newly published locale pages; '+changedRouteCount+' changed HTML routes.');})().catch(e=>{console.error(e);process.exit(1)});
