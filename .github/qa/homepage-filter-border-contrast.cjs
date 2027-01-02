const fs=require('fs'),assert=require('assert/strict'),{chromium}=require('playwright');
const base='http://127.0.0.1:8767/matchamaya/';
const expected={es:201,'pt-br':201,fr:8,it:8};
const c=(s)=>s.match(/[\d.]+/g).map(Number).slice(0,3);
const lum=(rgb)=>c(rgb).map(v=>{v/=255;return v<=0.04045?v/12.92:((v+0.055)/1.055)**2.4}).reduce((t,v,i)=>t+v*[.2126,.7152,.0722][i],0);
const ratio=(a,b)=>(Math.max(lum(a),lum(b))+.05)/(Math.min(lum(a),lum(b))+.05);
(async()=>{const b=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true,args:['--no-sandbox','--disable-dev-shm-usage']});let results=[];fs.mkdirSync('contrast-qa',{recursive:true});
try{for(const width of [390,1366])for(const mode of ['light','dark']){
 const ctx=await b.newContext({viewport:{width,height:844},colorScheme:mode});
 for(const lang of Object.keys(expected)){
 const p=await ctx.newPage();const errors=[],bad=[];p.on('pageerror',e=>errors.push(String(e)));p.on('response',r=>{if(r.status()>=400&&r.url().includes('/matchamaya/'))bad.push([r.status(),r.url()])});
 const response=await p.goto(base+lang+'/',{waitUntil:'load'});assert.equal(response.status(),200);
 const cards=p.locator('#results article');assert.equal(await cards.count(),expected[lang]);assert.equal(await cards.filter({visible:true}).count(),expected[lang]);
 const search=p.locator('#search'),filter=p.locator('#category');const controls=[];
 for(const control of [search,filter]){
  const colors=await control.evaluate(e=>{const s=getComputedStyle(e);return {border:s.borderTopColor,bg:s.backgroundColor,body:getComputedStyle(document.body).backgroundColor,width:s.borderTopWidth};});
  const wanted=mode==='light'?'rgb(116, 131, 111)':'rgb(166, 180, 163)';assert.equal(colors.border,wanted);assert.ok(parseFloat(colors.width)>=1);colors.innerContrast=ratio(colors.border,colors.bg);colors.outerContrast=ratio(colors.border,colors.body);assert.ok(colors.innerContrast>=3&&colors.outerContrast>=3,JSON.stringify(colors));controls.push(colors);
 }
 let reached=false;for(let i=0;i<60;i++){await p.keyboard.press('Tab');if(await search.evaluate(x=>document.activeElement===x)){reached=true;break;}}assert.ok(reached,'keyboard did not reach search');
 const focus=await search.evaluate(e=>{const s=getComputedStyle(e);return {visible:e.matches(':focus-visible'),style:s.outlineStyle,width:s.outlineWidth,color:s.outlineColor};});assert.ok(focus.visible&&focus.style!=='none'&&parseFloat(focus.width)>0);
 const first=cards.first(),title=await first.locator('h3 a').textContent();await p.keyboard.type(title.trim());assert.ok(await first.isVisible());const filtered=await cards.filter({visible:true}).count();assert.ok(filtered>=1&&filtered<expected[lang]);
 await p.keyboard.press('Control+A');await p.keyboard.press('Backspace');assert.equal(await cards.filter({visible:true}).count(),expected[lang]);await p.keyboard.press('Tab');assert.ok(await filter.evaluate(x=>document.activeElement===x&&x.matches(':focus-visible')));const filterFocus=await filter.evaluate(e=>({style:getComputedStyle(e).outlineStyle,width:getComputedStyle(e).outlineWidth}));assert.ok(filterFocus.style!=='none'&&parseFloat(filterFocus.width)>0);
 const category=await first.getAttribute('data-category');const expectedFilter=await cards.evaluateAll((els,cat)=>els.filter(x=>x.dataset.category===cat).length,category);await filter.selectOption(category);assert.equal(await cards.filter({visible:true}).count(),expectedFilter);await filter.selectOption('');assert.equal(await cards.filter({visible:true}).count(),expected[lang]);
 const d=await p.evaluate(()=>({vw:innerWidth,sw:document.documentElement.scrollWidth}));assert.ok(d.sw<=d.vw,JSON.stringify({lang,mode,width,d}));assert.equal(errors.length,0);assert.equal(bad.length,0);results.push({lang,width,mode,cards:expected[lang],filtered,expectedFilter,controls,focus,filterFocus,d,errors,bad});await p.screenshot({path:'contrast-qa/'+lang+'-'+mode+'-'+width+'.png',animations:'disabled'});await p.close();
 }await ctx.close();
}}finally{await b.close();}fs.writeFileSync('contrast-qa/results.json',JSON.stringify(results,null,2));console.log(JSON.stringify(results,null,2));console.log('PASS',results.length);
})().catch(e=>{console.error(e);process.exit(1)})
