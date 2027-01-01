"""Validate static, same-language, non-self recommendations and coverage."""
from pathlib import Path
from lxml import html
from collections import Counter
import argparse, json
p=argparse.ArgumentParser();p.add_argument('--site',type=Path,default=Path('site'));args=p.parse_args()
root=args.site.resolve()
inventory=json.loads((root/'preview-inventory.json').read_text())
paths={root/r for r in inventory['routes']}
inbound=Counter();edges={};pairs=0
for file in sorted(paths):
    loc=file.relative_to(root).parts[0]
    doc=html.fromstring(file.read_bytes())
    cards=doc.xpath('//section[contains(concat(" ", normalize-space(@class)," ")," related ")]//article')
    assert 1<=len(cards)<=3,file
    targets=[]
    for card in cards:
        href=card.xpath('./h3/a/@href')[0]
        target=(file.parent/href).resolve()
        assert target in paths and target!=file and target.relative_to(root).parts[0]==loc,(file,target)
        targets.append(target)
        inbound[target]+=1
    assert len(set(targets))==len(cards),file
    edges[file]=targets;pairs+=len(targets)
def identity(path):return path.relative_to(root).parts[2:]
def sister(path):
    a,b,*tail=path.relative_to(root).parts
    return root.joinpath(*(['pt-br','artigos'] if a=='es' else ['es','articulos']),*tail)
for file,targets in edges.items():
    assert [identity(t) for t in targets]==[identity(t) for t in edges[sister(file)]],file
assert len(paths)==420
assert len(inbound)==420
assert max(inbound.values())<=12
print({'article_pages':len(paths),'recommendation_cards':pairs,'unique_receiving_pages':len(inbound),'maximum_inbound_cards':max(inbound.values())})
