"""Offline browser acceptance for the six fixed columns, model-bound paths and standalone export."""
from pathlib import Path
from itertools import pairwise
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright
from PIL import Image
import json, hashlib, xml.etree.ElementTree as ET

R=Path(__file__).resolve().parents[1]; pth=R/'audio-encoder-survey.html'; out=R/'qa'; figdir=R/'figures'
G=json.loads((R/'ledger/six-stages.json').read_text()); routes={r['id']:r for r in G['routes']}
feat={r['id'] for r in routes.values() if r['featured']}; ns={'s':'http://www.w3.org/2000/svg'}
err=[]; net=[]; stats={}; sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def cols(key):
    row=routes[key]; by={s['id']:s['col'] for s in row['stops']}; return [[by[i] for i in chain] for chain in row['chains']]
for key,walk in {'gy1':[[3,5]], 'bj-pangu':[[1,2,4]], 'gy2':[[1,5]], 'whisper':[[1,3]], 'whisper-llm':[[3,4]], 'af3':[[3,5]], 'fire':[[1,3,4],[3,3]], 'omni':[[1,3,5]], 'qasr':[[1,3,5,4]], 'seed':[[1,2,4]], 'q30':[[1,2,3,4]], 'mel-asr':[[1,4]], 'mel-general':[[1,5]], 'qvae':[[1]], 'vibe':[[1,4],[3,4]], 'spatial-mi':[[5,6],[2,6,6]], 'spatial-sph':[[5,6],[1,6,6]], 'spatial-aura':[[1,6]]}.items(): assert cols(key)==walk,(key,cols(key))
assert routes['fire']['join']=='分支' and routes['vibe']['join']==routes['spatial-mi']['join']==routes['spatial-sph']['join']=='AND'
assert routes['af3']['transitions'][0]['cost']=='af512' and routes['af3']['stops'][-1]['cost']=='af128'
assert sorted(x['kind'] for x in routes['gy1']['stops'])==['plan','reuse']
assert sorted(x['kind'] for x in routes['bj-pangu']['stops'])==['input','plan','plan']
assert sorted(x['kind'] for x in routes['gy2']['stops'])==['plan','plan']

def xml_export(p):
    with p.expect_download() as job:p.locator('#six-save').click()
    d=job.value; raw=Path(d.path()).read_bytes(); root=ET.fromstring(raw)
    assert not any(el.get('display')=='none' for el in root.iter())
    assert not root.findall('.//s:script',ns) and all(a.get('href','').startswith(('https://',)) or not a.get('href') for a in root.findall('.//s:a',ns))
    return d,raw,root

def track(p):
    p.on('pageerror',lambda e:err.append(str(e)))
    p.on('console',lambda m:err.append(m.text) if m.type=='error' else None)
    p.on('request',lambda r:net.append(r.url) if r.url.startswith(('http://','https://')) else None)

with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=str(next((Path.home()/'.cache/ms-playwright').glob('chromium-*/chrome-linux64/chrome'))),args=['--no-sandbox'])
    for width,height in [(1400,940),(390,844)]:
        ctx=b.new_context(viewport={'width':width,'height':height},device_scale_factor=1,offline=True,accept_downloads=True)
        p=ctx.new_page();track(p);p.goto(pth.as_uri());p.evaluate('document.fonts.ready');p.set_default_timeout(7000)
        sel=p.locator('#six-select');unit=p.locator('#six-currency');fig=p.locator('#six-map'); listing=p.locator('#six-list'); sc=p.locator('#six-scroll')
        assert sel.input_value()=='featured' and p.locator('#six-status').inner_text()==f'显示 {len(feat)} / {len(routes)} 条'
        assert (listing.is_visible() if width<700 else fig.is_visible()) and p.evaluate('document.documentElement.scrollWidth') <= width
        if width<700:
            assert p.locator('#six-text-key a:visible').count()==6, 'Text routes must also label the six columns'
            assert listing.locator('li:visible [data-six-list-unit="orig"]:visible').count()>=len(feat), 'Text routes must show endpoint resources'
            assert listing.locator('li:visible').count()==len(feat);listing.scroll_into_view_if_needed();p.evaluate("document.getElementById('six-atlas').scrollIntoView({block:'start'})");p.screenshot(path=str(out/'six-mobile.png'))
            p.locator('#six-toggle').click();assert fig.is_visible() and sc.evaluate('e=>e.scrollWidth>e.clientWidth')
        for key in (list(routes) if width>700 else ['af3','qasr','mel-general','spatial-mi','spatial-aura']):
            sel.select_option(key);row=fig.locator('g[data-six-route]:visible');assert row.count()==1 and row.get_attribute('data-six-route')==key
            r=routes[key];assert set(row.locator('a[data-six-stop]').evaluate_all('xs=>xs.map(x=>x.dataset.sixStop)'))=={x['id'] for x in r['stops']}
            assert set(map(tuple,row.locator('path[data-six-from]').evaluate_all('xs=>xs.map(x=>[x.dataset.sixFrom,x.dataset.sixTo])')))=={ab for c in r['chains'] for ab in pairwise(c)}
        sel.select_option('g:空间音频路线');assert fig.locator('g[data-six-route]:visible').count()==3
        sel.select_option('g:自研路线');assert fig.locator('g[data-six-route]:visible').count()==3
        sel.select_option('all');
        for u in ('orig','H200','910B2'):
            unit.select_option(u)
            assert fig.locator(f'[data-six-unit="{u}"]:visible').count()==sum(len(r['stops'])+len(r['transitions']) for r in routes.values())
            # Measured glyph extents must fit the node in all three currencies and all routes.
            bad=fig.evaluate('''s=>[...s.querySelectorAll('a[data-six-stop]')].flatMap(a=>{const r=a.querySelector('rect');return [...a.querySelectorAll('text:not([display="none"])')].flatMap(t=>{let b=t.getBBox();return (b.x<1||b.x+b.width>r.width.baseVal.value-1||b.y<0||b.y+b.height>r.height.baseVal.value)?[[a.closest('[data-six-route]').dataset.sixRoute,t.textContent,b.x,b.width,r.width.baseVal.value]]:[]})})''');assert not bad,bad
        sel.select_option('af3');unit.select_option('H200');via=fig.locator('[data-six-route="af3"] [data-six-via]');assert '162 张' in via.locator('[data-six-unit="H200"]').text_content();via.click()
        assert p.locator('#six-dialog').is_visible() and '13,246,961' in p.locator('#six-dbody').inner_text() and '512' in p.locator('#six-dbody').inner_text()
        p.locator('#six-dbody a[href="#stage-af3-2"]').click();assert not p.locator('#six-dialog').is_visible() and p.locator('#model-af3').evaluate('e=>e.open')
        sel.select_option('fire');fig.locator('[data-six-route="fire"] [data-six-stop="ts"]').click();assert '只训线性 CTC' in p.locator('#six-dbody').inner_text();p.keyboard.press('Escape')
        sel.select_option('spatial-mi');fig.locator('[data-six-route="spatial-mi"] [data-six-stop="f"]').click();assert '600 万' in p.locator('#six-dbody').inner_text();p.locator('#six-close').click();
        if width>700:
            sel.select_option('af3');d,buf,root=xml_export(p);assert d.suggested_filename=='audio-encoder-six-stages-af3-H200.svg' and '162 张' in buf.decode() and {x.get('data-six-route') for x in root.iter() if 'data-six-route' in x.attrib}=={'af3'}
            unit.select_option('orig');sel.select_option('featured');d,raw,root=xml_export(p);d.save_as(str(figdir/'audio-encoder-six-stages.svg'))
            assert {x.get('data-six-route') for x in root.iter() if 'data-six-route' in x.attrib}==feat
            poster=ctx.new_page();poster.set_viewport_size({'width':int(root.get('width')),'height':int(root.get('height'))});poster.set_content('<!doctype html><meta charset="utf-8"><style>body{margin:0}svg{display:block}</style>'+raw.decode().split('?>',1)[1]);poster.evaluate('document.fonts.ready');poster.locator('svg').screenshot(path=str(figdir/'audio-encoder-six-stages.png'));im=Image.open(figdir/'audio-encoder-six-stages.png').convert('RGB')
            # Confirm every visible box, including the far-right/final rows, reached the exported pixels.
            for el in poster.locator('[data-six-stop] rect').evaluate_all('xs=>xs.map(x=>{let b=x.getBoundingClientRect();return [Math.round(b.right-8),Math.round(b.top+7),x.getAttribute("fill")]})'):
                x,y,h=el; assert max(abs(a-b) for a,b in zip(im.getpixel((x,y)),bytes.fromhex(h[1:])))<5,(x,y,h)
            stats['featured_poster_px']=list(im.size);poster.close();sel.select_option('all');d,_,root=xml_export(p);d.save_as(str(figdir/'audio-encoder-six-stages-all.svg'))
            assert sum('data-six-route' in el.attrib for el in root.iter())==len(routes)
        else:
            p.locator('#six-toggle').click();assert listing.is_visible();listing.locator('a[href="#six-detail-spatial-mi"]').click();assert p.locator('#six-detail-spatial-mi').evaluate('e=>e.open');assert p.evaluate('document.documentElement.scrollWidth')<=width
        stats[str(width)]='offline; choices, resource units, glyphs, branch-bound links and layout checked';ctx.close()
    ctx=b.new_context(offline=True,java_script_enabled=False);p=ctx.new_page();track(p);p.goto(pth.as_uri());assert p.locator('#six-map [data-six-route]:visible').count()==len(routes);p.locator('#six-detail-spatial-mi summary').click();assert p.locator('#six-record-spatial-mi-f').is_visible();ctx.close();b.close()
assert not net and not err,(net,err)
stats.update(routes=len(routes),public=sum(r['group']!='自研路线' for r in routes.values()),own=sum(r['group']=='自研路线' for r in routes.values()),featured=len(feat),network=net,errors=err,offline_no_js=True,html_sha256=sha(pth),svg_sha256=sha(figdir/'audio-encoder-six-stages.svg'),png_sha256=sha(figdir/'audio-encoder-six-stages.png'))
(out/'six-stage-validation.json').write_text(json.dumps(stats,indent=2,ensure_ascii=False)+'\n');print(json.dumps(stats,indent=2,ensure_ascii=False))
