"""Explicit editorial citation additions and reviewed external URL fixes.

Preserves original translation drafts, attribution and the noindex review posture.
New links are supplemental references, not a claim-level verification badge.
"""
import html as h
import json
from collections import Counter
from urllib.parse import urlsplit
from lxml import html

def esc(s):return h.escape(str(s),quote=True)
def load_policy(path):return json.loads(path.read_text(encoding='utf8'))

def citation_block(policy,ids,note,locale,existing=()):
    existing=set(existing);used=set();links=[]
    for id in ids:
        item=policy['sources'][id][locale];url=item['url']
        if url in existing or url in used:continue
        if urlsplit(url).scheme!='https' or item['language'] not in ('es','pt'):raise ValueError('Invalid citation source '+url)
        used.add(url)
        links.append(f'<li><a href="{esc(url)}" rel="noopener noreferrer" hreflang="{esc(item["language"])}">{esc(item["label"])}</a></li>')
    if not links:return '',0
    heading='Referencias complementarias' if locale=='es' else 'Referências complementares'
    block=f'<aside class="note external-citations" aria-label="{heading}"><h2>{heading}</h2><p>{esc(note[locale])}</p><ul>{"".join(links)}</ul></aside>'
    return block,len(links)

def improve(posts,policy):
    stats=Counter();changed=set();supplemented=set();examples=[]
    fixes=policy['replacements'];dead=set(policy['dead_unlink'])
    for lang,items in posts.items():
        for p in items:
            doc=html.fragment_fromstring(p['body'],create_parent='div')
            slug=urlsplit(p['source']).path.split('/')[-1].removesuffix('.html')
            key=p['route'];edited=False
            for a in doc.xpath('.//a[@href]'):
                old=a.get('href')
                if 'nofollow' in (a.get('rel') or '').split():stats['original_nofollow_preserved']+=1
                if old in fixes:
                    f=fixes[old];new=f['url']
                    if urlsplit(new).scheme!='https':raise ValueError('Invalid replacement '+new)
                    a.set('data-original-citation-href',old);a.set('href',new);a.set('hreflang',f['language'])
                    # Preserve the article's original anchor text, but use an accurate
                    # descriptive label rather than a visibly obsolete URL/site name.
                    if not len(a) and a.text:
                        a.set('data-original-label',a.text);a.text=f[lang]
                    else:a.set('title',f[lang])
                    stats['repaired_external_instances']+=1;edited=True
                    examples.append({'page':key,'old':old,'new':new})
                elif old in dead:
                    a.tag='span';a.attrib.pop('href');a.attrib.pop('rel',None)
                    a.set('data-original-citation-href',old);a.set('class',(a.get('class','')+' citation-unavailable').strip())
                    a.set('title','Referencia original no disponible' if lang=='es' else 'Referência original indisponível')
                    # Visible note rather than passing a dead citation off as a live source.
                    a.tail=(' [referencia no disponible]' if lang=='es' else ' [referência indisponível]')+(a.tail or '')
                    stats['dead_external_unlinked_instances']+=1;edited=True
                    examples.append({'page':key,'old':old,'new':None})
            if edited:
                p['body']=''.join(html.tostring(el,encoding='unicode',method='html') for el in doc);changed.add(key)
            ids=policy['articles'].get(slug,[])
            block,count=citation_block(policy,ids,policy['notes'].get(slug,{}),lang,doc.xpath('.//a/@href'))
            p['citations']=block
            if count:stats['supplemental_article_links']+=count;supplemented.add(key)
    stats['repaired_or_unlinked_article_pages']=len(changed)
    stats['supplemented_article_pages']=len(supplemented)
    return {'counts':dict(stats),'supplemental_source_ids':len(policy['sources']),'replacement_urls':len(fixes),'unlinked_urls':len(dead),'examples':examples[:100]}
