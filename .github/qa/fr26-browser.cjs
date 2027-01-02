const {chromium}=require('playwright'), assert=require('assert'), fs=require('fs');
const {groups,evidence}=JSON.parse(fs.readFileSync('.github/qa/fr26-paths.json','utf8'));
const origin='http://127.0.0.1:8769/matchamaya/', live='https://globaltravelturist-creator.github.io/matchamaya/';
const local=p=>origin+p.replace(/index\.html$/,'');
(async()=>{const b=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true,args:['--no-sandbox','--disable-dev-shm-usage']});
let totals={article:0,evidence:0,faq:0,card:0,filter:0,click:0,reciprocal:0};
for(let width of [390,1366]){
 let c=await b.newContext({viewport:{width,height:900}}), page=await c.newPage();
 let errs=[],failed=[];page.on('pageerror',e=>errs.push(e.message));page.on('response',r=>{if(r.url().startsWith(origin)&&r.status()>=400)failed.push(r.url())});await page.route('**/*',r=>r.request().url().startsWith(origin)?r.continue():r.abort());
 async function check(p,lang){
  const res=await page.goto(local(p),{waitUntil:'load'});assert.equal(res.status(),200,p);
  assert.equal((await page.locator('html').getAttribute('lang')).toLowerCase(),lang.toLowerCase());
  assert.equal(await page.locator('h1').count(),1);assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2),p+' overflow');
  assert.equal(await page.locator('meta[name=robots]').getAttribute('content'),'index,follow');
  for(const im of await page.locator('main img').all()){
   await im.scrollIntoViewIfNeeded();assert(await im.evaluate(async x=>{try{await x.decode();const b=x.getBoundingClientRect();return x.naturalWidth>0&&b.width<=innerWidth+2}catch{return false}}),p+' image');
  }
  for(const q of await page.locator('article details').all()){if(await q.getAttribute('open')===null)await q.locator('summary').click();assert(await q.locator('p').first().isVisible());totals.faq++;}
  assert.equal(errs.length,0,errs.join(';'));assert.equal(failed.length,0,failed.join(';'));
 }
 for(const group of groups){
   const targets=Object.fromEntries(Object.entries(group).map(([lang,p])=>[lang,live+p.replace(/index\.html$/,'')]));
   for(const [lang,p] of Object.entries(group)){
    if(['fr','it'].includes(lang)){await check(p,lang);totals.article++;}
    else{const res=await page.goto(local(p),{waitUntil:'load'});assert.equal(res.status(),200);}
    const got=Object.fromEntries(await page.locator('head link[rel=alternate]').evaluateAll(a=>a.map(x=>[x.hreflang,x.href])));
    assert.deepStrictEqual(got,targets,p);
    const sw=page.locator('p.fine[aria-label] a[hreflang]');assert.equal(await sw.count(),3);
    for(const a of await sw.all()){const href=await a.getAttribute('href'), u=new URL(href,page.url()).href;assert(Object.values(group).map(local).includes(u));assert.equal((await c.request.get(u)).status(),200);totals.reciprocal++;}
    if(['fr','it'].includes(lang)){
      const click=sw.first();let u=new URL(await click.getAttribute('href'),page.url()).href;await click.click();await page.waitForURL(u);assert.equal(await page.locator('h1').count(),1);totals.click++;
    }
   }
 }
 for(const p of evidence){await check(p,p.startsWith('fr/')?'fr':'it');totals.evidence++;}
 for(const lang of ['fr','it']){
  await page.goto(origin+lang+'/',{waitUntil:'load'});assert.equal(await page.locator('#results .editorial-card').count(),41);
  assert.equal(await page.locator('#count').innerText(),lang==='fr'?'41 articles disponibles':'41 articoli disponibili');
  const data=await page.locator('#results .editorial-card').evaluateAll(a=>a.map(e=>({title:e.querySelector('h3').textContent,href:e.querySelector('h3 a').getAttribute('href'),cat:e.dataset.category})));
  for(const item of data){
   await page.locator('#search').fill(item.title);const card=page.locator('#results .editorial-card').filter({has:page.locator('h3 a[href="'+item.href+'"]')});assert(await card.isVisible());
   const image=card.locator('img');await image.scrollIntoViewIfNeeded();assert(await image.evaluate(async e=>{try{await e.decode();const r=e.getBoundingClientRect(),c=e.closest('.editorial-card').getBoundingClientRect();return e.naturalWidth>0&&r.width<=c.width+2&&r.width<=innerWidth+2}catch{return false}}),item.title);totals.card++;
  }
  await page.locator('#search').fill('');
  for(const cat of ['cities','guides','editorial']){await page.selectOption('#category',cat);assert.equal(await page.locator('#results .editorial-card:visible').count(),data.filter(x=>x.cat===cat).length);totals.filter++;}
  await page.selectOption('#category','');assert.equal(await page.locator('#results .editorial-card:visible').count(),41);assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2));assert.equal(errs.length,0,errs.join(';'));assert.equal(failed.length,0,failed.join(';'));
 }
 await c.close();console.log('PASS viewport',width,JSON.stringify(totals));
}
console.log('TOTAL',JSON.stringify(totals));await b.close();})().catch(e=>{console.error(e);process.exit(1)});
