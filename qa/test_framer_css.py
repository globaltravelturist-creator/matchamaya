from pathlib import Path
import subprocess,time,json,sys,os
from playwright.sync_api import sync_playwright
r=Path('.').resolve()
# Recreate project subdirectory URL on local HTTP server.
srv=Path('/tmp/mm-framer-css-http');srv.mkdir(exist_ok=True);(srv/'matchamaya').symlink_to(r,target_is_directory=True) if not (srv/'matchamaya').exists() else None
server=subprocess.Popen([sys.executable,'-m','http.server','8765','--bind','127.0.0.1','--directory',str(srv)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
base='http://127.0.0.1:8765/matchamaya/'
screens=Path('qa-screens');screens.mkdir(exist_ok=True)
result=[]
try:
 with sync_playwright() as pw:
  br=pw.chromium.launch(args=['--no-sandbox','--disable-dev-shm-usage'])
  cases=[(l+'/',w,scheme) for l in ['es','pt-br','fr','it'] for w,scheme in [(1440,'light'),(810,'light'),(390,'light'),(320,'light'),(390,'dark')]]
  cases += [('',390,'light'),('es/articulos/2027/01/guia-matcha-kioto-uji-casas-te/',390,'light'),('pt-br/artigos/2026/12/caffeine-calculator-20-oz-matcha-latte/',390,'light'),('es/calculator/',390,'light'),('es/herramientas/proporcion-matcha-agua/',390,'light'),('fr/outils/carte-mondiale-matcha/',390,'light'),('it/ricette-matcha/',390,'light')]
  cases += [('es/recetas-matcha/matcha-latte-fresa/',390,'light'),('pt-br/receitas-matcha/matcha-latte-morango/',390,'light'),('pt-br/receitas-matcha/',390,'light'),('pt-br/ferramentas/comparador-precos-matcha/',390,'light')]
  for i,(path,w,scheme) in enumerate(cases):
   p=br.new_page(viewport={'width':w,'height':1100},color_scheme=scheme,reduced_motion='reduce')
   errors=[];fail=[]
   p.on('pageerror',lambda e:errors.append(str(e)))
   p.on('response',lambda res:fail.append([res.status,res.url]) if res.status>=400 and res.url.startswith(base) else None)
   p.goto(base+path,wait_until='load',timeout=25000);p.evaluate('document.fonts.ready')
   p.wait_for_timeout(120)
   dims=p.evaluate('''() => ({scroll:document.documentElement.scrollWidth, viewport:innerWidth, hero:!!document.querySelector('.editorial-lead'), font:document.fonts.check('700 24px "Matcha Serif"'), lead:document.querySelector('.editorial-lead-image img')?.naturalWidth??null, cards:document.querySelectorAll('#results .card').length})''')
   assert dims['scroll']<=w+1,(path,w,scheme,dims)
   assert not errors,(path,w,errors)
   assert not fail,(path,w,fail)
   assert dims['font'],(path,w,'local font')
   if dims['hero']:
    assert dims['lead'],(path,w,'hero photo')
    assert p.locator('.editorial-tools').count()==1
    q=p.locator('#search');assert q.count()==1
    q.fill('zzzz-no-match-xyz');p.wait_for_timeout(40)
    assert p.locator('#results .card:visible').count()==0
    q.fill('');p.wait_for_timeout(40)
    assert p.locator('#results .card:visible').count()==dims['cards']
    # Check that card art loads when brought into view, including the responsive source.
    first=p.locator('#results .card picture img').first
    first.scroll_into_view_if_needed();p.wait_for_timeout(200)
    assert first.evaluate('(e)=>e.complete&&e.naturalWidth>0'),(path,w,'card art')
    p.evaluate('window.scrollTo(0,0)')
   if path=='es/calculator/':
    p.locator('#grams').fill('4');p.locator('#servings').fill('2')
    assert '240' in p.locator('#calc-result').inner_text() and '280' in p.locator('#calc-result').inner_text(),p.locator('#calc-result').inner_text()
   if 'matcha-latte-fresa/' in path or 'matcha-latte-morango/' in path:
    assert p.locator('figure img').evaluate('(e)=>e.complete && e.naturalWidth>0'),path
   if path=='pt-br/receitas-matcha/':
    assert p.locator('#sem-batedor-passo-a-passo ol').count()==3
    p.locator('#sem-batedor summary').click(); assert p.locator('#sem-batedor').get_attribute('open') is not None
   if path=='pt-br/ferramentas/comparador-precos-matcha/':
    assert p.locator('#precos-brasil tbody tr').count()==4
    p.locator('#p1').fill('29.80');p.locator('#g1').fill('40')
    assert '74,50' in p.locator('#tool-result').inner_text(),p.locator('#tool-result').inner_text()
   if path in ('es/','pt-br/','fr/','it/') and (w,scheme) in [(1440,'light'),(390,'light'),(390,'dark')]:
    p.screenshot(path=str(screens/f"{path.strip('/')}-{w}-{scheme}.png"),full_page=False)
   result.append(dict(path=path,width=w,scheme=scheme,**dims))
   print(i+1,len(cases),path,w,scheme,'OK',flush=True);p.close()
  br.close()
finally:
 server.terminate()
Path('qa-results.json').write_text(json.dumps(result,indent=2))
print('PASS',len(result))
