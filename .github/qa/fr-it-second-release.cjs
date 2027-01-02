const fs=require('fs');
const assert=require('assert/strict');
const {chromium}=require('playwright');
const root='http://127.0.0.1:8767/matchamaya/';
const routes={
 fr:[['Madrid','articles/2026/07/matcha-madrid-malasana-entretien/'],['Berlin','articles/2026/07/matcha-berlin-kreuzberg-entretien/']],
 it:[['Madrid','articoli/2026/07/matcha-madrid-malasana-intervista/'],['Berlino','articoli/2026/07/matcha-berlino-kreuzberg-intervista/']]
};
(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true,args:['--no-sandbox','--disable-dev-shm-usage']});
 const results=[];fs.mkdirSync('fr-it-qa',{recursive:true});
 try{
 for(const width of [390,1366]){
 const ctx=await b.newContext({viewport:{width,height:844}});
 const p=await ctx.newPage();const errors=[];p.on('pageerror',e=>errors.push(String(e)));
 for(const [lang,items] of Object.entries(routes)){
   await p.goto(root+lang+'/',{waitUntil:'load'});
   await p.locator('#results article').first().waitFor();assert.equal(await p.locator('#results article').count(),8);
   for(const [city,route] of items){
    await p.locator('#search').fill(city);
    await p.locator('#category').selectOption('cities');
    const card=p.locator('#results article').filter({has:p.locator('h3 a[href="'+route+'"]')});await card.waitFor({state:'visible'});assert.equal(await card.count(),1);
    await card.locator('img').evaluate(x=>x.decode());
    const cardbox=await card.locator('img').boundingBox();assert.ok(cardbox.width<=width);
    assert.equal(await p.locator('#count').textContent(),lang==='fr'?'1 articles disponibles':'1 articoli disponibili');
    const response=await p.goto(root+lang+'/'+route,{waitUntil:'load'});assert.equal(response.status(),200);
    assert.equal(await p.locator('html').getAttribute('lang'),lang);
    assert.equal(await p.locator('h1').count(),1);
    assert.equal(await p.locator('meta[name="robots"]').getAttribute('content'),'index,follow');
    const alternates=await p.locator('link[rel="alternate"][hreflang]').evaluateAll(x=>x.map(z=>z.hreflang));assert.deepEqual(alternates.sort(),['es','fr','it','pt-BR'].sort());
    const fig=p.locator('.article-cover img');await fig.evaluate(x=>x.decode());
    const d=await p.evaluate(()=>({viewport:innerWidth,scrollWidth:document.documentElement.scrollWidth,images:[...document.images].filter(i=>!i.complete||!i.naturalWidth).length}));
    assert.equal(d.images,0);assert.ok(d.scrollWidth<=d.viewport);
    const note=await p.locator('aside.note').first().textContent();assert.match(note,/fictif|immaginaria/i);assert.match(note,/IA/);assert.match(note,/aucun entretien réel|non ci sono state interviste reali/);
    const other=lang==='fr'?'it':'fr';
    const link=p.locator('main > p[aria-label] a[hreflang="'+other+'"]');assert.equal(await link.count(),1);
    const href=await link.evaluate(a=>a.href);
    const resp=await p.request.get(href);assert.equal(resp.status(),200);
    assert.match(await resp.text(),new RegExp('<html lang="'+other+'"'));
    assert.equal(errors.length,0);
    results.push({width,lang,city,route,response:response.status(),homeSearch:true,image:true,localeSwitch:true,scrollWidth:d.scrollWidth,viewport:d.viewport,errors});
    await p.screenshot({path:'fr-it-qa/'+lang+'-'+city+'-'+width+'.png',animations:'disabled'});
    await p.goto(root+lang+'/',{waitUntil:'load'});
   }
 }
 await ctx.close();
 }
 }finally{await b.close()}
 fs.writeFileSync('fr-it-qa/results.json',JSON.stringify(results,null,2));console.log(JSON.stringify(results,null,2));console.log('PASS',results.length);
})().catch(e=>{console.error(e);process.exit(1)});
