const { chromium } = require('playwright');
const assert=require('node:assert/strict');
(async()=>{
const browser=await chromium.launch({headless:true,args:['--no-sandbox']});
const base='http://127.0.0.1:8769/';
for(const size of [{width:390,height:844},{width:1366,height:768}]){
 for(const lang of ['es','pt-br','fr','it']){
  const snapshots=[];
  for(const variant of ['baseline','candidate']){
   const page=await browser.newPage({viewport:size,colorScheme:'dark'});
   const errors=[];page.on('pageerror',e=>errors.push(e.message));
   await page.goto(base+variant+'/matchamaya/'+lang+'/');const cards=page.locator('#results>.card');
   const n=await cards.count();assert.equal(n,['es','pt-br'].includes(lang)?201:4);
   const title=await cards.first().locator('h3').innerText();
   const query=lang==='es'?'qué es el matcha':lang==='pt-br'?'matcha em pó':title.slice(0,12);
   const read=async()=>await page.evaluate(()=>({count:document.querySelector('#count').textContent, empty:document.querySelector('#empty').hidden, matches:[...document.querySelectorAll('#results>.card:not([hidden]) h3 a')].map(a=>a.getAttribute('href'))}));
   const states=[await read()];
   for(const q of [query,query.normalize('NFD').replace(/[\u0300-\u036f]/g,''),'zz-no-query-98','matcha','']){
    await page.locator('#search').fill(q);states.push(await read());
   }
   const options=await page.locator('#category option').evaluateAll(els=>els.map(e=>e.value));
   for(const c of options){await page.locator('#category').selectOption(c);states.push(await read());await page.locator('#search').fill('matcha');states.push(await read());await page.locator('#search').fill('');}
   await page.locator('#category').selectOption('');
   const before=await page.evaluate(()=>({width:document.documentElement.scrollWidth,viewport:innerWidth,cv:getComputedStyle(document.querySelector('#results>.card')).contentVisibility}));
   assert.equal(before.width,before.viewport);assert.equal(before.cv,variant==='candidate'&&size.width<=530&&['es','pt-br'].includes(lang)?'auto':'visible');
   // A deeply offscreen link must focus, render, and retain its full label.
   const deep=cards.last().locator('h3 a');const expected=await deep.textContent();await deep.focus();await deep.scrollIntoViewIfNeeded();
   await page.waitForTimeout(600);
   assert.equal(await deep.evaluate(el=>document.activeElement===el),true);
   assert.equal(await deep.innerText(),expected.trim());assert.ok(await deep.isVisible());
   assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),size.width);
   assert.deepEqual(errors,[]);snapshots.push(states);await page.close();
  }
  assert.deepEqual(snapshots[0],snapshots[1]);console.log('PASS search category count keyboard focus dark viewport',lang,size.width,snapshots[0].length);
 }
}
for(const variant of ['baseline','candidate']){
 const ctx=await browser.newContext({javaScriptEnabled:false,viewport:{width:390,height:844}});
 const p=await ctx.newPage();await p.goto(base+variant+'/matchamaya/es/');
 assert.equal(await p.locator('#results>.card:not([hidden])').count(),201);await p.locator('#results>.card:last-child h3 a').scrollIntoViewIfNeeded();assert.ok(await p.locator('#results>.card:last-child h3 a').isVisible());await ctx.close();
}
console.log('PASS all 201 cards native without JS');await browser.close();
})().catch(e=>{console.error(e);process.exit(1)});
