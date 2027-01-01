from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from threading import Thread
from playwright.sync_api import sync_playwright
root=Path('.').resolve()
class Handler(SimpleHTTPRequestHandler):
 def translate_path(self,path):
  return super().translate_path(path.removeprefix('/matchamaya'))
 def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{server.server_port}/matchamaya/'
with sync_playwright() as p:
 browser=p.chromium.launch(headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
 for lang,hub,recipe,faq in [('es','recetas-matcha','matcha-latte-fresa','sin-batidor'),('pt-br','receitas-matcha','matcha-latte-morango','sem-batedor')]:
  for width in (390,1280):
   page=browser.new_page(viewport={'width':width,'height':900},device_scale_factor=1)
   errors=[]; failures=[]
   page.on('pageerror',lambda e:errors.append(str(e)))
   page.on('response',lambda res: failures.append((res.status,res.url)) if res.status>=400 and res.url.startswith(base) else None)
   page.goto(base+lang+'/'+hub+'/',wait_until='networkidle')
   assert page.locator('h1').count()==1
   assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),('hub overflow',lang,width)
   page.locator('#'+faq+' summary').click()
   assert page.locator('#'+faq).get_attribute('open') is not None
   page.locator('a[href="'+recipe+'/"]').first.click()
   page.wait_for_load_state('networkidle')
   assert page.url.endswith(recipe+'/')
   assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),('recipe overflow',lang,width)
   assert page.locator('figure img').evaluate('(e)=>e.complete && e.naturalWidth>0')
   assert page.locator('main h1').count()==1
   assert not errors and not failures,(errors,failures)
   print('PASS',lang,width,'hub navigation, expanded FAQ, recipe art, no overflow or JS errors',page.locator('figure img').evaluate('(e)=>e.currentSrc'))
   page.screenshot(path=f'/tmp/mm-strawberry-{lang}-{width}.png',full_page=False)
   page.close()
 browser.close()
server.shutdown()
