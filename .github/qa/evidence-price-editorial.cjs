const fs=require('fs'),assert=require('assert/strict'),{chromium}=require('playwright');
const root='http://127.0.0.1:8767/matchamaya/';
const routes=[];
for(const [loc,cat,tool,beg] of [['es','articulos','herramientas/comparador-precios-matcha/','que-es-el-matcha'],['pt-br','artigos','ferramentas/comparador-precos-matcha/','matcha-em-po']]){
 routes.push([loc,tool,'price'],[loc,cat+'/2026/07/matcha-in-norway-fjords-northern-lights/','norway'],[loc,cat+'/2027/01/'+beg+'/','image']);
 for(const slug of ['matcha-names-decoded-usucha-koicha','travel-matcha-kit-guide-how-to-pack','why-is-matcha-so-expensive-farm-to-cup'])routes.push([loc,cat+'/2026/12/'+slug+'/','image']);
}
(async()=>{const b=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true,args:['--no-sandbox','--disable-dev-shm-usage']});let results=[];fs.mkdirSync('consolidated-qa',{recursive:true});
try{for(const width of [390,1366]){const ctx=await b.newContext({viewport:{width,height:844},deviceScaleFactor:1});for(const [lang,route,kind] of routes){let errors=[],bad=[];let p=await ctx.newPage();p.on('pageerror',e=>errors.push(String(e)));p.on('response',r=>{if(r.status()>=400&&r.url().includes('/matchamaya/'))bad.push([r.status(),r.url()])});const response=await p.goto(root+lang+'/'+route,{waitUntil:'load'});assert.equal(response.status(),200);assert.equal(await p.locator('h1').count(),1);
let evidence={};
if(kind==='image'){
 const fig=p.locator('.editorial-support-image img');assert.equal(await fig.count(),1);await fig.scrollIntoViewIfNeeded();await fig.evaluate(x=>x.decode());evidence=await fig.evaluate(i=>({currentSrc:i.currentSrc,natural:i.naturalWidth,w:i.getBoundingClientRect().width,alt:i.alt,srcset:i.srcset}));assert.ok(evidence.natural>0);assert.ok(evidence.w<=width);assert.ok(evidence.alt&&evidence.srcset.includes('480w')&&evidence.srcset.includes('1248w'));assert.ok(evidence.currentSrc.includes('/assets/editorial/'));assert.match(evidence.currentSrc,width===390?/-480\.webp$/ : /-(800|1248)\.webp$/);
}else if(kind==='price'){
 await p.locator('#currency').selectOption('USD');for(const [id,v] of Object.entries({name1:'Alpha',p1:'10',g1:'50',rate1:'2',name2:'Beta',p2:'15',g2:'100',rate2:'1',name3:'Gamma',p3:'30',g3:'100',rate3:'0.5'}))await p.locator('#'+id).fill(v);
 await p.locator('button[type=submit]').click();const output=await p.locator('#tool-result').textContent();const expected=lang==='es'?'es':'pt-BR';const cash=v=>new Intl.NumberFormat(expected,{style:'currency',currency:'USD'}).format(v);assert.equal(output,'Beta: '+cash(15)+' / 100 g · Gamma: '+cash(15)+' / 100 g · Alpha: '+cash(40)+' / 100 g');evidence={output};
}else{
 assert.equal(await p.locator('th[scope=row]').count(),4);assert.equal(await p.locator('table').filter({has:p.locator('th[scope=row]')}).locator('th[scope=col]').count(),3);assert.equal(await p.locator('a[href="https://doi.org/10.1093/sleep/zsae230"]').count(),1);assert.equal(await p.locator('a[href="https://www.efsa.europa.eu/es/topics/topic/caffeine"]').count(),1);evidence={rows:4,headings:3};
}
const d=await p.evaluate(()=>({viewport:innerWidth,scrollWidth:document.documentElement.scrollWidth}));assert.ok(d.scrollWidth<=d.viewport,JSON.stringify({route,width,d}));assert.equal(errors.length,0);assert.equal(bad.length,0);results.push({lang,kind,route,width,status:response.status(),evidence,d,errors,bad});await p.screenshot({path:'consolidated-qa/'+lang+'-'+route.split('/').filter(Boolean).pop()+'-'+width+'.png',animations:'disabled'});await p.close();}await ctx.close();}}finally{await b.close();}fs.writeFileSync('consolidated-qa/results.json',JSON.stringify(results,null,2));console.log(JSON.stringify(results,null,2));console.log('PASS',results.length);})().catch(e=>{console.error(e);process.exit(1)})
