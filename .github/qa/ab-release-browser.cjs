const fs=require('fs');const assert=require('assert/strict');const {chromium}=require('playwright');
const data=JSON.parse(fs.readFileSync('.github/qa/ab-release-routes.json','utf8'));
const results=[];
async function inspect(browser,width,port,record,phase){
 const ctx=await browser.newContext({viewport:{width,height:844},deviceScaleFactor:1});
 const page=await ctx.newPage();const errors=[],bad=[];
 page.on('pageerror',e=>errors.push(String(e)));
 page.on('response',r=>{if(r.url().startsWith('http://127.0.0.1:')&&r.status()>=400)bad.push({url:r.url(),status:r.status()})});
 await page.route('**/*',route=>route.request().url().startsWith('http://127.0.0.1:')?route.continue():route.abort());
 try{
 const relative=record.path.replace(/index\.html$/,'');const address='http://127.0.0.1:'+port+'/matchamaya/'+relative;
 const res=await page.goto(address,{waitUntil:'load',timeout:30000});
 assert.equal(res.status(),200);
 await page.locator('main').waitFor({state:'visible'});
 await page.evaluate(async()=>{for(const img of document.images)img.loading='eager';await Promise.race([Promise.allSettled([...document.images].map(x=>x.decode())),new Promise(r=>setTimeout(r,5000))]);});
 const actual=await page.evaluate(()=>({h1:[...document.querySelectorAll('h1')].map(x=>x.textContent.trim()),title:document.title,canonical:document.querySelector('link[rel="canonical"]')?.getAttribute('href'),viewport:innerWidth,scrollWidth:document.documentElement.scrollWidth,mainText:document.querySelector('main')?.innerText.length??0,images:[...document.images].filter(x=>x.src.startsWith(location.origin)).map(x=>({url:x.getAttribute('src'),loaded:x.complete&&x.naturalWidth>0})),links:document.querySelectorAll('main a').length,htmlLang:document.documentElement.lang}));
 assert.equal(actual.h1.length,1);assert.equal(actual.h1[0],(phase==='before'?record.h1_before:record.h1_after).trim());assert.equal(actual.title,(phase==='before'?record.title_before:record.title_after).trim());assert.equal(actual.canonical,record.url);assert.ok(actual.mainText>300);assert.ok(actual.images.length>=1);
 assert.deepEqual(bad,[]);assert.deepEqual(errors,[]);assert.ok(actual.images.every(x=>x.loaded),JSON.stringify(actual.images));
 return {...actual,errors,bad};
 }finally {await ctx.close();}
}
(async()=>{const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true,args:['--no-sandbox','--disable-dev-shm-usage']});try{
 for(const record of data.changed){for(const width of [390,1366]){
 const before=await inspect(browser,width,8765,record,'before');const after=await inspect(browser,width,8766,record,'after');
 assert.ok(after.scrollWidth<=before.scrollWidth+1,'new horizontal overflow '+record.path+' '+width+': '+before.scrollWidth+' -> '+after.scrollWidth);
 assert.equal(after.images.length,before.images.length);assert.ok(after.links>=before.links);
 results.push({path:record.path,width,before,after,pass:true}); 
 console.log(JSON.stringify({path:record.path,width,pass:true,beforeWidth:before.scrollWidth,afterWidth:after.scrollWidth,images:after.images.length}));
 }} 
 assert.equal(results.length,30);
 }finally{await browser.close();fs.mkdirSync('ab-browser-results',{recursive:true});fs.writeFileSync('ab-browser-results/summary.json',JSON.stringify({cases:results.length,passed:results.filter(x=>x.pass).length,results},null,2));}
})().catch(e=>{console.error(e);process.exit(1);});