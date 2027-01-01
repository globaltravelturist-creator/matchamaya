#!/usr/bin/env python3
"""Read-only content guard; no auto-rewrites, no site publication."""
import argparse, collections, json, re, sys
from pathlib import Path
from urllib.parse import urlsplit, unquote
from datetime import date
from lxml import html

HERE=Path(__file__).resolve().parent
SPEC=json.loads((HERE/'content_spec.json').read_text(encoding='utf-8'))
BAD={v:chr(int(v[2:],16)) for v in SPEC['forbidden_codepoints'] if re.fullmatch(r'U\+[0-9A-Fa-f]{4,6}',v)}
if len(BAD)!=len(SPEC['forbidden_codepoints']):raise ValueError('Invalid or empty configured codepoint')
EXP=re.compile(r"\b(?:mi viaje personal|minha viagem pessoal|my personal journey|he pasado los últimos años|passei os últimos anos|tu influenciador de IA trotamundos|he estado en casas de té|estive em casas de chá|visité|visitei|probé|provei|he probado|eu tentei|recuerdo estar sentado|lembro-me de estar sentado|he sido atrapado antes|eu já fui pego antes|j'ai visité|je suis allé|ho visitato|sono andato)\b",re.I)
CONTEXT=re.compile(r"(?i)\b(?:no|não|non|ni|né|pas|jamais|nunca|fictici[oa]|fictício|fictif|immaginari[oa]|borrador|rascunho|précédent|precedente|anterior|remov|elimin|supprim|quote|cit[ae]|testemunho|divulgación|reivindicação|reclamación|documenta|afirmação)\b")
AI=re.compile(r"(?i)(?:personaj[ea]|personagem|personnage|personaggio|persona).{0,100}(?:\bIA\b|\bAI\b|inteligencia artificial|inteligência artificial|intelligence artificielle|intelligenza artificiale)")
def normalize(txt): return ' '.join(txt.split())
def result(check,status,evidence):return {'check':check,'status':status,'evidence':evidence}
def source_guard(root):
    output=[]
    for p in sorted(root.rglob('*')):
        if not p.is_file() or p.suffix.lower() not in {'.md','.html','.json'}:continue
        text=p.read_text(encoding='utf-8')
        counts={name:text.count(c) for name,c in BAD.items() if c and c in text}
        if counts:output.append({'path':str(p.relative_to(root)),'status':'FAIL','codepoints':counts})
    return output
def page_type(p):
    parts=p.parts
    if any(v in parts for v in ('tools','herramientas','ferramentas','outils','strumenti','calculator')):return 'tool'
    if 'about' in parts:return 'about'
    if any(v in parts for v in ('articles','articulos','artigos','articoli')):
        if any(x in p.as_posix() for x in ['the-matcha-nomad','why-i-created','behind-scenes']):return 'explainer'
        return 'guide'
    return 'hub'
def inspect(p,root,pack=None,override=None):
    raw=p.read_text(encoding='utf-8');d=html.fromstring(raw);lang=d.get('lang','')
    body=d.xpath('//div[contains(concat(" ",normalize-space(@class)," ")," article-body ")]') or d.xpath('//main') or [d]
    t=normalize(body[0].text_content());full=normalize(d.text_content());typ=override or page_type(p.relative_to(root))
    title=d.xpath('string(//title)').strip();unbrand=re.sub(r'\s*\|\s*Matcha Maya\s*$','',title)
    desc=d.xpath('string(//meta[@name="description"]/@content)').strip()
    chars={name:raw.count(c) for name,c in BAD.items() if c and c in raw}
    double=[x for x in SPEC['double_escape_patterns'] if x in raw]
    words=len(re.findall(r'\b[^\W\d_]+(?:[-’\'][^\W\d_]+)*\b',t,re.UNICODE))
    checks=[result('encoding.codepoints','FAIL' if chars else 'PASS',chars),result('encoding.double_escape','REVIEW' if double else 'PASS',double)]
    markers=[x for x in SPEC['evidence_markers'] if '[['+x in t]
    checks.append(result('evidence.unresolved_markers','FAIL' if markers else 'PASS',markers))
    checks.append(result('structure.h1','PASS' if len(d.xpath('//h1'))==1 else 'FAIL',len(d.xpath('//h1'))))
    canon=d.xpath('//link[@rel="canonical"]/@href');checks.append(result('seo.canonical','PASS' if len(canon)==1 else 'FAIL',canon))
    checks.append(result('title.length','PASS' if 0<len(unbrand)<=60 else 'REVIEW',{'characters_without_brand':len(unbrand),'title':title}))
    checks.append(result('description.length','PASS' if 110<=len(desc)<=155 else 'REVIEW',len(desc)))
    threshold=SPEC['page_depth_guidance_words'][typ];checks.append(result('depth.words','PASS' if words>=threshold else 'REVIEW',{'words':words,'guidance':threshold}))
    if typ=='tool':
        for term,pattern in [('method_and_formula',r'(?i)\b(fórmula|formula|formule|método|metodo|méthode|calcolo)\b'),('worked_example',r'(?i)\b(ejemplo|exemplo|exemple|esempio)\b'),('limits_disclaimer',r'(?i)\b(límites|limites|limitaciones|limitações|limiti|estimación|estimativa|estimation|stima|no sustituye|não substitui|non remplac|non sostituisce)\b')]:
            checks.append(result('tool.'+term,'PASS' if re.search(pattern,t) else 'REVIEW','Heuristic keyword signal; inspect the actual explanation.'))
    # Exclude only explicitly protected names; do not treat lexical match as proof of language.
    filtered=t
    for phrase in SPEC['protected_phrases']:
        if phrase:filtered=re.sub(re.escape(phrase),' ',filtered,flags=re.I)
    leaks=[s for s in SPEC['known_english_leaks'] if s.lower() in filtered.lower()]
    checks.append(result('language.known_english_leak','REVIEW' if leaks else 'PASS',leaks))
    blocks=d.xpath('//aside|//p|//li|//td|//div[contains(@class,"disclosure")]')
    explicit=any(AI.search(normalize(e.text_content())) and 'Beach Lover Global Traveler' in normalize(e.text_content()) for e in blocks)
    checks.append(result('trust.ai_persona','PASS' if explicit else 'REVIEW','Explicit creator-linked AI persona detected' if explicit else 'Check disclosure manually'))
    experience=[]
    for e in blocks:
        s=normalize(e.text_content())
        if len(s)>1600:continue
        for m in EXP.finditer(s):
            experience.append({'phrase':m.group(),'context':s[:400],'contextual_review':bool(CONTEXT.search(s))})
    checks.append(result('trust.experience_claims','REVIEW' if experience else 'PASS',experience[:20]))
    links=[];broken=[]
    for v in d.xpath('//a/@href|//img/@src|//link/@href'):
        u=urlsplit(v)
        if u.scheme or u.netloc or not u.path:continue
        f=(p.parent/unquote(u.path)).resolve()
        if f.is_dir():f=f/'index.html'
        if not f.is_file():broken.append(v)
        if v in d.xpath('//a/@href') and v not in links:links.append(v)
    checks.append(result('links.local_paths','FAIL' if broken else 'PASS',broken))
    checks.append(result('links.contextual_depth','PASS' if len(links)>=3 else 'REVIEW',len(links)))
    if not pack:
        checks.append(result('sourcing.claim_traceability','REVIEW','No source pack supplied; factual accuracy not certified'))
    else:
        missing=[k for k in SPEC['source_pack']['required_fields'] if not pack.get(k)]
        src=pack.get('sources',[]);ids={q.get('id') for q in src}
        malformed=[q for q in src if not all(q.get(k) for k in SPEC['source_pack']['source_fields'])]
        unresolved=[q for q in pack.get('claim_map',[]) if not q.get('source_ids') or not set(q.get('source_ids',[]))<=ids]
        checks.append(result('sourcing.source_pack','FAIL' if missing or malformed or unresolved else 'PASS',{'missing':missing,'malformed':len(malformed),'unresolved_claim_map':len(unresolved)}))
        try:date.fromisoformat(pack.get('checked_on',''));valid=True
        except ValueError:valid=False
        checks.append(result('sourcing.checked_date','PASS' if valid else 'FAIL',pack.get('checked_on')))
        checks.append(result('sourcing.claim_traceability','REVIEW','Source IDs structurally valid is not proof of factual support; compare each exact source extract manually.'))
    status='FAIL' if any(x['status']=='FAIL' for x in checks) else 'REVIEW' if any(x['status']=='REVIEW' for x in checks) else 'PASS'
    return {'path':str(p.relative_to(root)),'locale':lang,'page_type':typ,'status':status,'checks':checks}
def main():
    a=argparse.ArgumentParser()
    group=a.add_mutually_exclusive_group(required=True);group.add_argument('--site',type=Path);group.add_argument('--source-root',type=Path)
    a.add_argument('--page',help='Relative HTML path in site');a.add_argument('--source-pack',type=Path);a.add_argument('--type',choices=list(SPEC['page_depth_guidance_words']));a.add_argument('--json',type=Path)
    opt=a.parse_args()
    if opt.source_root:
        found=source_guard(opt.source_root)
        data={'scope':'pre-render source encoding guard','status':'FAIL' if found else 'PASS','affected_files':found}
    else:
        root=opt.site.resolve();ps=[root/opt.page] if opt.page else sorted(root.rglob('*.html'))
        pack=json.loads(opt.source_pack.read_text()) if opt.source_pack else None
        if pack and not opt.page:a.error('A source pack is page-specific; pass --page.')
        rec=[inspect(x,root,pack,opt.type) for x in ps if '.git' not in x.parts]
        data={'scope':'deterministic checks and heuristic editorial triage; no factual certification','summary':dict(collections.Counter(x['status'] for x in rec)),'pages':rec,'status':'FAIL' if any(x['status']=='FAIL' for x in rec) else 'REVIEW' if any(x['status']=='REVIEW' for x in rec) else 'PASS'}
    if opt.json:opt.json.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in data.items() if k!='pages'},ensure_ascii=False,indent=2))
    return 1 if data['status']=='FAIL' else 0
if __name__=='__main__':sys.exit(main())
