"""Regression checks for the generated link migration."""
from pathlib import Path
from lxml import html
from urllib.parse import urlsplit, unquote
from collections import Counter
import json, argparse
p=argparse.ArgumentParser()
p.add_argument('--site',type=Path,default=Path('site'))
p.add_argument('--policy',type=Path,default=Path('seo/legacy-link-policy.json'))
a=p.parse_args()
root=a.site.resolve()
policy=json.loads(a.policy.read_text())
dead={r['url'] for r in policy['confirmed_404']}
counts=Counter()
for f in root.rglob('*.html'):
    route=f.relative_to(root)
    if 'articulos' not in route.parts and 'artigos' not in route.parts:continue
    doc=html.fromstring(f.read_bytes())
    body=doc.xpath('//div[@class="article-body"]')[0]
    for node in body.xpath('.//*[@data-original-href]'):
        old=node.get('data-original-href');href=node.get('href')
        if href:
            u=urlsplit(href)
            assert not (u.scheme or u.netloc)
            t=(f.parent/unquote(u.path)).resolve()
            assert t.is_file() and t.relative_to(root).parts[0]==route.parts[0], (route,href)
            if u.fragment:
                assert unquote(u.fragment) in html.fromstring(t.read_bytes()).xpath('//@id'),(route,href)
            counts['same_language_links']+=1
        else:
            assert old in dead and node.tag=='span', (route,old)
            counts['unlinked_dead_links']+=1
    assert not dead.intersection(body.xpath('.//a/@href')), route
    counts['article_pages']+=1
assert counts['article_pages']==420 and counts['same_language_links']>9000
print(dict(counts))
