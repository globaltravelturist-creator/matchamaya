const fs=require('fs'),assert=require('assert/strict'),{chromium}=require('playwright');
const root='http://127.0.0.1:8767/matchamaya/',pub='https://globaltravelturist-creator.github.io/matchamaya/';
const cases=require('./inventory-japan-ordering-cases.json');
(async()=>{const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true,args:['--no-sandbox','--disable-dev-shm-usage']});fs.mkdirSync('evidence-qa',{recursive:true});const results=[],failures=[];let jobs=cases.flatMap(item=>[390,1366].map(width=>({item,width})));
async function test({item,width}){
 const c=await browser.newContext({viewport:{width,height:844}});const p=await c.newPage(),errors=[],missing=[],external=[];
 try{
 p.on('pageerror',e=>errors.push(String(e)));p.on('response',r=>{if(r.url().startsWith(root)&&r.status()>=400)missing.push([r.url(),r.status()])});p.on('request',r=>{if(!r.url().startsWith(root)&&!r.url().startsWith('data:'))external.push(r.url())});
 await p.route('**/*',r=>r.request().url().startsWith(root)||r.request().url().startsWith('data:')?r.continue():r.abort());
 const res=await p.goto(root+item.path,{waitUntil:'domcontentloaded'});assert.equal(res.status(),200);
 assert.equal(await p.locator('meta[name="robots"]').getAttribute('content'),'index,follow');assert.equal(await p.locator('link[rel=canonical]').getAttribute('href'),pub+item.path);
 assert.equal(await p.locator('h1').count(),1);assert.equal(await p.locator('html').getAttribute('lang'),item.path.startsWith('es/')?'es':'pt-br');
 const alt=await p.locator('link[rel=alternate][hreflang]').evaluateAll(xs=>xs.map(x=>x.href));assert.deepEqual(alt,item.alternates);
 for(const u of alt){const r=await p.request.get(root+u.slice(pub.length));assert.equal(r.status(),200);assert.ok((await r.text()).includes(pub+item.path));}
 for(const d of await p.locator('details').all()){if(!await d.evaluate(x=>x.open))await d.locator('summary').first().click();}
 for(const [href,n] of Object.entries(item.sources)){const cnt=await p.locator('a').evaluateAll((xs,h)=>xs.filter(x=>x.getAttribute('href')===h&&x.getClientRects().length>0).length,href);assert.ok(cnt>=n,'source not visible '+href);}
 const article=p.locator('.article-body'),body=await article.textContent();
 assert.equal(await p.locator('td.jp').count(),8);assert.equal(await p.locator('table tr').count(),13);assert.equal(await p.locator('details[open]').count(),8);
 assert.deepEqual(await p.locator('td.jp').allTextContents(),['抹茶をください','薄茶をください','濃茶をください','抹茶ラテをください','アイスで','ホットで','おすすめは何ですか？','ありがとうございました']);
 assert.equal(await p.locator('span[lang="ja"]').textContent(),'写真を撮ってもいいですか？');
 assert.match(body,/2 g/);assert.match(body,/60 ml/);assert.match(body,/4 g/);assert.match(body,/30 ml/);assert.match(body,/Osusume wa nan desu ka/);
 assert.ok(!/tea enferma|corazón hundido|Ossume|fourth afundado|brazir|Suciado|Sussurrado/.test(body));
 const imgs=[];for(const im of await p.locator('img').all()){const raw=await im.getAttribute('src');if(raw&&raw.startsWith('https://')){assert.ok(item.external.includes(raw));continue;}await im.scrollIntoViewIfNeeded();await im.evaluate(i=>Promise.race([i.decode(),new Promise((_,rej)=>setTimeout(()=>rej(Error('image decode '+i.src)),10000))]));imgs.push(await im.evaluate(i=>i.naturalWidth));}
 const dims=await p.evaluate(()=>({viewport:innerWidth,scroll:document.documentElement.scrollWidth}));assert.ok(dims.scroll<=dims.viewport,JSON.stringify(dims));assert.deepEqual(errors,[]);assert.deepEqual(missing,[]);assert.ok(external.every(x=>item.external.includes(x)));
 results.push({path:item.path,width,images:imgs.length,sources:Object.keys(item.sources).length,alternates:alt.length,dims});
 }catch(e){failures.push({path:item.path,width,error:String(e),missing,errors,external});}finally{await c.close();}
}
try{await Promise.all(Array.from({length:4},async()=>{while(jobs.length)await test(jobs.shift());}));}finally{await browser.close();fs.writeFileSync('evidence-qa/results.json',JSON.stringify({results,failures},null,2));console.log(JSON.stringify({passed:results.length,failures,localImages:results.reduce((n,x)=>n+x.images,0),sourceChecks:results.reduce((n,x)=>n+x.sources,0)},null,2));}
assert.equal(failures.length,0);assert.equal(results.length,4);console.log('PASS 4')})().catch(e=>{console.error(e);process.exit(1)});
