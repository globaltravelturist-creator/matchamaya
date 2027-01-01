import csv,json,tempfile
from pathlib import Path
from lxml import etree
from build_sitemap import production,review,SITEMAP,XHTML,IMAGE
with tempfile.TemporaryDirectory() as t:
 r=Path(t);base='https://matchamaya.example/'
 rows=[]
 for l in ('es','pt-br'):
  path=f'{l}/index.html';p=r/path;p.parent.mkdir()
  (p.parent/'cover.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" width="1" height="1"/>')
  p.write_text(f'<html lang="{l}"><head><title>Matcha Maya</title><meta name="description" content="A reviewed tea guide"><link rel="canonical" href="{base+l}/"><link rel="alternate" hreflang="es" href="{base}es/"><link rel="alternate" hreflang="pt-BR" href="{base}pt-br/"></head><body>Example only.<figure class="article-cover"><img src="cover.svg" alt="Example cover"></figure></body></html>')
  rows.append({'route':path,'locale':l,'type':'article','source_url':'https://example.com/original','approved_for_indexing':'true','quality_review':'passed','rights_and_disclosure_review':'passed','lastmod':'','lastmod_verified_significant':'false'})
 approvals=r/'approvals.csv'
 with approvals.open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 o=r/'sitemap.xml';result=production(r,base,approvals,o,test=True);assert result['urls']==2 and result['image_urls']==2
 tree=etree.parse(o);ns={'s':SITEMAP,'x':XHTML,'i':IMAGE}
 assert len(tree.xpath('//s:url',namespaces=ns))==2 and len(tree.xpath('//x:link',namespaces=ns))==4
 assert len(tree.xpath('//i:image/i:loc',namespaces=ns))==2
 assert len(etree.parse(r/'image-sitemap.xml').xpath('//i:image/i:loc',namespaces=ns))==2
 assert len(tree.xpath('//s:lastmod',namespaces=ns))==0
 assert len(tree.xpath('//s:priority|//s:changefreq',namespaces=ns))==0
 # Fail closed when a localized version remains noindex, canonical is wrong, or alternate is not approved.
 p=r/'pt-br/index.html';original=p.read_text();p.write_text(original.replace('<head>','<head><meta name="robots" content="noindex">'))
 try:production(r,base,approvals,o,test=True);raise AssertionError('noindex accepted')
 except ValueError as e:assert 'Noindex' in str(e)
 p.write_text(original.replace(f'rel="canonical" href="{base}pt-br/"',f'rel="canonical" href="{base}es/"'))
 try:production(r,base,approvals,o,test=True);raise AssertionError('wrong canonical accepted')
 except ValueError as e:assert 'self-canonical' in str(e)
 p.write_text(original)
 with approvals.open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerow(rows[0])
 try:production(r,base,approvals,o,test=True);raise AssertionError('unapproved hreflang accepted')
 except ValueError as e:assert 'Hreflang targets' in str(e)
 print('PASS: valid reciprocal XML; excludes noindex, inconsistent canonical and unapproved alternates; no synthetic lastmod.')
