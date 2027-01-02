const fs=require('fs');
const d=JSON.parse(fs.readFileSync(process.argv[2],'utf8')); if(d.runtimeError) throw new Error(JSON.stringify(d.runtimeError));
const a=d.audits; const metric=(k)=>a[k]?{value:a[k].numericValue??null,unit:a[k].numericUnit??null,display:a[k].displayValue??null}:null;
const scores=Object.fromEntries(Object.entries(d.categories).map(([k,v])=>[k,v.score===null?null:Math.round(v.score*100)]));
const failedAcc=d.categories.accessibility.auditRefs.map(x=>a[x.id]).filter(x=>x&&x.score!==null&&x.score<1).map(x=>({id:x.id,title:x.title,display:x.displayValue??null})).slice(0,10);
const failedSEO=d.categories.seo.auditRefs.map(x=>a[x.id]).filter(x=>x&&x.score!==null&&x.score<1).map(x=>({id:x.id,title:x.title})).slice(0,8);
const opportunities=Object.values(a).filter(x=>x.details?.overallSavingsMs>0||x.details?.overallSavingsBytes>0).sort((x,y)=>(y.details.overallSavingsMs||0)-(x.details.overallSavingsMs||0)).slice(0,6).map(x=>({id:x.id,title:x.title,ms:x.details.overallSavingsMs??null,bytes:x.details.overallSavingsBytes??null}));
const summary={label:process.argv[3],url:d.finalDisplayedUrl||d.finalUrl,version:d.lighthouseVersion,formFactor:d.configSettings.formFactor,throttling:d.configSettings.throttlingMethod,scores,metrics:Object.fromEntries(['first-contentful-paint','largest-contentful-paint','total-blocking-time','cumulative-layout-shift','speed-index','server-response-time','total-byte-weight'].map(k=>[k,metric(k)])),failedAcc,failedSEO,opportunities};
console.log('AUDIT_RESULT '+JSON.stringify(summary));