"""Original, reproducible editorial SVG art for each bilingual article.

No stock images, scraped imagery, external resources or representations of a
real visit. Topic, geography, decorative composition and palette are stable
for each article and language. All image descriptions describe visible art.
"""
import hashlib, random, re, math, html, json, unicodedata
from pathlib import Path
from urllib.parse import urlsplit
from collections import Counter

def esc(x):return html.escape(str(x),quote=True)
def norm(s):return ' '.join(re.findall('[a-z0-9]+',''.join(c for c in unicodedata.normalize('NFKD',s.casefold()) if not unicodedata.combining(c))))
# English source slugs are a reliable stable key. These are editorial labels,
# not assertions that the geometric artwork depicts a particular real building.
CITY='''fortaleza|Fortaleza|Fortaleza
jericoacoara|Jericoacoara|Jericoacoara
rio de janeiro|Río de Janeiro|Rio de Janeiro
sao paulo|São Paulo|São Paulo
mexico city|Ciudad de México|Cidade do México
new york|Nueva York|Nova York
san francisco|San Francisco|São Francisco
los angeles|Los Ángeles|Los Angeles
buenos aires|Buenos Aires|Buenos Aires
kuala lumpur|Kuala Lumpur|Kuala Lumpur
hong kong|Hong Kong|Hong Kong
ho chi minh|Ciudad Ho Chi Minh|Cidade de Ho Chi Minh
dar es salaam|Dar es Salaam|Dar es Salaam
cape town|Ciudad del Cabo|Cidade do Cabo
tel aviv|Tel Aviv|Tel Aviv
wyoming|Wyoming|Wyoming
tokyo|Tokio|Tóquio
kyoto|Kioto|Quioto
osaka|Osaka|Osaka
yokohama|Yokohama|Yokohama
seoul|Seúl|Seul
bangkok|Bangkok|Bangkok
bali|Bali|Bali
singapore|Singapur|Singapura
hanoi|Hanói|Hanói
manila|Manila|Manila
jakarta|Yakarta|Jacarta
taipei|Taipéi|Taipei
shanghai|Shanghái|Xangai
beijing|Pekín|Pequim
harbin|Harbin|Harbin
hangzhou|Hangzhou|Hangzhou
guangzhou|Guangzhou|Guangzhou
foshan|Foshan|Foshan
dongguan|Dongguan|Dongguan
chengdu|Chengdu|Chengdu
changsha|Changsha|Changsha
tianjin|Tianjin|Tianjin
shenyang|Shenyang|Shenyang
qingdao|Qingdao|Qingdao
nanjing|Nanjing|Nanjing
zhengzhou|Zhengzhou|Zhengzhou
xian|Xi'an|Xi'an
wuhan|Wuhan|Wuhan
chongqing|Chongqing|Chongqing
suzhou|Suzhou|Suzhou
shenzhen|Shenzhen|Shenzhen
chennai|Chennai|Chennai
hyderabad|Hyderabad|Hyderabad
bengaluru|Bengaluru|Bengaluru
surat|Surat|Surat
pune|Pune|Pune
kolkata|Kolkata|Calcutá
delhi|Delhi|Délhi
mumbai|Bombay|Mumbai
faisalabad|Faisalabad|Faisalabad
karachi|Karachi|Karachi
lahore|Lahore|Lahore
dhaka|Daca|Daca
yangon|Yangón|Yangon
jeddah|Yeda|Jidá
riyadh|Riad|Riade
dubai|Dubái|Dubai
istanbul|Estambul|Istambul
alexandria|Alejandría|Alexandria
cairo|El Cairo|Cairo
accra|Acra|Acra
luanda|Luanda|Luanda
lagos|Lagos|Lagos
kinshasa|Kinsasa|Kinshasa
johannesburg|Johannesburgo|Joanesburgo
marrakech|Marrakech|Marraquexe
nairobi|Nairobi|Nairóbi
bogota|Bogotá|Bogotá
lima|Lima|Lima
santiago|Santiago|Santiago
montreal|Montreal|Montreal
chicago|Chicago|Chicago
miami|Miami|Miami
sydney|Sídney|Sydney
brisbane|Brisbane|Brisbane
perth|Perth|Perth
adelaide|Adelaida|Adelaide
melbourne|Melbourne|Melbourne
moscow|Moscú|Moscou
vienna|Viena|Viena
zurich|Zúrich|Zurique
oslo|Oslo|Oslo
paris|París|Paris
berlin|Berlín|Berlim
madrid|Madrid|Madri
rome|Roma|Roma
amsterdam|Ámsterdam|Amsterdã
barcelona|Barcelona|Barcelona
lisbon|Lisboa|Lisboa
london|Londres|Londres
'''.strip().splitlines()
COUNTRY='''south america|Sudamérica|América do Sul
north america|Norteamérica|América do Norte
middle east|Oriente Medio|Oriente Médio
europe|Europa|Europa
asia|Asia|Ásia
africa|África|África
australia|Australia|Austrália
caribbean|Caribe|Caribe
brazil|Brasil|Brasil
brazilian|Brasil|Brasil
mexico|México|México
mexican|México|México
canada|Canadá|Canadá
usa|Estados Unidos|Estados Unidos
us|Estados Unidos|Estados Unidos
america|América|América
texas|Texas|Texas
florida|Florida|Flórida
california|California|Califórnia
philippines|Filipinas|Filipinas
malaysia|Malasia|Malásia
china|China|China
south korea|Corea del Sur|Coreia do Sul
korean|Corea del Sur|Coreia do Sul
japan|Japón|Japão
czech republic|Chequia|República Tcheca
finland|Finlandia|Finlândia
sweden|Suecia|Suécia
romania|Rumania|Romênia
belgium|Bélgica|Bélgica
netherlands|Países Bajos|Países Baixos
germany|Alemania|Alemanha
italy|Italia|Itália
colombia|Colombia|Colômbia
peru|Perú|Peru
chile|Chile|Chile
argentina|Argentina|Argentina
vietnam|Vietnam|Vietnã
thailand|Tailandia|Tailândia
indonesia|Indonesia|Indonésia
india|India|Índia
norway|Noruega|Noruega
bulgaria|Bulgaria|Bulgária
greece|Grecia|Grécia
austria|Austria|Áustria
portugal|Portugal|Portugal
uk|Reino Unido|Reino Unido
spain|España|Espanha
france|Francia|França
'''.strip().splitlines()
PLACES=[tuple(s.split('|')) for s in CITY+COUNTRY]
# Explicit source titles with generic/truncated URL slugs.
OVERRIDE={
 'mountain-city-matcha-matcha-maya':('Chongqing','Chongqing'),
 'coastal-sips-matcha-maya-tastes-matcha':('Chennai','Chennai'),
 'canals-and-green-tea-matcha-maya':('Suzhou','Suzhou'),
 'tech-hub-matcha-matcha-maya-explores':('Shenzhen','Shenzhen'),
 'matcha-maya-goes-into-20-biggest-cities':('España','Espanha'),
 'dhakas-green-wave-matcha-maya-uncovers':('Daca','Daca'),
 'dhakas-green-wave-matcha-maya-uncovers_0940718401':('Daca','Daca'),
 'surats-sweet-spot-matcha-maya-discovers':('Surat','Surat'),
 'ai-influencer-matcha-maya-speaks-with':('Brasil ↔ Polonia','Brasil ↔ Polônia'),
 'matcha-in-singapore-gardens-skyscrapers':('Canadá','Canadá'), # source body is Canadian, hold route for editorial verification
 'matcha-in-kyoto-traditional-tea-houses':('Ruta mundial del té','Rota mundial do chá'), # archive body is a round-the-world itinerary
}
TOPICS=[
 ('caffeine-calculator','caffeine','Calculadora de cafeína','Calculadora de cafeína'),
 ('matcha-vs-coffee','caffeine','Matcha y café','Matcha e café'),
 ('ai-influencer-matcha-maya-speaks-with','money','Cambio de divisas','Câmbio de moedas'),
 ('why-is-matcha-so-expensive','money','Del cultivo a la taza','Do cultivo à xícara'),
 ('matcha-grades-explained-what','tea','Qué significa ceremonial','O que significa cerimonial'),
 ('matcha-grades-explained-ceremonial-vs','tea','Comparación de grados','Comparação de graus'),
 ('matcha-in-north-america-fresh-country','travel','Guía de países','Guia de países'),
 ('matcha-names-decoded','menu','El vocabulario del matcha','O vocabulário do matcha'),
 ('how-to-order-matcha','menu','Cómo pedir matcha','Como pedir matcha'),
 ('interview-article-how-to-order','menu','Cómo pedir matcha','Como pedir matcha'),
 ('matcha-lab','tea','Laboratorio de matcha','Laboratório de matcha'),
 ('travel-matcha-kit','travel','Kit de viaje','Kit de viagem'),
 ('behind-scenes','media','Detrás de las escenas','Nos bastidores'),
 ('content-plan','media','Plan editorial','Plano editorial'),
 ('hierarchy-link','media','Mapa editorial','Mapa editorial'),
 ('four-grammar','media','Guion para vídeos','Roteiro para vídeos'),
 ('content-gear','media','Equipo creativo','Equipamento criativo'),
 ('reel-hook','media','Ideas para vídeos','Ideias para vídeos'),
 ('tailored-version','media','Creación de contenidos','Criação de conteúdo'),
 ('how-to-start-matcha-travel-blog','media','Crear un blog','Criar um blog'),
 ('why-i-created','media','Historia de Matcha Maya','História da Matcha Maya'),
 ('strategic-roadmap','media','Estrategia editorial','Estratégia editorial'),
 ('recipe-for-global-influence','media','Influencia global','Influência global'),
 ('role-profile','media','Perfil editorial','Perfil editorial'),
 ('new-innovative-matcha','dessert','Innovación con matcha','Inovação com matcha'),
 ('round-world-fares','travel','Viaje alrededor del mundo','Viagem ao redor do mundo'),
 ('matcha-in-kyoto-traditional-tea-houses','travel','Ruta mundial del té','Rota mundial do chá'),
 ('matcha-around-world','travel','Matcha alrededor del mundo','Matcha ao redor do mundo'),
 ('matcha-stories-around-world','travel','Historias alrededor del mundo','Histórias ao redor do mundo'),
 ('ultimate-global','travel','Guía mundial del matcha','Guia mundial do matcha'),
 ('matcha-on-solo-travel','travel','Viajar solo','Viajar sozinho'),
 ('matcha-nomad','travel','Vida nómada','Vida nômade'),
]
PALETTES=[
 ('jade y crema','jade e creme','#f4ead4','#18463c','#8fbf63','#db875d','#e5c37a'),
 ('oliva y terracota','oliva e terracota','#f5e8d6','#30482b','#a7c46b','#bc593d','#e7b46a'),
 ('verde pino y rosa','verde-pinho e rosa','#f7e7e1','#164d44','#8fb878','#ca6b85','#eebca7'),
 ('verde té y azul marino','verde-chá e azul-marinho','#e9f1e6','#1b4050','#80ad63','#d0a65d','#8caabb'),
 ('verde salvia y ciruela','verde-sálvia e ameixa','#efe9ee','#494254','#9ac18b','#a55577','#d9a798'),
 ('esmeralda y ocre','esmeralda e ocre','#f6ead4','#23493c','#78ad73','#c98633','#d6bf85'),
 ('musgo y azul','musgo e azul','#e9eee6','#33483f','#a8c566','#517c99','#bfcdd3'),
 ('verde bosque y coral','verde-floresta e coral','#f6e6d8','#263e38','#a0bd63','#d57968','#e7b77f'),
 ('verde limón y carbón','verde-limão e carvão','#e8eacb','#283e36','#c2d581','#e1a965','#a0baa9'),
 ('verde mar y arena','verde-mar e areia','#e6efe9','#245853','#8abd8a','#ce966d','#d8c5a2'),
 ('verde mate y lavanda','verde-mate e lavanda','#f0eced','#3d3b57','#9db872','#a98db6','#dbbaa8'),
 ('verde oliva y mostaza','verde-oliva e mostarda','#f1e9cf','#3f5030','#8eae56','#c7973c','#dbc986')
]
MOTIFS={
 'tea':('cuenco de matcha, hojas de té y batidor','tigela de matcha, folhas de chá e batedor'),
 'menu':('taza de té, carta ilustrada y utensilios','xícara de chá, cardápio ilustrado e utensílios'),
 'caffeine':('tazas de matcha y café junto a un reloj','xícaras de matcha e café ao lado de um relógio'),
 'money':('cuenco de té, monedas y gráfico abstracto','tigela de chá, moedas e gráfico abstrato'),
 'media':('cuenco de matcha, cámara y elementos gráficos','tigela de matcha, câmera e elementos gráficos'),
 'interview':('dos cuencos de té y globos de conversación','duas tigelas de chá e balões de conversa'),
 'dessert':('taza de matcha y dulces de formas geométricas','xícara de matcha e doces geométricos'),
 'travel':('cuenco de té, brújula y ruta punteada','tigela de chá, bússola e rota pontilhada'),
 'coast':('cuenco de matcha y paisaje costero estilizado','tigela de matcha e paisagem costeira estilizada'),
 'mountain':('cuenco de matcha y montañas estilizadas','tigela de matcha e montanhas estilizadas'),
 'city':('cuenco de matcha y perfil urbano imaginario','tigela de matcha e silhueta urbana imaginária'),
 'garden':('cuenco de matcha, hojas y jardín abstracto','tigela de matcha, folhas e jardim abstrato'),
 'cafe':('taza de matcha, mesa y escaparates estilizados','xícara de matcha, mesa e vitrines estilizadas'),
}
def classify(post,lang):
 slug=urlsplit(post['source']).path.rsplit('/',1)[-1].removesuffix('.html')
 n=' '+norm(slug)+' ';title=' '+norm(post['title'])+' '
 ix=0 if lang=='es' else 1
 place=None;kind=None;topic=None
 if slug in OVERRIDE:place=OVERRIDE[slug][ix]
 else:
  # Prioritize a city in URL. Country articles use the explicit country even
  # where titles mention a secondary city.
  for key,es,pt in sorted(PLACES,key=lambda x:-len(x[0])):
   if ' '+key+' ' in n:place=(es,pt)[ix];break
 if not place:
  for key,es,pt in sorted(PLACES,key=lambda x:-len(x[0])):
   if ' '+key+' ' in title:place=(es,pt)[ix];break
 for key,k,es,pt in TOPICS:
  if key in slug:
   kind=k;topic=(es,pt)[ix];break
 if kind is None:
  if 'interview' in slug:kind='interview';topic=('Conversación sobre el té','Conversa sobre chá')[ix]
  elif any(x in slug for x in ('beach','coastal','coastlines','fortaleza','florida','islands','caribbean','perth','sips')):kind='coast';topic=('Té junto al mar','Chá à beira-mar')[ix]
  elif any(x in slug for x in ('mountain','andes','fjords','wyoming','royal')):kind='mountain';topic=('Paisajes y té','Paisagens e chá')[ix]
  elif any(x in slug for x in ('dessert','pastry','gelato','waffles','bingsu','chocolate')):kind='dessert';topic=('Dulces y té','Doces e chá')[ix]
  elif any(x in slug for x in ('garden','heritage','tea-houses','ritual','ancient')):kind='garden';topic=('Cultura del té','Cultura do chá')[ix]
  elif any(x in slug for x in ('guide','tour','across','50-states','biggest-cities')):kind='travel';topic=('Ruta del té','Rota do chá')[ix]
  elif any(x in slug for x in ('cafes','cafe','coffee','tea','matcha')):kind='cafe';topic=('Cafés y cultura del té','Cafés e cultura do chá')[ix]
  else:kind='city';topic=('Té y ciudad','Chá e cidade')[ix]
 if not place:place='Matcha Maya'
 return slug,place,kind,topic

def svg(post,lang):
 slug,place,kind,topic=classify(post,lang)
 seed=int(hashlib.sha256((post['source']+'|'+lang).encode()).hexdigest()[:16],16)
 rng=random.Random(seed); ix=0 if lang=='es' else 1
 pal=PALETTES[seed%len(PALETTES)];pname=pal[ix];bg,ink,green,accent,light=pal[2:]
 # Palette, scene geometry, placement and background pattern differ by article
 # and edition, while maintaining a consistent magazine style.
 rev=(seed>>7)&1;style=(seed>>12)%4
 label=place if place!='Matcha Maya' else topic
 title=f'{label} · {topic}' if label!=topic else topic
 desc=f'Ilustración editorial: {MOTIFS[kind][0]}, en tonos {pname}. Tema: {title}.' if lang=='es' else f'Ilustração editorial: {MOTIFS[kind][1]}, em tons de {pname}. Tema: {title}.'
 image_title=f'{title} — {pname}'
 # Reusable building blocks, assembled as different compositions. No fonts,
 # photographs, scripts or links are loaded externally.
 f=[];add=f.append
 add(f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="675" viewBox="0 0 1200 675" role="img" aria-labelledby="title desc"><title id="title">{esc(image_title)}</title><desc id="desc">{esc(desc)}</desc>')
 add(f'<rect width="1200" height="675" rx="0" fill="{bg}"/><rect x="28" y="28" width="1144" height="619" rx="18" fill="none" stroke="{ink}" stroke-width="2" opacity=".45"/>')
 # High contrast geometric texture/paper border
 if style==0:
  for i in range(17):
   x=60+i*68;add(f'<path d="M{x} 51v22 m0 529v22" stroke="{ink}" opacity=".30"/>')
 elif style==1:
  for i in range(8):add(f'<circle cx="{64+i*150}" cy="609" r="{rng.randint(7,15)}" fill="none" stroke="{ink}" opacity=".22"/>')
 elif style==2:
  for i in range(5):add(f'<path d="M{39+i*14} 39h1122v597" fill="none" stroke="{accent}" opacity=".16"/>')
 else:
  for i in range(20):add(f'<path d="M{70+i*58} 48l12 12-12 12" stroke="{ink}" stroke-width="1.5" fill="none" opacity=".2"/>')
 # Brand masthead and subject text, no tiny decorative fake text.
 add(f'<text x="66" y="107" fill="{ink}" font-family="Georgia, serif" font-size="28" letter-spacing="6">MATCHA MAYA</text><path d="M68 122H1132" stroke="{ink}" stroke-width="2" opacity=".65"/>')
 # central art on opposite side of text; different layout seed per locale.
 ox=720 if not rev else 335
 tx=68 if not rev else 668
 ax=ox-5;ay=363
 add(f'<circle cx="{ox}" cy="{ay-12}" r="206" fill="{light}" opacity=".68"/><circle cx="{ox}" cy="{ay-12}" r="188" fill="none" stroke="{ink}" opacity=".25" stroke-width="2"/>')
 # Abstract destination/backdrop composition by category.
 def line(x1,y1,x2,y2,col=ink,w=4):add(f'<path d="M{x1} {y1}L{x2} {y2}" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/>')
 def leaf(x,y,rot=0):
  add(f'<g transform="translate({x} {y}) rotate({rot})"><path d="M0 0Q-57-70 0-124Q58-70 0 0Z" fill="{green}" stroke="{ink}" stroke-width="2"/><path d="M0-12V-112M0-50L-23-80M0-72L23-95" fill="none" stroke="{ink}" stroke-width="2" opacity=".6"/></g>')
 def bowl(x,y,scale=1,latte=False):
  add(f'<g transform="translate({x} {y}) scale({scale})"><ellipse cx="0" cy="61" rx="129" ry="16" fill="{ink}" opacity=".18"/>')
  if latte:
   add(f'<path d="M-81-59H74L61 49Q0 78-61 49Z" fill="{bg}" stroke="{ink}" stroke-width="4"/><path d="M74-36Q136-48 118 2Q102 30 66 23" fill="none" stroke="{ink}" stroke-width="5"/>')
  else:
   add(f'<path d="M-121-48Q-107 73 0 74Q107 73 121-48Z" fill="{bg}" stroke="{ink}" stroke-width="4"/><path d="M-101-1Q0 26 101-1M-90 21Q0 49 90 21" fill="none" stroke="{accent}" stroke-width="6" opacity=".85"/>')
  w=74 if latte else 121
  add(f'<ellipse cx="0" cy="-48" rx="{w}" ry="32" fill="{ink}"/><ellipse cx="0" cy="-48" rx="{w-10}" ry="24" fill="{green}"/>')
  # Deliberate variation in foam pattern.
  for j in range(7):
   r=rng.randint(2,7);x=rng.randint(-(w-20),w-20);z=rng.randint(-58,-38);add(f'<circle cx="{x}" cy="{z}" r="{r}" fill="{bg}" opacity=".72"/>')
  add(f'<path d="M-22-50Q0-76 22-50T0-34Q-10-44-22-50" fill="none" stroke="{bg}" stroke-width="3" opacity=".8"/></g>')
 def whisk(x,y):
  add(f'<g transform="translate({x} {y}) rotate(-26)"><rect x="-10" y="1" width="20" height="77" rx="7" fill="{accent}" stroke="{ink}" stroke-width="2"/>')
  for j in range(-4,5):add(f'<path d="M{j*3} 4Q{j*13} -25 {j*12} -65Q{j*10} -86 0 -91" stroke="{ink}" fill="none" stroke-width="2.6"/>')
  add('</g>')
 def city(x,y):
  for j in range(8):
   xj=x-172+j*44;h=rng.randint(43,120);w=rng.randint(25,42)
   add(f'<rect x="{xj}" y="{y-h}" width="{w}" height="{h}" rx="2" fill="{ink}" opacity="{.38+(j%3)*.15}"/>')
   for yy in range(y-h+12,y-7,20):
    add(f'<rect x="{xj+7}" y="{yy}" width="8" height="7" rx="1" fill="{bg}" opacity=".83"/>')
  add(f'<path d="M{x-180} {y}H{x+180}" stroke="{ink}" stroke-width="4"/>')
 def hills(x,y):
  add(f'<path d="M{x-184} {y}Q{x-124} {y-120} {x-75} {y-65}Q{x-5} {y-165} {x+65} {y-75}Q{x+130} {y-115} {x+184} {y}Z" fill="{green}" stroke="{ink}" stroke-width="3"/>')
  add(f'<path d="M{x-184} {y}Q{x-80} {y-70} {x+10} {y-21}T{x+184} {y-19}" fill="none" stroke="{ink}" stroke-width="4" opacity=".55"/>')
 def wave(x,y):
  for j in range(4):add(f'<path d="M{x-180} {y+j*13}q45 -34 90 0t90 0t90 0t90 0" stroke="{ink}" stroke-width="4" fill="none" opacity="{.7-j*.12}"/>')
 def medallion(x,y,ch):
  add(f'<circle cx="{x}" cy="{y}" r="42" fill="{accent}" stroke="{ink}" stroke-width="3"/><text x="{x}" y="{y+11}" text-anchor="middle" font-family="Georgia, serif" font-size="34" font-weight="bold" fill="{bg}">{esc(ch)}</text>')
 # a few topic-specific props, distinct in arrangement and geometry.
 if kind in ('city','cafe','interview'):
  city(ox,ay-33)
  if kind=='interview':
   for dx,dy in [(-118,-143),(65,-165)]:
    add(f'<rect x="{ox+dx}" y="{ay+dy}" width="105" height="52" rx="16" fill="{accent}" stroke="{ink}" stroke-width="2"/><path d="M{ox+dx+28} {ay+dy+52}l-6 13 24-13" fill="{accent}" stroke="{ink}" stroke-width="2"/>')
    for j in range(3):add(f'<circle cx="{ox+dx+29+j*20}" cy="{ay+dy+26}" r="4" fill="{bg}"/>')
   bowl(ox-67,ay+110,.64);bowl(ox+76,ay+110,.64)
  elif kind=='cafe':
   add(f'<path d="M{ox-178} {ay-33}h356l-23 47h-310z" fill="{accent}" stroke="{ink}" stroke-width="3"/>')
   for j in range(7):add(f'<path d="M{ox-165+j*48} {ay-30}l-5 44" stroke="{bg}" stroke-width="10" opacity=".65"/>')
   bowl(ox,ay+92,.95,True)
  else:bowl(ox,ay+81,.85)
 elif kind in ('coast','mountain','garden'):
  sunx=ox+rng.choice([-92,94]);add(f'<circle cx="{sunx}" cy="{ay-131}" r="{rng.randint(36,52)}" fill="{accent}"/>')
  hills(ox,ay+5)
  if kind=='coast':wave(ox,ay+17)
  else:
   leaf(ox-127,ay+45,-32);leaf(ox+119,ay+40,36)
  bowl(ox,ay+104,.87)
 elif kind=='tea':
  leaf(ox-122,ay+11,-30);leaf(ox+109,ay+13,43);whisk(ox+110,ay-10);bowl(ox-19,ay+88,1.02)
 elif kind=='menu':
  add(f'<rect x="{ox-153}" y="{ay-171}" width="184" height="178" rx="12" fill="{bg}" stroke="{ink}" stroke-width="4"/>')
  for j in range(5):
   add(f'<circle cx="{ox-128}" cy="{ay-138+j*27}" r="6" fill="{green}"/>');line(ox-111,ay-138+j*27,ox+6-rng.randint(5,65),ay-138+j*27,ink,3)
  whisk(ox+140,ay-45);bowl(ox+35,ay+91,.8,True)
 elif kind=='caffeine':
  add(f'<circle cx="{ox}" cy="{ay-105}" r="66" fill="{bg}" stroke="{ink}" stroke-width="4"/>')
  for j in range(12):
   theta=j*math.pi/6;line(ox+math.cos(theta)*53,ay-105+math.sin(theta)*53,ox+math.cos(theta)*60,ay-105+math.sin(theta)*60,ink,2)
  line(ox,ay-105,ox+30,ay-133,accent,6);line(ox,ay-105,ox-22,ay-124,ink,4)
  bowl(ox-83,ay+92,.7,True);bowl(ox+83,ay+92,.7,True)
  add(f'<ellipse cx="{ox+83}" cy="{ay+58}" rx="40" ry="11" fill="{accent}" opacity=".85"/>')
 elif kind=='money':
  medallion(ox-100,ay-86,'$');medallion(ox+82,ay-98,'€')
  add(f'<path d="M{ox-93} {ay-17}l45 -32 38 17 46-55 49 22" fill="none" stroke="{ink}" stroke-width="5" stroke-linejoin="round"/>')
  bowl(ox,ay+95,.85)
 elif kind=='media':
  add(f'<rect x="{ox-145}" y="{ay-142}" width="172" height="104" rx="14" fill="{ink}"/><rect x="{ox-112}" y="{ay-160}" width="61" height="27" rx="5" fill="{ink}"/><circle cx="{ox-59}" cy="{ay-89}" r="38" fill="{green}" stroke="{bg}" stroke-width="5"/><circle cx="{ox-59}" cy="{ay-89}" r="19" fill="{ink}"/>')
  for j in range(4):add(f'<rect x="{ox+50}" y="{ay-147+j*31}" width="{116-j*17}" height="15" rx="4" fill="{accent}" opacity=".8"/>')
  bowl(ox+15,ay+102,.87)
 elif kind=='dessert':
  for j in range(3):
   x=ox-125+125*j;y=ay-rng.randint(50,108)
   add(f'<rect x="{x-36}" y="{y}" width="72" height="47" rx="14" fill="{accent}" stroke="{ink}" stroke-width="3"/><path d="M{x-36} {y+14}h72" stroke="{green}" stroke-width="12"/>')
  bowl(ox,ay+85,.88,True)
 else: # travel
  add(f'<circle cx="{ox}" cy="{ay-93}" r="82" fill="{bg}" stroke="{ink}" stroke-width="3"/><path d="M{ox} {ay-164}l19 51 51 20-51 20-19 51-20-51-50-20 50-20Z" fill="{green}" stroke="{ink}" stroke-width="3"/>')
  add(f'<path d="M{ox-175} {ay+6}C{ox-120} {ay-70},{ox+63} {ay+14},{ox+177} {ay-35}" fill="none" stroke="{accent}" stroke-width="5" stroke-dasharray="7 14"/>')
  for x,y in [(ox-175,ay+6),(ox+177,ay-35)]:add(f'<circle cx="{x}" cy="{y}" r="9" fill="{accent}" stroke="{ink}" stroke-width="2"/>')
  bowl(ox,ay+104,.82)
 # Text panel using measured-ish wrapping; omit long corrupted translated titles.
 # Actual article title remains in page H1, image labels convey editorial theme.
 def wrap(s,n=18):
  words=s.split();lines=[];line0=''
  for w in words:
   if line0 and len(line0+' '+w)>n:lines.append(line0);line0=w
   else:line0=(line0+' '+w).strip()
  if line0:lines.append(line0)
  return lines[:3]
 upper=topic.upper()
 topic_size=18 if len(upper)<=31 else 15
 add(f'<text x="{tx}" y="187" font-family="Arial,sans-serif" font-size="{topic_size}" font-weight="700" letter-spacing="2" fill="{ink}">{esc(upper)}</text><path d="M{tx} 205h68" stroke="{accent}" stroke-width="7" stroke-linecap="round"/>')
 # Width based on 430px field, typographic editorial hierarchy and wrapping.
 lines=wrap(label,15);fs=54 if max(map(len,lines))<=13 else 44
 if len(lines)==1 and len(lines[0])<10:fs=64
 for j,w in enumerate(lines):add(f'<text x="{tx}" y="{285+j*67}" font-family="Georgia, serif" font-size="{fs}" fill="{ink}">{esc(w)}</text>')
 sub='ILUSTRACIÓN EDITORIAL' if lang=='es' else 'ILUSTRAÇÃO EDITORIAL'
 add(f'<text x="{tx}" y="568" font-family="Arial,sans-serif" font-size="15" font-weight="700" letter-spacing="2" fill="{ink}">{sub}</text>')
 add(f'<circle cx="{tx+4}" cy="594" r="4" fill="{accent}"/><text x="{tx+18}" y="600" font-family="Arial,sans-serif" font-size="15" fill="{ink}">{"Té, cultura y viajes" if lang=="es" else "Chá, cultura e viagens"}</text></svg>')
 return ''.join(f),desc,image_title,kind,place

def build_illustrations(posts,out):
    rows=[]
    for lang,items in posts.items():
        for p in items:
            data,alt,title,kind,place=svg(p,lang)
            slug=Path(p['route']).parent.name
            year,month=Path(p['route']).parts[-4:-2]
            filename=f'assets/illustrations/{lang}/{year}-{month}-{slug}.svg'
            target=out/filename;target.parent.mkdir(parents=True,exist_ok=True);target.write_text(data,encoding='utf8')
            p['illustration']={'path':filename,'alt':alt,'title':title,'width':1200,'height':675}
            rows.append({'article':p['route'],'source':p['source'],'lang':lang,'image':filename,'alt':alt,'title':title,'theme':kind,'subject':place,'bytes':target.stat().st_size,'sha256':hashlib.sha256(data.encode()).hexdigest()})
    assert len(rows)==420 and len({r['sha256'] for r in rows})==420 and len({r['image'] for r in rows})==420
    return {'images':len(rows),'total_bytes':sum(r['bytes'] for r in rows),'art_type':'original procedural editorial vector illustrations; not photographs','width':1200,'height':675,'themes':dict(Counter(r['theme'] for r in rows)),'images_by_article':rows}
