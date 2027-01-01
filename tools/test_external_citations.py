"""Verify narrow citation-language policy and preservation of original link attributes."""
import argparse,json
from collections import Counter
from pathlib import Path
from lxml import html
p=argparse.ArgumentParser()
p.add_argument('--site',type=Path,default=Path('site'));p.add_argument('--policy',type=Path,default=Path('seo/external-citation-policy.json'));a=p.parse_args()
policy=json.loads(a.policy.read_text());report=json.loads((a.policy.parent/'external-citation-report.json').read_text())
allowed={v[lang]['url'] for v in policy['sources'].values() for lang in ('es','pt-br')}
assert all(v[lang]['language'] in ('es','pt') for v in policy['sources'].values() for lang in ('es','pt-br'))
counts=Counter()
for f in a.site.rglob('*.html'):
    doc=html.fromstring(f.read_bytes())
    for block in doc.xpath('//aside[contains(concat(" ",normalize-space(@class)," ")," external-citations ")]'):
        hrefs=block.xpath('.//a/@href')
        assert len(hrefs)==len(set(hrefs)) and all(h in allowed for h in hrefs),f
        for link in block.xpath('.//a'):
            assert link.get('hreflang') in ('es','pt') and link.get('href','').startswith('https://'),f
        counts['supplemental_links']+=len(hrefs);counts['supplemented_pages']+=1
    for link in doc.xpath('//div[@class="article-body"]//a[@data-original-citation-href]'):
        original=link.get('data-original-citation-href')
        assert original in policy['replacements'] and link.get('href')==policy['replacements'][original]['url'],f
        assert link.get('hreflang') in ('es','pt'),f
        counts['repaired_external_instances']+=1
    counts['original_nofollow']+=len(doc.xpath('//div[@class="article-body"]//a[contains(concat(" ",normalize-space(@rel)," ")," nofollow ")]'))
    assert not set(policy['replacements'])&set(doc.xpath('//a/@href')),f
assert counts['original_nofollow']==report['counts']['original_nofollow_preserved']==60
assert counts['supplemental_links']==report['counts']['supplemental_article_links']+report['counts']['calculator_supplemental_links']
assert counts['repaired_external_instances']==report['counts']['repaired_external_instances']
print(dict(counts))
