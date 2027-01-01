import tempfile
from pathlib import Path
from validate_content import inspect, source_guard

def find(rec,key):
    return next(c for c in rec['checks'] if c['check']==key)

with tempfile.TemporaryDirectory() as td:
    root=Path(td);p=root/'page.html';source=root/'draft.md'
    base='<!doctype html><html lang="es"><head><title>Matcha en Singapur | Matcha Maya</title><meta name="description" content="Guía editorial de ejemplo"><link rel="canonical" href="https://example.org/page/"></head><body><main><h1>Matcha en Singapur</h1><p>Matcha Maya es un personaje ficticio de IA creado por Beach Lover Global Traveler. Suntec City, nana’s green tea.</p><p>El borrador anterior decía «visité»; fue una afirmación eliminada.</p></main></body></html>'
    p.write_text(base);source.write_text('Draft text')
    assert not source_guard(root)
    good=inspect(p,root)
    assert find(good,'encoding.codepoints')['status']=='PASS'
    assert find(good,'trust.ai_persona')['status']=='PASS'
    assert find(good,'language.known_english_leak')['status']=='PASS'
    assert find(good,'trust.experience_claims')['status']=='REVIEW'
    assert any(v['contextual_review'] for v in find(good,'trust.experience_claims')['evidence'])
    p.write_text(base.replace('Suntec City','Suntec City ⁇')+'<!-- [[BLOCKED]] -->')
    source.write_text('Draft text ⁇')
    assert len(source_guard(root))==2
    assert find(inspect(p,root),'encoding.codepoints')['status']=='FAIL'
    p.write_text(base.replace('Matcha Maya es un personaje ficticio de IA creado por Beach Lover Global Traveler.','Matcha Maya no ha visitado.') .replace('Suntec City','matcha-and-cutlery'))
    g=inspect(p,root)
    assert find(g,'trust.ai_persona')['status']=='REVIEW'
    assert find(g,'language.known_english_leak')['status']=='REVIEW'
print('PASS: 8 source/encoding/disclosure/language/context assertions plus protected brand and quoted-experience fixtures')
