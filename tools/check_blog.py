#!/usr/bin/env python3
"""Validate the generated review build's routes, anchors and publication guard."""
import argparse, json
from pathlib import Path
from urllib.parse import urlsplit,unquote
from lxml import html
p=argparse.ArgumentParser();p.add_argument('--site',type=Path,default=Path('site'));a=p.parse_args();root=a.site.resolve()
bad=[];anchors=[];scripts=[];metadata=[];external=0
pages=list(root.rglob('*.html'))
ids_by_page={p:set(html.fromstring(p.read_bytes()).xpath('//@id | //a/@name')) for p in pages}
for path in pages:
 d=html.fromstring(path.read_bytes());relative=str(path.relative_to(root))
 if not d.xpath('//meta[@name="robots" and contains(@content,"noindex")]'):metadata.append(relative)
 ids=set(d.xpath('//@id'))|set(d.xpath('//a/@name'))
 for e in d.xpath('//script'):
  if e.get('type')=='application/ld+json' and not e.get('src'):
   try:json.loads(e.text or '')
   except (ValueError,TypeError):scripts.append(relative)
  elif not (e.get('src') or '').endswith('assets/matcha.js'):scripts.append(relative)
 for v in d.xpath('//@href|//@src'):
  if not v:continue
  s=urlsplit(v)
  if s.scheme or s.netloc:external+=1;continue
  if not s.path:
   if s.fragment and s.fragment not in ids:anchors.append((relative,v))
   continue
  f=(path.parent/unquote(s.path)).resolve()
  if f.is_dir():f=f/'index.html'
  if not f.exists():bad.append((relative,v))
  elif s.fragment and f in ids_by_page and unquote(s.fragment) not in ids_by_page[f]:anchors.append((relative,v))
inventory=json.loads((root/'preview-inventory.json').read_text())
assert len(inventory['routes'])==len(set(inventory['routes']))==420
assert len(pages)==427 and all((root/r).is_file() for r in inventory['routes'])
for language in ('es','pt-br'):
 d=html.fromstring((root/language/'index.html').read_bytes());assert len(d.xpath('//*[@id="results"]//article'))==210
report={'html_pages':len(pages),'localized_articles':len(inventory['routes']),'broken_local_paths':bad,'broken_in_page_anchors':anchors,'missing_noindex':metadata,'untrusted_scripts':scripts,'external_url_references_not_live_checked':external}
print(json.dumps(report,indent=2));assert not (bad or anchors or scripts or metadata)
