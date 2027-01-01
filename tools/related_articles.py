"""Build a deterministic, topic-based recommendation graph for both locales.

Source slugs and localized title/body text provide topic signals. Existing editorial
cross-links are a secondary signal. Coverage balancing never invents relationships.
"""
from collections import Counter
from math import log, sqrt
import re, unicodedata
from urllib.parse import urlsplit
from lxml import html

STOP=set('''matcha maya ai influencer guide complete ultimate blog posts article interview interviews local tea cafe cafes coffee city cities travel story world story stories love affair english edition best green cup journey tour country uncover finding around across how why what which when where the and for with from into through more all my your our on in of to a an at is as by it be or that this are se de del la el los las un una uno y en con por para al es su sus que como mas más donde sobre entre desde este esta estas estos mi nos no do da das dos o os um uma e em com por para no na nos nas seu sua seus suas que como mais onde sobre entre desde este esta estas estes meu minha sem ao aos à as pelo pela pelos pelas entrevista entrevistas guia cidade cidades verde chá cafe café cafeterias viagem viajes cultura cultura cafes taza xicara xícara artigo artículos artigos articulo temas tema ruta roteiro parte every not but have has had using use out there take can may will you they their we them about also people one two three four five great good very just little really new way place content page read link links menu bebida bebidas agua agua água original fuentes fontes source sources style taste flavor conocem meet meets meeting aqui aquí all based around version next step solo'''.split())
def tokens(text):
    text=unicodedata.normalize('NFKD',text.casefold())
    text=''.join(c for c in text if not unicodedata.combining(c))
    return [t for t in re.findall(r'[a-z][a-z0-9]{2,}',text) if t not in STOP]
def vectorize(docs):
    df=Counter(t for doc in docs for t in set(doc))
    vectors=[]
    for doc in docs:
        v={t:(1+log(c))*log(1+len(docs)/df[t]) for t,c in Counter(doc).items()}
        norm=sqrt(sum(x*x for x in v.values())) or 1
        vectors.append({t:x/norm for t,x in v.items()})
    return vectors
def cosine(a,b):return sum(x*b.get(t,0) for t,x in a.items())
# The source slug and article title identify primary destinations; article link lists
# are deliberately excluded because they frequently mention unrelated countries.
GEO = {
 'east-asia':{
 'china':'china beijing shanghai chengdu chongqing changsha foshan dongguan hangzhou guangzhou harbin qingdao nanjing zhengzhou xian wuhan tianjin shenyang suzhou shenzhen jiefangbei', 'hong-kong':'hong kong', 'taiwan':'taiwan taipei',
 'japan':'japan japanese japon japao kyoto kioto tokyo osaka yokohama', 'korea':'korea korean corea coreia seoul seul'},
 'south-asia':{'india':'india mumbai delhi pune kolkata chennai hyderabad bengaluru surat tamil', 'pakistan':'pakistan karachi lahore faisalabad', 'bangladesh':'bangladesh dhaka dhakas'},
 'southeast-asia':{'thailand':'thailand tailandia bangkok', 'vietnam':'vietnam vietname hanoi ho chi minh', 'singapore':'singapore singapur singapura', 'malaysia':'malaysia malasia kuala lumpur', 'indonesia':'indonesia bali jakarta', 'philippines':'philippines filipinas manila', 'myanmar':'myanmar yangon'},
 'south-america':{'brazil':'brazil brasil brazilian brazils brasileiro fortaleza sao paulo rio de janeiro brl', 'argentina':'argentina buenos aires', 'chile':'chile santiago', 'peru':'peru lima', 'colombia':'colombia bogota'},
 'north-america':{'usa':'usa us estados unidos texas florida california new york nyc chicago miami los angeles san francisco wyoming', 'canada':'canada canadian montreal vancouver', 'mexico':'mexico mexican mexicana mexica'},
 'europe':{'france':'france francia franca paris parisian', 'germany':'germany alemania alemanha berlin berlim', 'italy':'italy italia rome roma', 'spain':'spain espana espanha madrid barcelona', 'portugal':'portugal lisbon lisboa', 'uk':'uk reino unido london londres british', 'belgium':'belgium belgica brussels brujas bruges', 'netherlands':'netherlands holanda amsterdam paises baixos', 'austria':'austria vienna viena', 'greece':'greece grecia athens atenas', 'czech':'czech chequia prague praga', 'finland':'finland finlandia helsinki', 'sweden':'sweden suecia stockholm estocolmo', 'norway':'norway noruega oslo', 'bulgaria':'bulgaria sofia', 'romania':'romania rumania romenia bucarest', 'switzerland':'switzerland suiza suica zurich', 'russia':'russia moscu moscow', 'poland':'poland polonia pln'},
 'middle-east':{'saudi':'saudi jeddah riyadh', 'uae':'uae dubai', 'israel':'israel tel aviv', 'turkey':'turkey turquia istanbul'},
 'africa':{'egypt':'egypt egipto egito cairo alexandria','ghana':'ghana accra','nigeria':'nigeria lagos','kenya':'kenya nairobi','south-africa':'johannesburg cape town sudafrica africa do sul','angola':'angola luanda','congo':'congo kinshasa','tanzania':'tanzania dar es salaam','morocco':'morocco marrakech marrocos'},
 'oceania':{'australia':'australia sydney melbourne brisbane perth adelaide'}
}
REGIONS={'north-america':'north america norteamerica america do norte america del norte','south-america':'south america sudamerica america del sur america do sul','europe':'europe europa','east-asia':'asia','south-asia':'asia','southeast-asia':'asia','africa':'africa','middle-east':'middle east medio oriente oriente medio','oceania':'oceania australia'}
TOPICS={
 'menu':'order names decoded usucha koicha ceremonial grades menu grade pedir nomes nombres lab bowl questions',
 'caffeine':'caffeine calculator cafeina crash sleep energy cafeina calc caffeine',
 'creative':'content roadmap influence influencer reel reels blog bloguero blogger creator behind scenes gear cameras publishing hierarchy link closure console marketing',
 'logistics':'travel kit pack fares nomad currency conversion brl pln viagem equipaje bagagem',
 'production':'expensive cost price farm ceremonial grades cultivation harvest cultivo produccion producao precio preco costes custos',
}
def normalized(text):
    return ' '.join(re.findall(r'[a-z0-9]+',''.join(c for c in unicodedata.normalize('NFKD',text.casefold()) if not unicodedata.combining(c))))
def geography(text):
    text=' '+normalized(text)+' '
    words=set(text.split());cs=set();rs=set()
    for region,countries in GEO.items():
        for country,aliases in countries.items():
            # Multiword primary names must be adjacent, not any word (e.g., "new").
            # Common city words are handled as phrases below.
            phrases={'hong-kong':['hong kong'],'uk':['reino unido'],'usa':['new york','los angeles','san francisco','estados unidos'],'uae':[],'tanzania':['dar es salaam'],'israel':['tel aviv'],'brazil':['sao paulo','rio de janeiro'],'argentina':['buenos aires'],'malaysia':['kuala lumpur'],'vietnam':['ho chi minh'],'south-africa':['cape town','africa do sul'],'netherlands':['paises baixos']}
            excluded={w for phrase in phrases.get(country,[]) for w in phrase.split()}
            single=set(aliases.split())-excluded
            if words&single or any(' '+phrase+' ' in text for phrase in phrases.get(country,[])):cs.add(country);rs.add(region)
    if 'mexico' in cs and ('mexican' in words or 'mexicana' in words) and 'california' in words:cs.discard('usa')
    # Broad continent guide names provide a regional match, not a false country match.
    for region,aliases in REGIONS.items():
        if any(' '+phrase+' ' in text for phrase in aliases.split('|')) or (region in ('europe','africa','oceania') and words&set(aliases.split())):rs.add(region)
    for region,phrases in {'north-america':['north america','norteamerica','america do norte','america del norte'],'south-america':['south america','sudamerica','america del sur','america do sul'],'middle-east':['middle east','medio oriente','oriente medio'],'east-asia':['asia'],'south-asia':['asia'],'southeast-asia':['asia']}.items():
        if any(' '+q+' ' in text for q in phrases):rs.add(region)
    topics={k for k,aliases in TOPICS.items() if words&set(aliases.split())}
    return cs,rs,topics

def recommendations(posts):
    es=posts['es'];pt={p['source']:p for p in posts['pt-br']}
    # Both editions share a source, so the recommendation graph is reciprocal across locales.
    titles=[];bodies=[];linked=[];geos=[]
    for p in es:
        q=pt[p['source']]
        slug=urlsplit(p['source']).path.split('/')[-1].removesuffix('.html')
        titles.append(tokens(slug)*3+tokens(p['title'])+tokens(q['title']))
        geos.append(geography(slug+' '+p['title']+' '+q['title']))
        chunks=[];links=set()
        for r in (p,q):
            root=html.fragment_fromstring(r['body'],create_parent='div')
            # Exclude anchor labels and repeated site-wide link navigation from body features.
            for a in root.xpath('.//a'):
                if a.get('data-original-href'):links.add(urlsplit(a.get('data-original-href')).path)
                elif a.get('href','').startswith('https://matchainfluencer.blogspot.com/'):links.add(urlsplit(a.get('href')).path)
                a.drop_tree()
            for e in root.xpath('.//p | .//h2 | .//h3'):
                s=' '.join(e.text_content().split())
                if len(s)>=35:chunks.append(s)
        bodies.append(tokens(' '.join(chunks))[:1800]);linked.append(links)
    vt=vectorize(titles);vb=vectorize(bodies);n=len(es)
    keys=[urlsplit(p['source']).path for p in es]
    score=[]
    for i in range(n):
        row=[]
        for j in range(n):
            if i==j:row.append(-1);continue
            lexical=cosine(vt[i],vt[j]);body=cosine(vb[i],vb[j])
            cross=int(keys[j] in linked[i])+int(keys[i] in linked[j])
            ci,ri,ti=geos[i];cj,rj,tj=geos[j]
            geo=.24 if ci&cj else .085 if ri&rj else 0
            topic=.115 if ti&tj else 0
            s=.64*lexical+.30*body+.025*cross+geo+topic+(.022 if es[i]['category']==es[j]['category'] else 0)
            if ci and cj and not (ri&rj) and not ti&tj:s-=.04
            row.append(s)
        score.append(row)
    ranks=[sorted((j for j in range(n) if j!=i),key=lambda j:(-score[i][j],keys[j])) for i in range(n)]
    selections=[[] for _ in range(n)];incoming=Counter()
    # Select most relevant recommendations first, with mild saturation penalties.
    for slot in range(3):
        for i in sorted(range(n),key=lambda i:(-score[i][ranks[i][0]],keys[i])):
            candidates=[j for j in ranks[i][:25] if j not in selections[i] and score[i][j]>=.09]
            if not candidates:continue
            j=max(candidates,key=lambda j:(score[i][j]/(1+.085*incoming[j]),-ranks[i].index(j)))
            selections[i].append(j);incoming[j]+=1
    before=len(incoming)
    # Where possible, cover overlooked articles without substituting an unrelated story.
    for j in sorted((j for j in range(n) if incoming[j]==0),key=lambda j:keys[j]):
        swaps=[]
        for i in range(n):
            if j in selections[i] or j==i:continue
            if j not in ranks[i][:25] or score[i][j]<.105:continue
            for k in selections[i]:
                if incoming[k]>1 and score[i][j]>=score[i][k]*.45:
                    swaps.append((score[i][k]-score[i][j],i,k))
        if swaps:
            _,i,k=min(swaps)
            selections[i][selections[i].index(k)]=j;incoming[k]-=1;incoming[j]+=1
    for i in range(n):selections[i].sort(key=lambda j:(-score[i][j],keys[j]))
    data={p['source']:[es[j]['source'] for j in selections[i]] for i,p in enumerate(es)}
    examples=[{'source':es[i]['source'],'related':[{'source':es[j]['source'],'score':round(score[i][j],3),'rank':ranks[i].index(j)+1} for j in selections[i]]} for i in range(n)]
    quality=[score[i][j] for i in range(n) for j in selections[i]]
    report={'sources':n,'max_recommendations_per_article':3,'recommendation_count_per_language':sum(len(x) for x in selections),'articles_with_no_recommendations':sum(not x for x in selections),'unique_targets_per_language':sum(c>0 for c in incoming.values()),'initial_coverage_before_balancing':before,'no_incoming_related_links_per_language':sum(incoming[j]==0 for j in range(n)),'max_incoming_per_language':max(incoming.values()),'mean_similarity':round(sum(quality)/len(quality),3),'min_similarity':round(min(quality),3),'examples':examples}
    return data,report
