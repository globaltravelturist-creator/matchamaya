import json,statistics
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
 browser=p.chromium.launch(args=['--no-sandbox','--disable-dev-shm-usage'])
 for locale in ['es','pt-br']:
  page=browser.new_page(viewport={'width':390,'height':844},device_scale_factor=2.75,is_mobile=True,has_touch=True)
  page.add_init_script("""window.measurements=[];window.latestLCP=null;
  try{new PerformanceObserver(list=>{for(const e of list.getEntries())window.latestLCP={ms:e.startTime,url:e.url,element:e.element?.tagName,selector:e.element?.className,src:e.element?.currentSrc||null}}).observe({type:'largest-contentful-paint',buffered:true});}catch(e){}
  for (const typ of ['input','change']) document.addEventListener(typ,event=>{if(!['search','category'].includes(event.target.id))return;const t=performance.now(),id=event.target.id;queueMicrotask(()=>{const sync=performance.now()-t;requestAnimationFrame(()=>requestAnimationFrame(()=>window.measurements.push({target:id,type:typ,syncMs:sync,throughTwoFramesMs:performance.now()-t,visible:document.querySelectorAll('#results .card:not([hidden])').length})))})},true);
  """)
  c=page.context.new_cdp_session(page);c.send('Emulation.setCPUThrottlingRate',{'rate':4})
  page.goto('https://globaltravelturist-creator.github.io/matchamaya/'+locale+'/',wait_until='networkidle',timeout=60000)
  page.wait_for_timeout(600)
  hero=page.locator('.editorial-lead-image img').evaluate('(i)=>({src:i.currentSrc,w:i.naturalWidth,h:i.naturalHeight,renderWidth:i.getBoundingClientRect().width})')
  n=page.locator('#results .card').count()
  lcp=page.evaluate('window.latestLCP');assert n>=200 and hero['w']>0
  options=page.locator('#category option').evaluate_all('(els)=>els.map(e=>e.value).filter(Boolean)')
  for i in range(3):
   for q in ['matcha latte','']:
    page.locator('#search').fill(q);page.wait_for_timeout(180)
   page.locator('#category').select_option(options[0]);page.wait_for_timeout(180)
   page.locator('#category').select_option('');page.wait_for_timeout(180)
  m=page.evaluate('window.measurements');assert len(m)>=12 and page.locator('#results .card:visible').count()==n
  results={'locale':locale,'cards':n,'hero':hero,'lcp':lcp,'measurements':m,'medianSync':statistics.median(x['syncMs'] for x in m),'medianTwoFrame':statistics.median(x['throughTwoFramesMs'] for x in m),'maxTwoFrame':max(x['throughTwoFramesMs'] for x in m)}
  print('INTERACTION_RESULT '+json.dumps(results),flush=True)
  page.close()
 browser.close()
