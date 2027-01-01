#!/usr/bin/env python3
"""Create a conservative Google-compatible XML sitemap after an approved indexable build.

Default (review) mode produces the readiness report and approval worksheet only.
No search service is contacted. No robots, HTML or deployment setting is edited.
"""
import argparse,csv,datetime as dt,json,posixpath,re,sys
from pathlib import Path
from urllib.parse import urlparse,urljoin,quote
from lxml import html,etree
SITEMAP='http://www.sitemaps.org/schemas/sitemap/0.9'
XHTML='http://www.w3.org/1999/xhtml'
IMAGE='http://www.google.com/schemas/sitemap-image/1.1'
LANGS={'es','pt-br','x-default'}
def normalize_lang(s):
    return s.lower().strip()
def canonical_route(route):
    return route[:-len('index.html')] if route.endswith('index.html') else route
def url_for(base,route):return urljoin(base,quote(canonical_route(route),safe='/-%'))
def read_page(site,route):
    p=site/route
    if not p.is_file():raise ValueError(f'Missing build page: {route}')
    d=html.fromstring(p.read_bytes())
    robots=' '.join(d.xpath('//meta[translate(@name,"ABCDEFGHIJKLMNOPQRSTUVWXYZ","abcdefghijklmnopqrstuvwxyz")="robots" or translate(@name,"ABCDEFGHIJKLMNOPQRSTUVWXYZ","abcdefghijklmnopqrstuvwxyz")="googlebot"]/@content')).lower()
    canonical=d.xpath('//head/link[contains(concat(" ",normalize-space(@rel)," ")," canonical ")]/@href')
    alternates={}
    for x in d.xpath('//head/link[contains(concat(" ",normalize-space(@rel)," ")," alternate ") and @hreflang]'):
        l=normalize_lang(x.get('hreflang'));h=x.get('href','')
        if l in alternates:raise ValueError(f'Duplicate hreflang {l}: {route}')
        alternates[l]=h
    return {'route':route,'language':normalize_lang(d.get('lang','')),'noindex':bool(re.search(r'\b(noindex|none)\b',robots)),'canonical':canonical,'hreflang':alternates,'title':d.xpath('string(//head/title)').strip(),'description':d.xpath('string(//head/meta[@name="description"]/@content)').strip(),'covers':d.xpath('//figure[@class="article-cover"]/img/@src'),'duplicate_notice':bool(d.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," duplicate-notice ")]')),'source_review_hold':bool(d.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," content-review-hold ")]'))}
def load_inventory(site,repo):
    inv=json.loads((site/'preview-inventory.json').read_text());routes=inv['routes']
    if len(routes)!=420 or len(set(routes))!=420:raise ValueError('Expected 420 unique article routes in this Matcha Maya review inventory')
    rows=list(csv.DictReader((repo/'translations/source-manifest.csv').open(encoding='utf8')))
    if len(rows)!=210 or len({r['source_url'] for r in rows})!=210:raise ValueError('Expected 210 canonical original sources')
    def article_route(u,l):
        parts=urlparse(u).path.strip('/').split('/')
        slug=re.sub(r'[^a-z0-9-]','-',parts[-1].removesuffix('.html').lower()).strip('-')
        return f'{l}/'+('articulos' if l=='es' else 'artigos')+'/'+ '/'.join(parts[-3:-1])+'/'+slug+'/index.html'
    data=[]
    for row in rows:
        for l,k in [('es','es'),('pt-br','pt_br')]:
            route=article_route(row['source_url'],l)
            if route not in routes:raise ValueError(f'Route missing from inventory: {route}')
            data.append({'route':route,'source_url':row['source_url'],'locale':l,'type':'article','numeric_flags':int(row.get(k+'_numeric_review_flags',0) or 0),'semantic_flags':int(row.get(k+'_semantic_review_flags',0) or 0),'interactive_review_required':row.get('interactive_review_required','').lower()=='true'})
    for route,l,k in [('index.html','x-default','language-selector'),('es/index.html','es','home'),('pt-br/index.html','pt-br','home'),('es/about/index.html','es','about'),('pt-br/about/index.html','pt-br','about'),('es/calculator/index.html','es','calculator'),('pt-br/calculator/index.html','pt-br','calculator')]:
        data.append({'route':route,'source_url':'','locale':l,'type':k,'numeric_flags':0,'semantic_flags':0,'interactive_review_required':k=='calculator'})
    if len({x['route'] for x in data})!=427:raise ValueError('Inventory has duplicate routes')
    return data
def review(site,repo,out):
    rows=load_inventory(site,repo);reasons={}
    for row in rows:
        p=read_page(site,row['route']);blocked=[]
        if p['noindex']:blocked.append('review_noindex')
        if not p['canonical']:blocked.append('production_canonical_not_configured')
        if p['duplicate_notice']:blocked.append('duplicate_preferred_canonical')
        if p['source_review_hold']:blocked.append('source_identity_review_required')
        if row['type']=='article':
            blocked.append('editorial_approval_pending')
            if row['numeric_flags']:blocked.append('numeric_review_flags')
            if row['semantic_flags']:blocked.append('semantic_review_flags')
        if row['interactive_review_required']:blocked.append('interactive_qa_pending')
        row['status']='excluded_pending_release'
        row['reasons']=';'.join(blocked)
        for x in blocked:reasons[x]=reasons.get(x,0)+1
        row['approved_for_indexing']='false'
        row['quality_review']='pending';row['rights_and_disclosure_review']='pending'
        row['lastmod']='';row['lastmod_verified_significant']='false'
    out.mkdir(parents=True,exist_ok=True)
    p=out/'indexing-approval.csv'
    # Never overwrite a human-reviewed worksheet; write a new review worksheet instead.
    if p.exists():p=out/'indexing-approval-current-review.csv'
    with p.open('w',encoding='utf8',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    report={'status':'review_only_no_active_sitemap','candidate_pages':len(rows),'localized_article_pages':420,'unique_source_articles':210,'indexing_approved':0,'eligible_for_sitemap':0,'eligible_for_image_sitemap':0,'original_cover_candidates':sum(bool(read_page(site,row['route'])['covers']) for row in rows),'exclusion_reasons':reasons,'notes':['This unpublished review build is deliberately noindex. A public sitemap must not advertise these URLs.','An actual production base URL, reviewed editorial approval, self-canonical pages and valid language clusters are required before generation.','Google ranking updates do not require a special XML tag; quality and spam compliance must be established separately.']}
    (out/'sitemap-readiness.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    return report
def validate_base(base,test=False):
    u=urlparse(base)
    if u.scheme!='https' or not u.netloc or u.username or u.password or u.query or u.fragment or not base.endswith('/'):raise ValueError('Specify exact HTTPS production base URL ending in /')
    if not test and ('.' not in u.hostname or u.hostname.endswith('.example') or u.hostname in ('localhost','example.com','example.org','example.net') or u.hostname.endswith('.invalid')):raise ValueError('Placeholder host is not a production URL')
def production(site,base,approvals,out,test=False):
    validate_base(base,test=test)
    if not test:
        robots=(site/'robots.txt')
        if robots.exists() and any(re.match(r'(?i)^\s*Disallow:\s*/\s*$',line) for line in robots.read_text().splitlines()):raise ValueError('Build robots.txt disallows all crawling; do not generate a production sitemap from review output.')
    rows=list(csv.DictReader(approvals.open(encoding='utf8')))
    selected=[r for r in rows if r.get('approved_for_indexing','').strip().lower()=='true']
    if not selected:raise ValueError('No approved indexable pages; refusing to emit empty or misleading sitemap')
    if len({r['route'] for r in selected})!=len(selected):raise ValueError('Duplicate approved routes')
    allowed={};seen_url=set()
    for row in selected:
        route=row['route'];pp=Path(route)
        if pp.is_absolute() or '..' in pp.parts or not route.endswith('.html'):raise ValueError('Invalid route: '+route)
        if row.get('quality_review')!='passed' or row.get('rights_and_disclosure_review')!='passed':raise ValueError('Missing explicit completed reviews: '+route)
        page=read_page(site,route);u=url_for(base,route)
        if page['noindex']:raise ValueError('Noindex page must not enter sitemap: '+route)
        if page['duplicate_notice'] or page['source_review_hold']:raise ValueError('Duplicate or source identity hold cannot enter sitemap: '+route)
        if page['canonical']!=[u]:raise ValueError('Expected one absolute self-canonical URL: '+route)
        if not page['title'] or not page['description']:raise ValueError('Missing page title or description: '+route)
        if u in seen_url:raise ValueError('Duplicate canonical URL: '+u)
        seen_url.add(u)
        locale=normalize_lang(row.get('locale',''))
        if locale not in LANGS:raise ValueError('Unsupported locale: '+locale)
        if locale!='x-default' and page['language']!=locale:raise ValueError('HTML language mismatch: '+route)
        if page['hreflang'].get(locale)!=u:raise ValueError('Missing self hreflang: '+route)
        if set(page['hreflang'])-LANGS:raise ValueError('Unsupported hreflang: '+route)
        if row.get('type')=='article':
            if len(page['covers'])!=1:raise ValueError('Expected exactly one original image on approved article: '+route)
            src=page['covers'][0];parsed=urlparse(src)
            if parsed.scheme or parsed.netloc or parsed.query or parsed.fragment:raise ValueError('Cover must use a local public file: '+route)
            image=(site/route).parent.joinpath(parsed.path).resolve()
            if not image.is_relative_to(site.resolve()) or not image.is_file() or image.suffix.lower() not in {'.svg','.png','.jpg','.jpeg','.webp','.avif','.gif'}:raise ValueError('Missing or unsupported local cover: '+route)
            page['image_url']=urljoin(base,quote(image.relative_to(site.resolve()).as_posix(),safe='/-%'))
        allowed[u]=(row,page)
    for u,(row,p) in allowed.items():
        for lang,target in p['hreflang'].items():
            if not target.startswith(base) or target not in allowed:raise ValueError('Hreflang targets must be approved absolute URLs within this site: '+target)
            partner,pp=allowed[target]
            if normalize_lang(partner['locale'])!=lang or pp['hreflang']!=p['hreflang']:raise ValueError('Hreflang cluster not reciprocal and complete: '+u)
            if row.get('type')=='article' and (not row.get('source_url') or partner.get('source_url')!=row.get('source_url')):raise ValueError('Article locale cluster must share the same canonical original source: '+u)
    root=etree.Element('{%s}urlset'%SITEMAP,nsmap={None:SITEMAP,'xhtml':XHTML,'image':IMAGE})
    image_root=etree.Element('{%s}urlset'%SITEMAP,nsmap={None:SITEMAP,'image':IMAGE})
    image_count=0
    for u,(row,p) in sorted(allowed.items()):
        e=etree.SubElement(root,'{%s}url'%SITEMAP);etree.SubElement(e,'{%s}loc'%SITEMAP).text=u
        if p.get('image_url'):
            image_count+=1
            image_node=etree.SubElement(e,'{%s}image'%IMAGE);etree.SubElement(image_node,'{%s}loc'%IMAGE).text=p['image_url']
            separate=etree.SubElement(image_root,'{%s}url'%SITEMAP);etree.SubElement(separate,'{%s}loc'%SITEMAP).text=u
            second=etree.SubElement(separate,'{%s}image'%IMAGE);etree.SubElement(second,'{%s}loc'%IMAGE).text=p['image_url']
        lastmod=row.get('lastmod','').strip()
        if lastmod:
            if row.get('lastmod_verified_significant','').lower()!='true':raise ValueError('Do not invent or refresh lastmod: '+u)
            date=dt.date.fromisoformat(lastmod)
            if date>dt.datetime.now(dt.timezone.utc).date():raise ValueError('Future lastmod: '+u)
            etree.SubElement(e,'{%s}lastmod'%SITEMAP).text=date.isoformat()
        for lang,target in sorted(p['hreflang'].items()):
            etree.SubElement(e,'{%s}link'%XHTML,rel='alternate',hreflang='pt-BR' if lang=='pt-br' else lang,href=target)
    result=etree.tostring(root,encoding='UTF-8',xml_declaration=True,pretty_print=True)
    if len(allowed)>50000 or len(result)>50*1024*1024:raise ValueError('Sitemap exceeds Google-supported limits')
    # Check XML structure before writing any file.
    parsed=etree.fromstring(result);assert len(parsed.findall('{%s}url'%SITEMAP))==len(allowed)
    out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(result)
    image_out=None
    if image_count:
        image_xml=etree.tostring(image_root,encoding='UTF-8',xml_declaration=True,pretty_print=True)
        assert len(etree.fromstring(image_xml).findall('{%s}url'%SITEMAP))==image_count
        image_out=out.parent/'image-sitemap.xml';image_out.write_bytes(image_xml)
    return {'status':'generated_locally_not_submitted','urls':len(allowed),'image_urls':image_count,'output':str(out),'image_sitemap':str(image_out) if image_out else None}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--site',type=Path,default=Path('site'));p.add_argument('--repo',type=Path,default=Path('.'));p.add_argument('--out',type=Path,default=Path('seo'));p.add_argument('--production-base');p.add_argument('--approvals',type=Path)
    a=p.parse_args()
    if a.production_base and not a.approvals:p.error('Production requires explicit --approvals file')
    result=production(a.site,a.production_base,a.approvals,a.out/'sitemap.xml') if a.production_base else review(a.site,a.repo,a.out)
    print(json.dumps(result,indent=2))
