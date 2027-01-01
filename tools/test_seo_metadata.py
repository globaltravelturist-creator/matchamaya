"""Validate localized metadata, canonical clusters and truthful review schema."""
import argparse,json,re
from pathlib import Path
from urllib.parse import urlsplit,unquote
from collections import Counter,defaultdict
from lxml import html
from seo_metadata import BASE,canonical_url
a=argparse.ArgumentParser();a.add_argument('--site',type=Path,default=Path('site'));a.add_argument('--report',type=Path,default=Path('seo/localized-metadata-report.json'));a=a.parse_args()
site=a.site.resolve();report=json.loads(a.report.read_text());docs={};counts=Counter();alts={};metadata=defaultdict(set);all_desc=defaultdict(set)
for f in site.rglob('*.html'):
    path=str(f.relative_to(site));d=html.fromstring(f.read_bytes());docs[path]=d
    assert d.xpath('//meta[@name="robots" and contains(@content,"noindex")]'),path
    t=d.xpath('string(//title)').strip();desc=d.xpath('string(//head/meta[@name="description"]/@content)').strip()
    assert t and desc,path
    assert not any(x in t+desc for x in ('⁇','&amp;','&quot;')),path
    c=d.xpath('//link[@rel="canonical"]/@href');assert len(c)==1 and c[0].startswith(BASE),path
    counts['canonical_tags']+=1
    if c==[canonical_url(path)]:counts['self_canonical']+=1
    else:counts['preferred_duplicate_canonical']+=1
    alt={n.get('hreflang'):n.get('href') for n in d.xpath('//head/link[@rel="alternate" and @hreflang]')}
    assert all(u.startswith(BASE) for u in alt.values()),path
    alts[path]=alt;counts['hreflang_tags']+=len(alt)
    data=d.xpath('//head/script[@type="application/ld+json"]');assert len(data)==1,path
    graph=json.loads(data[0].text)['@graph'];types=Counter(n['@type'] for n in graph)
    assert types['Organization']==types['WebSite']==1,path
    assert not any(n.get('@type') in ('Review','AggregateRating','Person') for n in graph),path
    assert not any('datePublished' in n or 'dateModified' in n for n in graph),path
    for n in graph:
      if n['@type']=='Article':
        counts['article_schema']+=1
        assert n['headline']+' | Matcha Maya'==t and n['description']==desc and n['publisher']['@id']==BASE+'#publisher',path
        assert n['image']['url'].startswith(BASE+'assets/illustrations/'),path
        img=site/unquote(n['image']['url'][len(BASE):]);assert img.is_file(),path
      elif n['@type']=='BreadcrumbList':
        counts['breadcrumb_schema']+=1
        assert n['itemListElement'][-1]['item']==c[0],path
    counts['jsonld_pages']+=1
    if '/articulos/' in path or '/artigos/' in path:
        lang=path.split('/')[0];assert t not in metadata[lang] and desc not in all_desc[lang],path
        metadata[lang].add(t);all_desc[lang].add(desc)
        assert len(d.xpath('//main//h1'))==1,path
        assert d.xpath('string(//main//h1)')+' | Matcha Maya'==t,path
        if c!=[canonical_url(path)]:
            assert not alt and not types['Article'] and d.xpath('//*[contains(@class,"duplicate-notice")]'),path
        elif d.xpath('//*[contains(@class,"content-review-hold")]'):
            assert not types['Article'],path
            counts['content_hold']+=1
        else:assert types['Article']==1,path
def route(u):return unquote(u[len(BASE):])+'index.html'
for path,cluster in alts.items():
    for code,u in cluster.items():
        target=route(u);assert target in docs,(path,target)
        assert alts[target]==cluster,(path,target,cluster,alts[target])
        assert docs[target].xpath('//link[@rel="canonical"]/@href')==[u],target
    if cluster:counts['reciprocal_pages']+=1
assert len(docs)==427 and counts['canonical_tags']==427 and counts['preferred_duplicate_canonical']==6
assert counts['content_hold']==4 and counts['article_schema']==410
assert len(metadata['es'])==len(metadata['pt-br'])==210 and len(all_desc['es'])==len(all_desc['pt-br'])==210
assert not (site/'sitemap.xml').exists() and not (site/'image-sitemap.xml').exists()
print(dict(counts))
