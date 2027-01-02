const fs=require('fs'),assert=require('node:assert/strict'),{chromium}=require('playwright');
const root='http://127.0.0.1:8767/matchamaya/',items=require('./eight-cover-ratio-routes.json');
const routeMap={es:'herramientas/proporcion-matcha-agua/', 'pt-br':'ferramentas/proporcao-matcha-agua/',fr:'outils/proportion-matcha-eau/',it:'strumenti/proporzione-matcha-acqua/'};
const invalid={es:'Revisa los valores y sus límites.','pt-br':'Confira os valores e seus limites.',fr:'Vérifiez les valeurs saisies.',it:'Controlla i valori inseriti.'};
const bind=p=>{let errors=[],bad=[];p.on('pageerror',e=>errors.push(String(e)));p.on('response',r=>{if(r.status()>=400&&r.url().startsWith(root))bad.push([r.status(),r.url()])});return{errors,bad}};
const noOverflow=async p=>{const d=await p.evaluate(()=>({viewport:innerWidth,scrollWidth:document.documentElement.scrollWidth}));assert.ok(d.scrollWidth<=d.viewport,JSON.stringify(d));return d};
const checkImg=async(img,stem,allowed)=>{await img.scrollIntoViewIfNeeded();await img.evaluate(e=>e.decode());const v=await img.evaluate(e=>({currentSrc:e.currentSrc,naturalWidth:e.naturalWidth,w:e.getBoundingClientRect().width,alt:e.alt,src:e.getAttribute('src')}));assert.ok(v.naturalWidth>0&&v.alt&&v.src.endsWith('.svg'));assert.ok(allowed.some(x=>v.currentSrc.endsWith('/'+stem+x)),JSON.stringify(v));return v};
async function ratio(page,lang,width){
 const out=page.locator('#tool-result');assert.equal(await out.getAttribute('aria-live'),'polite');
 const put=async(g,w,n)=>{await page.locator('#grams').fill(g);await page.locator('#water').fill(w);await page.locator('#servings').fill(n);return (await out.textContent()).trim()};
 // Native number fields use dot input in ES/PT; FR/IT text fields accept either local comma or dot.
 const loc=lang==='es'?'es':lang==='pt-br'?'pt-BR':lang==='fr'?'fr-FR':'it-IT';
 const comma=lang==='fr'||lang==='it';const normal=await put('2','60','2');const n=(v,d=2)=>new Intl.NumberFormat(loc,{maximumFractionDigits:d,...(!comma?{minimumFractionDigits:d}:{})}).format(v);
 assert.ok(normal.includes('1 g : '+n(30,1)+' ml'),normal);assert.ok(normal.includes(n(4,1)+' g + '+n(120,1)+' ml'),normal);assert.ok(normal.includes(n(100*2/60,2)+' g / 100 ml'),normal);
 const tiny=await put(comma?'0,01':'0.01','5000','1');assert.ok(tiny.includes('0,01 g +'),tiny);assert.ok(tiny.includes('0,0002 g / 100 ml'),tiny);assert.ok(!tiny.includes('0,0 g +'),tiny);
 const smallwater=await put('100',comma?'0,1':'0.1','1');assert.ok(smallwater.includes('1 g : 0,001 ml'),smallwater);
 const frac=await put('2','60','1.5');assert.equal(frac,invalid[lang]);const zero=await put('0','60','1');assert.equal(zero,invalid[lang]);
 const bad=await put('','60','1');assert.equal(bad,invalid[lang]);
 let localized;
 if(comma){localized=await put('1,5','60,5','2');assert.ok(localized.includes('3 g + 121 ml'),localized);}
 else{localized=await put('1.5','60.5','2');assert.ok(localized.includes('3,0 g + 121,0 ml'),localized);}
 const final=await put('2','60','2');assert.equal(final,normal);
 return {normal,tiny,smallwater,frac,zero,bad,localized,ariaLive:true,d:await noOverflow(page)};
}
(async()=>{const b=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true,args:['--no-sandbox','--disable-dev-shm-usage']});let results=[];fs.mkdirSync('eight-cover-ratio-qa',{recursive:true});
try {for(const width of [390,1366]){for(const lang of Object.keys(routeMap)){
 const ctx=await b.newContext({viewport:{width,height:844},deviceScaleFactor:1});
 const tracks=items.filter(x=>x.route.startsWith(lang+'/'));
 for(const {route,stem} of tracks){const p=await ctx.newPage(),e=bind(p);assert.equal((await p.goto(root+route,{waitUntil:'load'})).status(),200);const fig=p.locator('figure.article-cover picture img');assert.equal(await fig.count(),1);const cap=await p.locator('figure.article-cover figcaption').textContent();assert.match(cap,/IA|AI/);const v=await checkImg(fig,stem,width===390?['-480.webp']:['.webp','-800.webp']);assert.ok(v.w<=width);const d=await noOverflow(p);assert.deepEqual(e.errors,[]);assert.deepEqual(e.bad,[]);results.push({type:'article',route,width,v,d});await p.close();}
 const home=await ctx.newPage(),e=bind(home);assert.equal((await home.goto(root+lang+'/',{waitUntil:'load'})).status(),200);const expected=['es','pt-br'].includes(lang)?201:8;assert.equal(await home.locator('#results>.card').count(),expected);
 for(const {route,stem} of tracks){const rel=route.slice(lang.length+1);const card=home.locator('#results>.card').filter({has:home.locator('h3 a[href="'+rel+'"]')});assert.equal(await card.count(),1,rel);const v=await checkImg(card.locator('picture img'),stem,['-480.webp','-800.webp','.webp']);assert.ok(v.w<=width);assert.equal((await home.request.get(await card.locator('h3 a').evaluate(a=>a.href))).status(),200);results.push({type:'card',route,width,v,d:await noOverflow(home)});}
 assert.deepEqual(e.errors,[]);assert.deepEqual(e.bad,[]);await home.close();
 const tool=await ctx.newPage(),te=bind(tool);assert.equal((await tool.goto(root+lang+'/'+routeMap[lang],{waitUntil:'load'})).status(),200);const evidence=await ratio(tool,lang,width);assert.deepEqual(te.errors,[]);assert.deepEqual(te.bad,[]);results.push({type:'ratio',lang,width,evidence});await tool.screenshot({path:'eight-cover-ratio-qa/ratio-'+lang+'-'+width+'.png',animations:'disabled'});await tool.close();await ctx.close();
 }}}finally{await b.close()}
 fs.writeFileSync('eight-cover-ratio-qa/results.json',JSON.stringify(results,null,2));console.log(JSON.stringify(results));console.log('PASS',results.length);assert.equal(results.length,88);
})().catch(e=>{console.error(e);process.exit(1)});
