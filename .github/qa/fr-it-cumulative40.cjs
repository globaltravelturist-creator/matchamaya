const fs=require('fs'),assert=require('assert/strict'),{chromium}=require('playwright');
const root='http://127.0.0.1:8767/matchamaya/', publicRoot='https://globaltravelturist-creator.github.io/matchamaya/';
const items=JSON.parse(fs.readFileSync('.github/qa/fr-it-cumulative40-routes.json','utf8'));
const results=[],failures=[];
fs.mkdirSync('fr-it-qa',{recursive:true});
(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true,args:['--no-sandbox','--disable-dev-shm-usage']});
 try{
 for(const width of [390,1366]){
 const ctx=await b.newContext({viewport:{width,height:844}});
 const page=await ctx.newPage(),err=[],external=[];
 page.on('pageerror',e=>err.push(String(e)));
 page.on('request',r=>{if(!r.url().startsWith(root)&&!r.url().startsWith('data:'))external.push(r.url())});
 for(const lang of ['fr','it']){
   const home=async()=>{await page.goto(root+lang+'/',{waitUntil:'load'});await page.locator('#results article').first().waitFor();assert.equal(await page.locator('#results article').count(),28);assert.equal(await page.locator('#results article:visible').count(),28);};
   await home();
   const allowed=await page.locator('#category option').evaluateAll(a=>a.map(x=>x.value));
   assert.ok(allowed.includes('cities'));
   await page.locator('#category').selectOption('cities');
   assert.ok(await page.locator('#results article:visible').count()>0);
   await page.locator('#category').selectOption('');
   await page.locator('#search').fill('zzzzzzzznotinmatcha');assert.equal(await page.locator('#results article:visible').count(),0);
   await page.locator('#search').fill('');assert.equal(await page.locator('#results article:visible').count(),28);
   for(const it of items.filter(x=>x.lang===lang)){
    const startErr=err.length,startExternal=external.length;
    try{
      const route=it.path.slice(lang.length+1);
      const card=page.locator('#results article').filter({has:page.locator('h3 a[href="'+route+'"]')});
      assert.equal(await card.count(),1);
      const q=(await card.locator('h3 a').textContent()).trim();
      await page.locator('#search').fill(q);await card.waitFor({state:'visible'});
      await card.locator('img').evaluate(x=>x.decode());const cardWidth=(await card.locator('img').boundingBox()).width; const cardOverflow=cardWidth>width; if(cardOverflow) console.error('CARD WIDTH',it.path,width,cardWidth);
      const res=await page.goto(root+it.path,{waitUntil:'load'});assert.equal(res.status(),200);
      assert.equal(await page.locator('html').getAttribute('lang'),it.lang);
      assert.equal(await page.locator('h1').count(),1);
      assert.equal((await page.locator('h1').textContent()).trim(),it.title);
      assert.equal(await page.locator('meta[name="robots"]').getAttribute('content'),'index,follow');
      assert.equal(await page.locator('link[rel="canonical"]').getAttribute('href'),publicRoot+it.path);
      const alts=await page.locator('link[rel="alternate"][hreflang]').evaluateAll(xs=>Object.fromEntries(xs.map(x=>[x.hreflang,x.href])));
      assert.deepEqual(alts,Object.fromEntries(Object.entries(it.alternates).map(([k,v])=>[k,publicRoot+v])));
      for(const [k,v] of Object.entries(it.alternates)){
        const r=await page.request.get(root+v);assert.equal(r.status(),200);const html=await r.text();
        assert.ok(html.includes('<html lang="'+k.toLowerCase()+'"'),k+' '+v);
        assert.ok(html.includes(publicRoot+it.path), 'reverse alternate link '+v);
      }
      const fig=page.locator('.article-cover img');await fig.evaluate(x=>x.decode());assert.ok(await fig.getAttribute('alt'));assert.ok(await fig.getAttribute('title'));
      assert.match(await fig.getAttribute('src'),/\.svg$/);
      const status=await page.evaluate(()=>({viewport:innerWidth,scrollWidth:document.documentElement.scrollWidth,broken:[...document.images].filter(i=>!i.complete||!i.naturalWidth).map(i=>i.src),remote:[...document.images].filter(i=>!i.src.startsWith(location.origin+'/matchamaya/')).map(i=>i.src)}));
      assert.deepEqual(status.broken,[]);assert.deepEqual(status.remote,[]);assert.ok(status.scrollWidth<=status.viewport,JSON.stringify(status));
      const note=await page.locator('aside.note').first().textContent();assert.match(note,/fictif|fictive|immaginaria|immaginari|fittizio|fittizia/i);assert.match(note,/IA/);
      const replacement=page.locator('.legacy-image-omitted');assert.equal(await replacement.count(),it.omissions);
      for(const el of await replacement.all()){assert.ok(await el.isVisible());assert.match(await el.textContent(),lang==='fr'?/non reproduite, droits à confirmer/i:/non riprodotta.*diritti da confermare/i);const parent=await el.evaluate(x=>x.parentElement.textContent);assert.match(parent,/IA/i);}
      assert.equal(err.length,startErr);assert.equal(external.length,startExternal);
      results.push({width,lang,path:it.path,source:it.id,omissions:it.omissions,search:true,cardWidth,cardOverflow,svg:true,alternates:4,scrollWidth:status.scrollWidth,viewport:status.viewport,externalRequests:external.length-startExternal,errors:err.length-startErr});
      if([32,33,147,16].includes(it.id))await page.screenshot({path:'fr-it-qa/'+lang+'-'+it.id+'-'+width+'.png',animations:'disabled'});
    }catch(e){failures.push({width,lang,path:it.path,error:String(e)});console.error(failures.at(-1));}
    await home();
   }
 }
 for(const [lang,path,anchor] of [['es','es/recetas-matcha/','#latte-frio'],['pt-BR','pt-br/receitas-matcha/','#latte-gelado']]){
   const e=err.length,r=external.length;await page.goto(root+path,{waitUntil:'load'});const widget=page.locator('#taste-finder');assert.ok(await widget.isVisible());
   await widget.locator('input[name="taste-flavor"][value="1"]').check();await widget.locator('input[name="taste-temp"][value="1"]').check();
   assert.equal(await widget.locator('[data-taste-link]').getAttribute('href'),anchor);assert.equal(await page.locator(anchor).count(),1);assert.equal(err.length,e);assert.equal(external.length,r);
   assert.ok(await widget.evaluate(x=>x.scrollWidth<=x.clientWidth+1));
   results.push({width,lang,path,tasteFinder:true,anchor});
 }
 await ctx.close();
 }
 }finally{await b.close();fs.writeFileSync('fr-it-qa/results.json',JSON.stringify({results,failures},null,2));console.log(JSON.stringify({results,failures},null,2));}
 assert.equal(failures.length,0);assert.equal(results.length,84);assert.equal(results.filter(x=>x.cardOverflow).length,0);console.log('PASS',results.length);
})().catch(e=>{console.error(e);process.exit(1)});
