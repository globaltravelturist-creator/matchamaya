"""Resolve existing Matcha Maya navigation links to their same-language editions.

Only exact manifest matches or manually reviewed aliases of confirmed 404s qualify.
The archived translation content and external citations remain unchanged.
"""
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit, unquote
from lxml import html
import json, os

HOST='matchainfluencer.blogspot.com'
def key(url):
    u=urlsplit(url)
    return unquote(u.path).rstrip('/') if u.scheme in ('http','https') and u.hostname==HOST else None
def rewrite(posts, policy_path):
    policy=json.loads(policy_path.read_text(encoding='utf8'))
    broken={key(item['url']):item for item in policy['confirmed_404']}
    aliases=policy['replacements']
    stats=Counter(); pages=set(); pairs=set(); reasons=Counter(); examples=[]
    for lang,items in posts.items():
        bykey={key(item['source']):item for item in items}
        for old,new in aliases.items():
            if old not in broken or new not in bykey:raise ValueError(f'Invalid alias {old} -> {new}')
        ids={k:set(html.fragment_fromstring(p['body'],create_parent='div').xpath('//@id')) for k,p in bykey.items()}
        for p in items:
            root=html.fragment_fromstring(p['body'],create_parent='div')
            changed=False
            for a in root.xpath('.//a[@href]'):
                original=a.get('href');u=urlsplit(original);k=key(original)
                if k is None or k=='':continue
                target=aliases.get(k,k)
                reason='verified_404_replacement' if k in aliases else 'exact_manifest_match'
                if target in bykey:
                    t=bykey[target]
                    # Keep the original's attribution, along with meaningful query parameters.
                    if (k==key(p['source']) and not u.fragment) or u.query:
                        stats['preserved_source_or_query']+=1;continue
                    if u.fragment and unquote(u.fragment) not in ids[target]:
                        stats['preserved_unresolved_fragment']+=1;continue
                    href=os.path.relpath(t['route'],Path(p['route']).parent).replace(os.sep,'/')
                    if u.fragment:href+='#'+u.fragment
                    a.set('href',href);a.set('data-original-href',original);a.attrib.pop('rel',None)
                    stats[reason]+=1;changed=True;pages.add(p['route'])
                    if t['route']!=p['route']:pairs.add((p['route'],t['route']))
                    if len(examples)<20:examples.append({'page':p['route'],'from':original,'to':href,'reason':reason})
                elif k in broken:
                    # There is no equivalent archived article. Keep the original text, not the dead clickable URL.
                    a.tag='span';a.attrib.pop('href');a.attrib.pop('rel',None);a.set('data-original-href',original)
                    a.set('class',(a.get('class','')+' legacy-link-unavailable').strip())
                    a.set('title','Enlace original no disponible' if lang=='es' else 'Link original indisponível')
                    stats['dead_links_unlinked_no_equivalent']+=1;reasons[original]+=1;changed=True;pages.add(p['route'])
            if changed:p['body']=''.join(html.tostring(e,encoding='unicode',method='html') for e in root)
    return {'counts':dict(stats),'modified_article_pages':len(pages),'unique_cross_article_pairs':len(pairs),'unlinked_no_equivalent':dict(reasons),'examples':examples,'verified_404_urls':len(broken),'legacy_url_mappings':len(aliases)}
