const fs=require('fs');const assert=require('assert/strict');const {chromium}=require('playwright');
const root='http://127.0.0.1:8768/matchamaya/';const langs=['es','pt-br','fr','it'];
(async()=>{const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true,args:['--no-sandbox','--disable-dev-shm-usage']});const results=[];fs.mkdirSync('editorial-transparency-qa',{recursive:true});
try{for(const width of [390,1366]){
 const ctx=await browser.newContext({viewport:{width,height:844}});const p=await ctx.newPage();const errors=[];p.on('pageerror',e=>errors.push(String(e)));
 await p.goto(root,{waitUntil:'load'});const rootdim=await p.evaluate(()=>({viewport:innerWidth,scrollWidth:document.documentElement.scrollWidth}));
 assert.equal(rootdim.viewport,rootdim.scrollWidth);assert.equal(await p.locator('main p[aria-label^="Transparencia editorial"] a').count(),4);assert.equal(await p.locator('.language-cards a').count(),4);
 results.push({page:'root',width,links:4,...rootdim,errors:[...errors]});await p.screenshot({path:'editorial-transparency-qa/root-'+width+'.png',animations:'disabled'});
 for(const lang of langs){
  await p.goto(root,{waitUntil:'load'});const link=p.locator('main p[aria-label^="Transparencia editorial"] a[href="'+lang+'/about/"]');await link.waitFor();
  if(!await link.isVisible())throw Error('missing root link '+lang);
  const resp=await p.goto(await link.evaluate(a=>a.href),{waitUntil:'load'});assert.equal(resp.status(),200);
  assert.equal((await p.locator('html').getAttribute('lang')).toLowerCase(),lang);assert.equal(await p.locator('h1').count(),1);assert.equal(await p.locator('main h2').count(),5);
  assert.equal(await p.locator('link[rel="alternate"][hreflang]').count(),4);
  assert.equal(await p.locator('meta[name="robots"]').getAttribute('content'),'index,follow');
  const note=await p.locator('main .note').first().textContent();assert.match(note,/fictici|fictícias|fictifs|immaginari/i);assert.match(note,/Luna Caju/);
  const dims=await p.evaluate(()=>({viewport:innerWidth,scrollWidth:document.documentElement.scrollWidth,missingImage:[...document.images].filter(x=>!x.complete||!x.naturalWidth).length}));
  assert.equal(dims.viewport,dims.scrollWidth);assert.equal(dims.missingImage,0);
  const hrefs=await p.locator('main a').evaluateAll(a=>[...new Set(a.map(x=>x.href).filter(x=>x.startsWith('http://127.0.0.1:8768/matchamaya/')))]);
  for(const h of hrefs){const r=await p.request.get(h);assert.equal(r.status(),200,h)}
  assert.equal(errors.length,0);
  results.push({page:lang+'/about/',width,links:hrefs.length,response:resp.status(),...dims,errors:[...errors]});await p.screenshot({path:'editorial-transparency-qa/'+lang+'-'+width+'.png',animations:'disabled',fullPage:true});
 }
 await ctx.close();
}}finally{await browser.close()}fs.writeFileSync('editorial-transparency-qa/results.json',JSON.stringify(results,null,2));console.log(JSON.stringify(results,null,2));console.log('PASS',results.length);
})().catch(e=>{console.error(e);process.exit(1)});
