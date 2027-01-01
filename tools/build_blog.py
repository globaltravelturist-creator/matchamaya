#!/usr/bin/env python3
"""Generate the noindex review edition from Matcha Maya translation drafts."""
import argparse, csv, html as h, json, os, re, shutil
from pathlib import Path
from urllib.parse import urlparse,urljoin,unquote,parse_qsl
from lxml import html, etree
from localize_links import rewrite
from related_articles import recommendations
from external_citations import improve, load_policy, citation_block
from article_illustrations import build_illustrations
from seo_metadata import apply_metadata,load_metadata,head_markup,article_review_notice
LANGS = ('es','pt-br')
L={
'es':{'name':'Español','other':'Português','nav':'Explorar','intro':'Una taza, muchas historias','eyebrow':'MAGAZINE DE TÉ Y VIAJES','sub':'Descubre el mundo del matcha, desde sus orígenes y métodos hasta cafeterías, ciudades y conversaciones imaginadas.','all':'Todos los artículos','search':'Buscar por título, ciudad o tema…','filter':'Tema','found':'artículos encontrados','read':'Leer artículo','guide':'Guías','cities':'Ciudades y viajes','interviews':'Entrevistas','science':'Té y cafeína','culture':'Cultura y recetas','othercat':'Revista','calc':'Calculadora de cafeína','about':'Acerca de Matcha Maya','home':'Inicio','source':'Artículo original','related':'Sigue explorando','review':'EDICIÓN DE REVISIÓN · NO PUBLICADA','notice':'Traducción asistida por IA, pendiente de revisión editorial. Los diálogos ficticios y las limitaciones se indican en los artículos originales.','flag':'Este borrador contiene indicadores de revisión que deben comprobarse antes de publicar.','empty':'No hay resultados para esta búsqueda.','footer':'Matcha Maya · una revista de té, cultura y viajes','disclosure':'Algunos artículos utilizan personajes de IA y conversaciones ficticias. No deben confundirse con entrevistas reales ni visitas personales. Consulta la información y avisos del original.','calc_desc':'Estima un intervalo de cafeína a partir de gramos de matcha.','grams':'Gramos de matcha por bebida','servings':'Número de bebidas','mg':'mg aproximados','estimate':'Estimar','calc_note':'Estimación basada en el intervalo ilustrativo de 30–35 mg por gramo del artículo original. La cafeína real varía considerablemente según el producto y la preparación; no es una medición ni consejo médico.','remove':'Quitar','featured':'Empieza aquí','viewAll':'Ver los 210 artículos','about_desc':'Matcha Maya explora las tradiciones del té, los formatos modernos y el mundo que se abre alrededor de una taza.','noresults':'Mostrar todos','article_type':'Artículo','up':'Volver a todos los artículos','original_notice':'Enlace a la fuente en inglés.','flags':'Indicadores para revisar','interactive':'Las funciones interactivas del original necesitan una revisión independiente.'},
'pt-br':{'name':'Português (Brasil)','other':'Español','nav':'Explorar','intro':'Uma xícara, muitas histórias','eyebrow':'REVISTA DE CHÁ E VIAGENS','sub':'Descubra o mundo do matcha, das origens e dos métodos às cafeterias, cidades e conversas imaginadas.','all':'Todos os artigos','search':'Buscar por título, cidade ou tema…','filter':'Tema','found':'artigos encontrados','read':'Ler artigo','guide':'Guias','cities':'Cidades e viagens','interviews':'Entrevistas','science':'Chá e cafeína','culture':'Cultura e receitas','othercat':'Revista','calc':'Calculadora de cafeína','about':'Sobre Matcha Maya','home':'Início','source':'Artigo original','related':'Continue explorando','review':'EDIÇÃO DE REVISÃO · NÃO PUBLICADA','notice':'Tradução assistida por IA, aguardando revisão editorial. Os diálogos fictícios e as limitações são indicados nos artigos originais.','flag':'Este rascunho contém indicadores de revisão que precisam ser conferidos antes da publicação.','empty':'Nenhum resultado para esta busca.','footer':'Matcha Maya · uma revista de chá, cultura e viagens','disclosure':'Alguns artigos usam personagens de IA e conversas fictícias. Não devem ser confundidos com entrevistas reais nem visitas pessoais. Consulte as informações e avisos do original.','calc_desc':'Estime uma faixa de cafeína com base nos gramas de matcha.','grams':'Gramas de matcha por bebida','servings':'Número de bebidas','mg':'mg aproximados','estimate':'Estimar','calc_note':'Estimativa baseada na faixa ilustrativa de 30–35 mg por grama do artigo original. A cafeína real varia consideravelmente conforme o produto e o preparo; não é uma medição nem orientação médica.','remove':'Remover','featured':'Comece por aqui','viewAll':'Ver os 210 artigos','about_desc':'Matcha Maya explora tradições do chá, formatos modernos e o mundo que se abre ao redor de uma xícara.','noresults':'Mostrar todos','article_type':'Artigo','up':'Voltar a todos os artigos','original_notice':'Link para a fonte em inglês.','flags':'Indicadores para revisar','interactive':'As funções interativas do original precisam de revisão independente.'}
}
CATS=['guide','cities','interviews','science','culture','othercat']
DROP={'script','style','iframe','object','embed','link','meta','base','noscript','template','canvas','svg','math','form','input','textarea','select','button','video','audio'}
SAFE_TAGS={'div','section','article','aside','header','footer','main','p','h1','h2','h3','h4','h5','h6','span','strong','b','em','i','u','s','sub','sup','small','a','img','figure','figcaption','picture','source','blockquote','ul','ol','li','dl','dt','dd','table','thead','tbody','tfoot','tr','th','td','caption','colgroup','col','hr','br','pre','code','kbd','samp','var','details','summary','mark','time','abbr','cite','address'}
SAFE_ATTRS={'href','src','srcset','alt','title','rel','width','height','colspan','rowspan','scope','datetime','id','class','role','aria-label','aria-labelledby','aria-describedby','lang','dir','start','type'}
def esc(x):return h.escape(str(x),quote=True)
def rel(frompath,topath):return os.path.relpath(topath,Path(frompath).parent).replace(os.sep,'/')
def credential_url(v):
    u=urlparse(v or '')
    keys={k.lower() for k,_ in parse_qsl(u.query,keep_blank_values=True)}
    return bool(u.username or u.password or '/object/sign/' in u.path or keys & {'token','access_token','auth_token','signature','sig','x-amz-signature','x-goog-signature','x-amz-credential','x-goog-credential','x-amz-security-token','policy','key-pair-id'})
def safe_url(v,base):
    if not v:return ''
    if v.startswith('#'):return v
    u=urljoin(base,v)
    if credential_url(u):return ''
    return u if urlparse(u).scheme in ('http','https','mailto') else ''
def category(url,title):
    x=(url+' '+title).lower()
    if 'interview' in x or 'entrevista' in x:return 'interviews'
    if any(s in x for s in ['caffeine','cafeína','calculator','cálculo','health','energy','sleep','coffee-vs','matcha-vs-coffee','price','cost']):return 'science'
    if any(s in x for s in ['recipe','receita','receta','dessert','sobremesa','culinary','kulinar','culture','cultura','ritual']):return 'culture'
    if any(s in x for s in ['guide','guía','guia','explained','how-to','como-','method','grades','preparation']):return 'guide'
    if any(s in x for s in ['travel','city','cities','cafés','cafes','cafe','in-','viaje','viagem','beach','airport','hotel']):return 'cities'
    return 'othercat'
def read_md(path):
    raw=path.read_text(encoding='utf8')
    if not raw.startswith('---\n'):raise ValueError(f'no frontmatter {path}')
    _,fm,body=raw.split('---\n',2)
    d={}
    for line in fm.splitlines():
        if ':' not in line:continue
        k,v=line.split(':',1);v=v.strip()
        try:d[k]=json.loads(v)
        except Exception:d[k]=v
    return d,body[body.index('<div'):] if '<div' in body else body
def route(source,lang):
    p=urlparse(source).path.strip('/').split('/')
    slug=re.sub(r'[^a-z0-9-]','-',unquote(p[-1].removesuffix('.html')).lower()).strip('-')
    return f'{lang}/'+('articulos' if lang=='es' else 'artigos')+'/'+ '/'.join(p[-3:-1])+'/'+slug+'/index.html'
def sanitize(body,source):
    root=html.fragment_fromstring(body,create_parent='div')
    removed=0
    for e in list(root.iter()):
        if not isinstance(e.tag,str):continue
        tag=e.tag.lower()
        if e is root:continue
        if tag=='img' and (e.get('src')=='urn:matchamaya:redacted-signed-media' or credential_url(urljoin(source,e.get('src','')))):
            # Signed storage links are access credentials, not public artwork.
            # Do not publish them or retain the token in an attribute or report.
            # Keep the surrounding caption and rely on the new original cover.
            e.drop_tree();removed+=1;continue
        if tag in DROP:
            # Never execute imported scripts/controls in the review site. Keep eligible link or display text.
            if tag in ('button','form','textarea','select'):
                text=' '.join(e.text_content().split())
                if text:
                    e.tag='span';e.attrib.clear();continue
            e.drop_tree();removed+=1;continue
        if tag not in SAFE_TAGS:
            e.drop_tag();removed+=1;continue
        if e.tag=='h1':e.tag='h2'
        for a in list(e.attrib):
            if a not in SAFE_ATTRS or a.startswith('on'):del e.attrib[a]
        for a in ('href','src'):
            if a in e.attrib:
                u=safe_url(e.get(a),source)
                if u:e.set(a,u)
                else:del e.attrib[a];removed+=1
        if 'srcset' in e.attrib:
            # Preserve image srcset selections only when their URLs are safe absolute URLs.
            pairs=[]
            for part in e.get('srcset').split(','):
                seg=part.strip().split()
                if seg:
                    url=safe_url(seg[0],source)
                    if url:pairs.append(' '.join([url,*seg[1:]]))
            if pairs:e.set('srcset',', '.join(pairs))
            else:del e.attrib['srcset']
        if e.tag=='img':
            e.set('loading','lazy');e.set('decoding','async')
            if e.get('alt') is None:e.set('alt','')
        if e.tag=='a' and e.get('href','').startswith(('http://','https://')):
            e.set('rel',' '.join(sorted({'noopener','noreferrer'} | (set((e.get('rel') or '').lower().split()) & {'nofollow','sponsored','ugc'}))))
    return ''.join(html.tostring(e,encoding='unicode',method='html') for e in root),removed
def page(path,lang,title,desc,body,other,css=True,article=False,article_data=None):
    loc=L[lang]; home=rel(path,f'{lang}/index.html');calc=rel(path,f'{lang}/calculator/index.html');about=rel(path,f'{lang}/about/index.html');switch=rel(path,other)
    altlang='pt-br' if lang=='es' else 'es'
    cssurl=rel(path,'assets/matcha.css');jsurl=rel(path,'assets/matcha.js');logo=rel(path,'assets/logo.svg')
    return f'''<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)} | Matcha Maya</title><meta name="description" content="{esc(desc)}"><meta name="robots" content="noindex,nofollow">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:type" content="{'article' if article else 'website'}"><meta property="og:site_name" content="Matcha Maya"><meta property="og:locale" content="{'es_ES' if lang=='es' else 'pt_BR'}">
{head_markup(path,lang,title,desc,other,article_data)}
<link rel="icon" type="image/svg+xml" href="{logo}"><link rel="stylesheet" href="{cssurl}"><script defer src="{jsurl}"></script></head>
<body><a class="skip" href="#content">{loc['nav']}</a><header class="masthead"><div class="bar"><a href="{home}" class="brand"><img src="{logo}" alt="" width="42" height="42"><span>Matcha <b>Maya</b><small>{loc['eyebrow']}</small></span></a><nav aria-label="{loc['nav']}"><a href="{home}">{loc['nav']}</a><a href="{calc}">{loc['calc']}</a><a href="{about}">{loc['about']}</a></nav><a class="switch" href="{switch}" lang="{altlang}" hreflang="{altlang}">{loc['other']} ↗</a></div></header>
<div class="reviewstrip">{loc['review']}</div><main id="content">{body}</main><footer><div><a class="brand-footer" href="{home}">Matcha Maya</a><p>{loc['footer']}</p><p class="fine">{loc['disclosure']}</p><a href="{about}">{loc['about']}</a></div><div class="footer-right"><a href="{switch}">{loc['other']} ↗</a><p class="fine">© Matcha Maya · Review edition</p></div></footer></body></html>'''
def build(repo,out,assets):
    rows=list(csv.DictReader((repo/'translations/source-manifest.csv').open(encoding='utf8')))
    if len(rows)!=210 or len({x['source_url'] for x in rows})!=210:raise ValueError('210 unique sources required')
    posts={l:[] for l in LANGS}
    for item in rows:
      for lang,key in [('es','es_translation'),('pt-br','pt_br_translation')]:
        fm,body=read_md(repo/item[key]);source=item['source_url']
        if fm.get('source')!=source:raise ValueError('source mismatch '+item[key])
        title=fm.get('title') or urlparse(source).path.split('/')[-1].removesuffix('.html').replace('-',' ').title()
        desc=fm.get('description') or title
        content,removed=sanitize(body,source)
        posts[lang].append({'source':source,'route':route(source,lang),'title':title,'desc':desc,'body':content,'category':category(source,title),'flags':int(fm.get('numeric_review_flags',0) or 0)+int(fm.get('semantic_review_flags',0) or 0),'interactive':item.get('interactive_review_required','').lower()=='true','removed':removed})
    if len({p['route'] for l in LANGS for p in posts[l]})!=420:raise ValueError('route collision')
    policy=Path(__file__).resolve().parent.parent/'seo/legacy-link-policy.json'
    link_report=rewrite(posts,policy)
    related_map,related_report=recommendations(posts)
    citation_policy=load_policy(policy.parent/'external-citation-policy.json')
    citation_report=improve(posts,citation_policy)
    out.mkdir(parents=True,exist_ok=True);(out/'assets').mkdir(exist_ok=True)
    image_report=build_illustrations(posts,out)
    metadata_report=apply_metadata(posts,load_metadata(policy.parent/'localized-metadata.json'))
    for f in assets.iterdir():
        if f.is_file():shutil.copy2(f,out/'assets'/f.name)
    def write(path,body):
        p=out/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(body,encoding='utf8')
    for lang in LANGS:
      loc=L[lang];otherlang='pt-br' if lang=='es' else 'es';other={p['source']:p['route'] for p in posts[otherlang]}
      home=f'{lang}/index.html'
      by_source={p['source']:p for p in posts[lang]}
      def card(p,frompath,featured=False):
        title=esc(p['title']);desc=esc(p['desc']);cat=esc(loc[p['category']]);link=esc(rel(frompath,p['route']))
        return f'<article class="card" data-category="{p["category"]}" data-search="{esc(p["source"])}"><div class="cardtop"><span class="category">{cat}</span><span class="card-mark" aria-hidden="true">🍵</span></div><h3><a href="{link}">{title}</a></h3><p>{desc}</p><a class="read" href="{link}">{loc["read"]} <span aria-hidden="true">→</span></a></article>'
      featured=[]
      for token in ['matcha-grades-explained-what-ceremonial','ultimate-global-matcha-guide','slow-travel-in-brazil']:
        p=next((x for x in posts[lang] if token in x['source']),None)
        if p:featured.append(p)
      if len(featured)<3:featured=posts[lang][:3]
      filters=''.join(f'<option value="{c}">{loc[c]}</option>' for c in CATS)
      allcards=''.join(card(p,home) for p in posts[lang])
      hero=f'<section class="hero"><div class="hero-copy"><div class="overline">{loc["eyebrow"]}</div><h1>{loc["intro"]}<span>🍵</span></h1><p>{loc["sub"]}</p><div class="hero-actions"><a class="primary" href="#articles">{loc["viewAll"]}</a><a class="outline" href="calculator/index.html">{loc["calc"]}</a></div></div><div class="hero-art" role="img" aria-label="Matcha"><div class="circle"></div><div class="bowl"><div class="tea"></div><div class="foam"></div></div><div class="whisk"></div><div class="art-caption">MATCHA MAYA<br><span>210 × 2</span></div></div></section>'
      content=hero+f'<section class="feature section"><div class="section-head"><h2>{loc["featured"]}</h2><span>01 — 03</span></div><div class="cards featured">{"".join(card(p,home,True) for p in featured)}</div></section><section class="section" id="articles"><div class="section-head"><h2>{loc["all"]}</h2><span>210</span></div><div class="controls"><label class="sr-only" for="search">{loc["search"]}</label><input id="search" type="search" placeholder="{esc(loc["search"])}" autocomplete="off"><label for="category" class="sr-only">{loc["filter"]}</label><select id="category"><option value="">{loc["filter"]}: {loc["all"]}</option>{filters}</select></div><p class="count" id="count" data-suffix="{loc["found"]}" aria-live="polite">210 {loc["found"]}</p><div id="results" class="cards">{allcards}</div><p hidden id="empty" role="status">{loc["empty"]}</p></section>'
      write(home,page(home,lang,loc['intro'],loc['sub'],content,f'{otherlang}/index.html'))
      for p in posts[lang]:
        path=p['route'];related=[by_source[s] for s in related_map[p['source']]]
        art=p['illustration'];caption='Ilustración editorial original; no es una fotografía ni documenta una visita.' if lang=='es' else 'Ilustração editorial original; não é uma fotografia nem documenta uma visita.'
        figure=f'<figure class="article-cover"><img src="{esc(rel(path,art['path']))}" alt="{esc(art['alt'])}" title="{esc(art['title'])}" width="1200" height="675" decoding="async" fetchpriority="high"><figcaption>{caption}</figcaption></figure>'
        dup_notice=article_review_notice(p,lang,rel(path,p['canonical_route']))
        qa=f'<div class="note"><b>{loc["notice"]}</b> {loc["flag"] if p["flags"] else ""} {loc["interactive"] if p["interactive"] else ""}</div>'
        if p['flags']:qa+=f'<div class="qa-count">{loc["flags"]}: {p["flags"]}</div>'
        relatedhtml=''.join(card(x,path) for x in related)
        content=f'<article class="article-shell"><div class="breadcrumb"><a href="{rel(path,home)}">← {loc["up"]}</a><span>{loc[p["category"]]}</span></div><header class="article-head"><span class="category">{loc[p["category"]]}</span><h1>{esc(p["title"])}</h1><p class="dek">{esc(p["desc"])}</p><a class="source-link" href="{esc(p["source"])}" rel="noopener noreferrer">{loc["source"]} ↗</a></header>{figure}{dup_notice}{qa}<div class="article-body">{p["body"]}</div>{p["citations"]}<div class="source-bottom"><a href="{esc(p["source"])}" rel="noopener noreferrer">{loc["source"]} ↗</a><p>{loc["original_notice"]}</p></div></article><section class="section related"><div class="section-head"><h2>{loc["related"]}</h2></div><div class="cards">{relatedhtml}</div></section>'
        write(path,page(path,lang,p['title'],p['desc'],content,other[p['source']],article=True,article_data=p))
      path=f'{lang}/about/index.html';content=f'<section class="simple"><div class="overline">{loc["eyebrow"]}</div><h1>{loc["about"]}</h1><p>{loc["about_desc"]}</p><div class="note">{loc["disclosure"]}</div><p>{loc["notice"]}</p><a class="primary" href="{rel(path,home)}">{loc["viewAll"]}</a></section>'
      write(path,page(path,lang,loc['about'],loc['about_desc'],content,f'{otherlang}/about/index.html'))
      path=f'{lang}/calculator/index.html';article=next(p for p in posts[lang] if 'caffeine-calculator-20-oz' in p['source'])
      calc_citations,calc_count=citation_block(citation_policy,citation_policy['calculator']['sources'],citation_policy['calculator']['note'],lang)
      citation_report['counts']['calculator_supplemental_links']=citation_report['counts'].get('calculator_supplemental_links',0)+calc_count
      content=f'<section class="simple calculator"><div class="overline">{loc["eyebrow"]}</div><h1>{loc["calc"]}</h1><p>{loc["calc_desc"]}</p><div class="calc-box"><label for="grams">{loc["grams"]}</label><input id="grams" type="number" min="0" max="20" step="0.1" value="2"><label for="servings">{loc["servings"]}</label><input id="servings" type="number" min="0" max="20" step="1" value="1"><button id="estimate" class="primary">{loc["estimate"]}</button><output id="calc-result" data-unit="{loc["mg"]}" aria-live="polite">60–70 {loc["mg"]}</output></div><div class="note">{loc["calc_note"]}</div>{calc_citations}<p><a href="{rel(path,article["route"])}">{loc["read"]}: {esc(article["title"])} →</a></p></section>'
      write(path,page(path,lang,loc['calc'],loc['calc_desc'],content,f'{otherlang}/calculator/index.html'))
    root='''<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Matcha Maya — Español · Português</title><meta name="description" content="Matcha Maya en español y português do Brasil: té, cultura y viajes. Chá, cultura e viagens."><meta name="robots" content="noindex,nofollow">__ROOT_SEO__<link rel="stylesheet" href="assets/matcha.css"><link rel="icon" href="assets/logo.svg"></head><body class="landing"><main class="landing-inner"><div class="landing-brand"><img src="assets/logo.svg" alt="" width="80" height="80"><span class="overline">MATCHA MAYA · EDICIÓN / EDIÇÃO DE REVISÃO</span><h1>Una taza.<br>Uma xícara.</h1><p>Dos idiomas, 210 historias.<br>Dois idiomas, 210 histórias.</p><div class="language-cards"><a href="es/index.html" lang="es"><span>ES</span><b>Español</b><small>210 artículos →</small></a><a href="pt-br/index.html" lang="pt-br"><span>BR</span><b>Português</b><small>210 artigos →</small></a></div><p class="fine">Borradores de revisión · Rascunhos de revisão</p></div></main></body></html>'''
    root=root.replace('__ROOT_SEO__',head_markup('index.html','es','Matcha Maya — Español · Português','Matcha Maya en español y português do Brasil: té, cultura y viajes. Chá, cultura e viagens.'))
    write('index.html',root)
    write('robots.txt','User-agent: *\nDisallow: /\n')
    # Preview inventory lists relative URLs, not misleading public/indexed sitemap.
    write('preview-inventory.json',json.dumps({'status':'review-noindex','articles':420,'sources':210,'routes':[x['route'] for l in LANGS for x in posts[l]],'removed_untrusted_nodes':sum(x['removed'] for l in LANGS for x in posts[l])},ensure_ascii=False,indent=2))
    (out.parent/'seo').mkdir(exist_ok=True)
    (out.parent/'seo/internal-link-report.json').write_text(json.dumps(link_report,ensure_ascii=False,indent=2),encoding='utf8')
    (out.parent/'seo/related-article-report.json').write_text(json.dumps(related_report,ensure_ascii=False,indent=2),encoding='utf8')
    (out.parent/'seo/external-citation-report.json').write_text(json.dumps(citation_report,ensure_ascii=False,indent=2),encoding='utf8')
    (out.parent/'seo/article-illustrations-report.json').write_text(json.dumps(image_report,ensure_ascii=False,indent=2),encoding='utf8')
    (out.parent/'seo/localized-metadata-report.json').write_text(json.dumps(metadata_report,ensure_ascii=False,indent=2),encoding='utf8')
    print('SEO metadata:',metadata_report['article_metadata_count'],metadata_report['duplicate_routes_canonicalized'],metadata_report['source_review_hold_routes'])
    print('Original image report:',image_report['images'],image_report['total_bytes'])
    print('External citations:',citation_report['counts'])
    print('Related article coverage:',related_report['unique_targets_per_language'])
    print('Link audit:',link_report['counts'])
    print('Generated:',len(list(out.rglob('*.html'))),'HTML documents, 420 article pages.')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,default=Path('.'));p.add_argument('--out',type=Path,default=Path('site'));p.add_argument('--assets',type=Path,default=Path('blog-assets'));a=p.parse_args();build(a.repo,a.out,a.assets)
