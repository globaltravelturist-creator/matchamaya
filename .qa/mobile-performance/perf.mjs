import lighthouse from 'lighthouse';
import { chromium } from 'playwright';
import { spawn } from 'node:child_process';
import fs from 'node:fs';
const rows=[];
for(let round=0;round<2;round++){
 for (const lang of ['es','pt-br']){
  for(const variant of (round%2?['candidate','baseline']:['baseline','candidate'])){
   const profile=fs.mkdtempSync('/tmp/mm-lh-prof-');
   const proc=spawn(chromium.executablePath(),['--headless','--no-sandbox','--disable-dev-shm-usage','--remote-debugging-port=9222','--user-data-dir='+profile,'about:blank'],{stdio:'ignore'});
   try{
    for(let i=0;i<100;i++){try {if((await fetch('http://127.0.0.1:9222/json/version')).ok)break;}catch{}await new Promise(r=>setTimeout(r,150));}
    const result=await lighthouse('http://127.0.0.1:8769/'+variant+'/matchamaya/'+lang+'/',{port:9222,logLevel:'error',onlyCategories:['performance'],output:'json',formFactor:'mobile'},{extends:'lighthouse:default'});
    const l=result.lhr,a=l.audits;
    if(l.runtimeError)throw Error(JSON.stringify(l.runtimeError));
    const row={round,lang,variant,score:l.categories.performance.score*100,LCP:a['largest-contentful-paint'].numericValue,TBT:a['total-blocking-time'].numericValue,CLS:a['cumulative-layout-shift'].numericValue,SI:a['speed-index'].numericValue,FCP:a['first-contentful-paint'].numericValue,main:a['mainthread-work-breakdown'].numericValue,style:a['mainthread-work-breakdown'].details.items.find(x=>x.group==='styleLayout')?.duration};
    rows.push(row);console.log('METRIC',JSON.stringify(row));fs.writeFileSync('/tmp/mm-perf-results.json',JSON.stringify(rows,null,2));
   } finally {proc.kill();await new Promise(r=>setTimeout(r,900));fs.rmSync(profile,{recursive:true,force:true});}
  }
 }
}
