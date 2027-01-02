const {chromium}=require('playwright');
(async()=>{const browser=await chromium.launch({headless:true,args:['--no-sandbox']});let total=0;
for(const size of [{width:390,height:844},{width:1366,height:768}]){
 const context=await browser.newContext({viewport:size});const page=await context.newPage();
 for(const [loc,slug,query] of [['es','articulos/2027/01/que-es-el-matcha/','qué es el matcha'],['pt-br','artigos/2027/01/matcha-em-po/','matcha em pó']]){
  const root='http://127.0.0.1:8769/matchamaya/'+loc+'/';
  await page.goto(root+slug);await page.locator('figure.article-cover img').waitFor();await page.locator('figure.article-cover img').evaluate(i=>i.decode());const details=await page.locator('details').first();await details.locator('summary').click();if(!(await details.getAttribute('open')!==null))throw Error('details');
  const dim=await page.evaluate(()=>({width:document.documentElement.scrollWidth,viewport:innerWidth,imgs:[...document.images].filter(i=>!i.complete||!i.naturalWidth).length}));if(dim.width>dim.viewport||dim.imgs)throw Error(JSON.stringify(dim));
  await page.screenshot({path:'/tmp/mm-beginner-'+loc+'-'+size.width+'.png',animations:'disabled'});console.log('ARTICLE',loc,size.width,dim);total++;
  await page.goto(root);await page.locator('#search').fill(query);await page.waitForTimeout(250);const chosen=page.locator('#results article').filter({has:page.locator('h3 a[href="'+slug+'"]')});if(!(await chosen.isVisible()))throw Error('new guide not found in search');await page.locator('#category').selectOption('guide');await page.waitForTimeout(150);if(!(await chosen.isVisible()))throw Error('guide filter');console.log('SEARCH',loc,size.width,'visible');total++;
 }
 await context.close();
}console.log('PASS',total);await browser.close()})().catch(e=>{console.error(e);process.exit(1)});
