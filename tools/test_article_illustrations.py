"""Verify each localized article has a distinct accessible original SVG."""
import argparse,hashlib,json
from pathlib import Path
from lxml import etree,html
from build_blog import credential_url
a=argparse.ArgumentParser();a.add_argument('--site',type=Path,default=Path('site'));a.add_argument('--report',type=Path,default=Path('seo/article-illustrations-report.json'));a=a.parse_args()
root=a.site.resolve();r=json.loads(a.report.read_text());items=r['images_by_article']
seen=set();alts=set();titles=set();paths=set()
for item in items:
 page=root/item['article'];target=root/item['image']
 assert page.is_file() and target.is_file(),item
 d=html.fromstring(page.read_bytes());nodes=d.xpath('//figure[@class="article-cover"]/img')
 assert len(nodes)==1,item
 img=nodes[0];assert (page.parent/img.get('src')).resolve()==target
 assert img.get('alt')==item['alt'] and img.get('title')==item['title'] and img.get('width')=='1200' and img.get('height')=='675'
 assert d.xpath('//html/@lang')==[item['lang']]
 assert bool(d.xpath('//figure[@class="article-cover"]/figcaption/text()'))
 data=target.read_bytes();sha=hashlib.sha256(data).hexdigest();assert sha==item['sha256'] and sha not in seen
 seen.add(sha);paths.add(target);alts.add(img.get('alt'));titles.add(img.get('title'))
 svg=etree.fromstring(data)
 ns={'s':'http://www.w3.org/2000/svg'}
 assert svg.xpath('s:title/text()',namespaces=ns)==[item['title']]
 assert svg.xpath('s:desc/text()',namespaces=ns)==[item['alt']]
 assert svg.get('viewBox')=='0 0 1200 675' and not svg.xpath('//*[local-name()="script" or local-name()="foreignObject"]')
 assert not svg.xpath('//@href | //@*[local-name()="href"]')
 assert target.stat().st_size<30000
for page in root.rglob('*.html'):
    d=html.fromstring(page.read_bytes())
    assert not any(credential_url(v) for v in d.xpath('//@src | //@href | //@srcset')), page
assert len(items)==len(seen)==len(alts)==len(titles)==len(paths)==420
assert set(paths)==set(root.glob('assets/illustrations/*/*.svg'))
print({'article_images':len(paths),'distinct_sha256':len(seen),'unique_alt':len(alts),'unique_title':len(titles),'total_bytes':r['total_bytes']})
