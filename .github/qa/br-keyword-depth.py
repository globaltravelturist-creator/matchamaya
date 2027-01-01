from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from playwright.sync_api import sync_playwright
class Handler(SimpleHTTPRequestHandler):
 def translate_path(self, path): return super().translate_path(path.removeprefix('/matchamaya'))
 def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(Path('.').resolve())))
Thread(target=server.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{server.server_port}/matchamaya/'
with sync_playwright() as p:
 browser=p.chromium.launch(headless=True,args=['--no-sandbox'])
 for width in [390,1280]:
  page=browser.new_page(viewport={'width':width,'height':900}); errors=[]; bad=[]
  page.on('pageerror',lambda e:errors.append(str(e)));page.on('response',lambda r:bad.append(r.url) if r.status>=400 and r.url.startswith(base) else None)
  page.goto(base+'pt-br/receitas-matcha/',wait_until='networkidle')
  page.locator('a[href="#sem-batedor-passo-a-passo"]').first.click()
  assert page.locator('#sem-batedor-passo-a-passo ol').count()==3 and page.url.endswith('#sem-batedor-passo-a-passo')
  page.locator('#sem-batedor summary').click(); assert page.locator('#sem-batedor').get_attribute('open') is not None
  assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'hub overflow'
  print('PASS',width,'no-whisk navigation, three methods and FAQ')
  page.goto(base+'pt-br/ferramentas/comparador-precos-matcha/',wait_until='networkidle')
  assert page.locator('#precos-brasil tbody tr').count()==4
  page.locator('#p1').fill('29.80');page.locator('#g1').fill('40')
  page.locator('#p2').fill('59.90');page.locator('#g2').fill('70')
  page.locator('#p3').fill('119');page.locator('#g3').fill('30')
  page.locator('button[type=submit]').click(); out=page.locator('#tool-result').inner_text()
  assert all(x in out for x in ['74,50','85,57','396,67']),out
  assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),'price page overflow'
  assert not errors and not bad,(errors,bad)
  print('PASS',width,'calculator matches price table',out)
  page.close()
 browser.close()
server.shutdown()
