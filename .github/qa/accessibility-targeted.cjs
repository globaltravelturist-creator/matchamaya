const fs=require('fs');
const assert=require('assert/strict');
const {chromium}=require('playwright');
const results='lighthouse-results';
const target=process.env.TARGET;
const label=process.env.LABEL;
const kind=process.env.KIND;
const checks=['heading-order','target-size','td-has-header','th-has-data-cells','empty-table-header','errors-in-console'];
function summary(){
 const report={label,baseline:null,patched:null};
 for(const [phase,key] of [['before','baseline'],['after','patched']]){
  const d=JSON.parse(fs.readFileSync(results+'/'+phase+'.json'));
  report[key]={version:d.lighthouseVersion,agent:d.userAgent,categories:Object.fromEntries(Object.entries(d.categories).map(([k,v])=>[k,v.score])),checks:Object.fromEntries(checks.map(k=>[k,{score:d.audits[k]?.score??null,items:d.audits[k]?.details?.items?.map(i=>({selector:i.node?.selector,reason:i.node?.explanation,source:i.sourceLocation?.url}))??[]}]))};
 }
 console.log(JSON.stringify(report,null,2));fs.writeFileSync(results+'/summary.json',JSON.stringify(report,null,2));
}
async function browser(){
 const b=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true,args:['--no-sandbox','--disable-dev-shm-usage']});
 const outcomes=[];
 try{
 for(const width of [390,1366]){
 const ctx=await b.newContext({viewport:{width,height:844}});
 const p=await ctx.newPage();
 const errors=[];p.on('pageerror',e=>errors.push(String(e)));
 const requests=[];p.on('response',r=>{if(r.status()>=400)requests.push({status:r.status(),url:r.url()})});
 await p.goto('http://127.0.0.1:8766/matchamaya/'+target,{waitUntil:'load'});
 if(kind==='price'){
  const icon=await p.locator('link[rel="icon"]').getAttribute('href');
  assert.equal(icon,'../../../assets/logo.svg');
  const url=await p.locator('link[rel="icon"]').evaluate(x=>x.href);
  const resp=await p.request.get(url);assert.equal(resp.status(),200);
  assert.match(await resp.text(),/<svg[\s>]/);
  const before=await p.locator('#tool-result').textContent();
  await p.locator('#p1').fill('1');await p.locator('#g1').fill('100');await p.locator('#name1').fill('A11Y_TEST');await p.locator('button[type="submit"]').click();
  const after=await p.locator('#tool-result').textContent();assert.notEqual(before,after);assert.ok(after.startsWith('A11Y_TEST:'));assert.match(after,/1[,.]00/);
  outcomes.push({width,icon:resp.status(),before,after,errors,requests});
 }else{
  const data=await p.evaluate(()=>{
   const h=[...document.querySelectorAll('h1,h2,h3,h4,h5,h6')].map(x=>Number(x.tagName[1]));
   const headings=h.every((v,i)=>i===0||v<=h[i-1]+1);
   const rows=[...document.querySelectorAll('.article-body table tr')].filter(x=>x.querySelector('td'));
   const rowHeaders=rows.every(x=>x.firstElementChild.matches('th[scope="row"]'));
   const targets=[...document.querySelectorAll('.article-shell .note > ul > li > a')].map(x=>({text:x.textContent,width:x.getBoundingClientRect().width,height:x.getBoundingClientRect().height}));
   return {headings,rowHeaders,rowCount:rows.length,targets,scrollWidth:document.documentElement.scrollWidth,viewport:innerWidth};
  });
  assert.ok(data.headings);assert.ok(data.rowHeaders);assert.ok(data.targets.length>0);assert.ok(data.targets.every(x=>x.width>=24&&x.height>=24));
  outcomes.push({width,...data,errors,requests});
 }
 assert.equal(errors.length,0);
 await ctx.close();
 }
 } finally {await b.close();}
 console.log(JSON.stringify(outcomes,null,2));fs.writeFileSync(results+'/browser.json',JSON.stringify(outcomes,null,2));
}
if(process.argv[2]==='summary')summary();else browser().catch(e=>{console.error(e);process.exit(1)});
