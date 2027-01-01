import json,threading,time,statistics,argparse
from pathlib import Path
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from functools import partial
from playwright.sync_api import sync_playwright
parser=argparse.ArgumentParser();parser.add_argument('--site',type=Path,default=Path('site'));parser.add_argument('--chromium',type=Path);parser.add_argument('--report',type=Path,default=Path('seo/mobile-performance-review.json'));args=parser.parse_args()
root=args.site.resolve()
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{server.server_port}/'
testpages=['es/','pt-br/','es/articulos/2026/12/slow-travel-in-brazil-fortaleza/','pt-br/artigos/2026/12/caffeine-calculator-20-oz-matcha-latte/','es/calculator/','pt-br/calculator/']
results=[]
with sync_playwright() as p:
 browser=p.chromium.launch(**({'executable_path':str(args.chromium.resolve())} if args.chromium else {}),args=['--no-sandbox'])
 for route in testpages:
  for run in range(2):
   ctx=browser.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True,locale='es' if route.startswith('es') else 'pt-BR')
   page=ctx.new_page();blocked=[]
   def scope(r):
    if r.request.url.startswith(base):r.continue_()
    else:blocked.append(r.request.resource_type);r.abort()
   page.route('**/*',scope)
   session=ctx.new_cdp_session(page);session.send('Network.enable')
   session.send('Network.emulateNetworkConditions',{'offline':False,'latency':150,'downloadThroughput':200000,'uploadThroughput':90000,'connectionType':'cellular3g'})
   session.send('Emulation.setCPUThrottlingRate',{'rate':4})
   page.add_init_script("""window.mmPerf={lcp:0,cls:0}; new PerformanceObserver(list=>{for(const e of list.getEntries())window.mmPerf.lcp=e.startTime}).observe({type:'largest-contentful-paint',buffered:true});new PerformanceObserver(list=>{for(const e of list.getEntries())if(!e.hadRecentInput)window.mmPerf.cls+=e.value}).observe({type:'layout-shift',buffered:true});""")
   page.goto(base+route,wait_until='networkidle',timeout=35000);page.wait_for_timeout(650)
   v=page.evaluate("""()=>{const n=performance.getEntriesByType('navigation')[0];const r=performance.getEntriesByType('resource'); return {lcp_ms:Math.round(mmPerf.lcp),cls:+mmPerf.cls.toFixed(4),domcontentloaded_ms:Math.round(n.domContentLoadedEventEnd),load_ms:Math.round(n.loadEventEnd),transfer_bytes:n.transferSize+r.reduce((a,e)=>a+e.transferSize,0),resources:r.length,viewport:innerWidth,document_width:document.documentElement.scrollWidth,images:[...document.images].filter(i=>i.getAttribute('src')&&i.complete&&i.naturalWidth===0).length}}""")
   if route in ('es/','pt-br/'):
    page.locator('#search').fill('Fortaleza');page.wait_for_timeout(150)
    v['search_results']=page.locator('#results article:not([hidden])').count()
   if 'calculator/' in route:
    page.locator('#grams').fill('3');page.locator('#servings').fill('2');page.locator('#estimate').click()
    v['calculator_result']=page.locator('#calc-result').inner_text()
   v['blocked_offsite_requests']=len(blocked);v['route']=route;v['run']=run+1
   results.append(v);print(route,run+1,v,flush=True);ctx.close()
 browser.close()
server.shutdown()
summary=[]
for route in testpages:
 rows=[r for r in results if r['route']==route]
 summary.append({'route':route,'median_lcp_ms':round(statistics.median(r['lcp_ms'] for r in rows)),'max_cls':max(r['cls'] for r in rows),'median_load_ms':round(statistics.median(r['load_ms'] for r in rows)),'transfer_bytes':round(statistics.median(r['transfer_bytes'] for r in rows)),'no_horizontal_overflow':all(r['document_width']==r['viewport'] for r in rows),'offsite_requests_blocked':sum(r['blocked_offsite_requests'] for r in rows)})
report={'method':'Local Chromium mobile simulation, 390×844 viewport, four-times CPU throttle, 150 ms latency, 1.6 Mbps download; two runs per route; offsite requests blocked to isolate local build. Not field Core Web Vitals or production measurements.','runs':results,'summary':summary}
args.report.write_text(json.dumps(report,ensure_ascii=False,indent=2))
