"""Verify the default merged process graph, every checkpoint binding, its rendering and the exported pixels."""
from pathlib import Path
import json, hashlib,re,datetime,xml.etree.ElementTree as ET
from itertools import pairwise
from collections import Counter
from bs4 import BeautifulSoup as BS
from PIL import Image
from playwright.sync_api import sync_playwright
import milestones as ms
R=Path(__file__).resolve().parents[1];html=R/'audio-encoder-survey.html';qa=R/'qa';out=R/'figures';qa.mkdir(exist_ok=True);out.mkdir(exist_ok=True);s=BS(html.read_bytes(),'html.parser');pck=json.loads(s.select_one('#research-data').string);g=pck['milestones'];assert g==json.loads((R/'ledger/milestones.json').read_text());N={n['id']:n for n in g['nodes']};T={r['id']:r for r in g['routes']};allE={(e['a'],e['b'])for e in g['edges']};ns={'s':'http://www.w3.org/2000/svg'}; problems=[];net=[]; checks={};sha=lambda b:hashlib.sha256(b).hexdigest();
# Crossing unconnected edges is permissible. Intersecting the interior of another node is not.
for ed in g['edges']:
 pts=ms.points(ed,N)
 for (x,y),(X,Y) in pairwise(pts):
  assert x==X or y==Y,(ed['a'],ed['b'],pts)
  for n in N.values():
   if n['id'] in (ed['a'],ed['b']):continue
   l,t,w,h=n['rect'];rr=l+w;bb=t+h;inside=(x==X and l<x<rr and max(min(y,Y),t)<min(max(y,Y),bb)) or (y==Y and t<y<bb and max(min(x,X),l)<min(max(x,X),rr));assert not inside,('edge crosses card',ed['a'],ed['b'],n['id'],pts)
for i,n in enumerate(g['nodes']):
 l,t,w,h=n['rect'];assert l>=0 and t>=0 and l+w<=ms.W and t+h<=ms.H
 for nxt in g['nodes'][i+1:]:
  x,y,W,H=nxt['rect'];assert not(max(l,x)<min(l+w,x+W) and max(t,y)<min(t+h,y+H)),('cards overlap',n['id'],nxt['id'])

def export(page,name):
 with page.expect_download() as dl:page.locator('#ms-save').click()
 d=dl.value; b=Path(d.path()).read_bytes(); root=ET.fromstring(b);assert root.tag.endswith('svg') and len(root.findall('.//s:a',ns))==len(N);assert all((a.get('href','')=='' or a.get('href','').startswith('https://'))for a in root.findall('.//s:a',ns)); assert not root.findall('.//s:script',ns);assert not any(x.get('display')=='none' for x in root.iter() if 'data-ms-unit' in x.attrib)
 if name:d.save_as(str(out/name))
 return b,d.suggested_filename
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=str(next((Path.home()/'.cache/ms-playwright').glob('chromium-*/chrome-linux64/chrome'))),headless=True,args=['--no-sandbox']);
 for wid,height,scale in [(1440,900,1.5),(390,844,1)]:
  c=browser.new_context(viewport={'width':wid,'height':height},device_scale_factor=scale,offline=True,accept_downloads=True);p=c.new_page();p.on('pageerror',lambda e:problems.append(str(e)));p.on('console',lambda m:problems.append(m.text) if m.type=='error' else None);p.on('request',lambda r:net.append(r.url) if r.url.startswith(('https://','http://')) else None);p.goto(html.as_uri());p.evaluate('document.fonts.ready');fig=p.locator('#milestone-figure');choice=p.locator('#ms-choice');unit=p.locator('#ms-unit');
  assert not p.locator('#shared-atlas').evaluate('el=>el.open');p.locator('#shared-atlas > summary').click()
  assert fig.is_visible() and not p.locator('#checkpoint-atlas').evaluate('el=>el.open') and p.locator('main > section#map #shared-atlas #milestone-figure').count()==1; assert choice.locator('option').count()==len(T)+2; assert p.evaluate('document.documentElement.scrollWidth')<=wid
  for sel in (list(T) if wid>700 else ['ours','af3','af-whisper','sal','firered-time','seed','moshi','card']):
   choice.select_option(sel);r=T[sel];cs=r['chains'];wanted={x for ch in cs for x in ch};want_e={e for ch in cs for e in pairwise(ch)}
   seen=fig.locator('[data-mid][data-active="true"]').evaluate_all('els=>els.map(e=>e.dataset.mid)');seen_e=fig.locator('[data-from][data-active="true"]').evaluate_all('els=>els.map(e=>[e.dataset.from,e.dataset.to])');assert set(seen)==wanted and set(map(tuple,seen_e))==want_e,sel
   if 'asr' in r['selection']:assert r['selection']['asr'] in p.locator('#ms-status').inner_text();assert p.locator('#ms-route-info').is_visible()
  p.locator('[data-ms-select="pair"]').click();assert fig.locator('[data-mid="asr"][data-active="true"]').count()==1 and '不代表已验证成果' in p.locator('#ms-status').inner_text();assert fig.locator('[data-from="asr"][data-active="true"]').count()==2
  for u,a,f in [('orig','512×A100','128×A100'),('H200','162 张 H200','41 张 H200'),('910B2','425 张 910B2','107 张 910B2')]:
   unit.select_option(u);assert a in fig.locator(f'[data-mid="describe"] [data-ms-unit="{u}"]').text_content() and f in fig.locator(f'[data-mid="af3-product"] [data-ms-unit="{u}"]').text_content();assert fig.locator(f'[data-mid="describe"] [data-ms-unit="{u}"]').get_attribute('display')is None
   bad=fig.evaluate('''s=>[...s.querySelectorAll('[data-mid]')].flatMap(a=>{const r=a.querySelector('rect'),w=r.width.baseVal.value,h=r.height.baseVal.value;return [...a.querySelectorAll('text')].filter(t=>!t.closest('[display="none"]')).flatMap(t=>{const b=t.getBBox();return b.x<1||b.x+b.width>w-1||b.y<0||b.y+b.height>h?[[a.dataset.mid,t.textContent,[b.x,b.y,b.width,b.height],w,h]]:[]})})''');assert not bad,bad
  choice.select_option('ours');fig.locator('[data-mid="asr"]').click();assert p.locator('#ms-dialog').is_visible() and 'FireRedASR2-AED encoder' in p.locator('#ms-dialog-body').inner_text();p.locator('#ms-close').click();fig.locator('[data-mid="ours-connect"]').click();txt=p.locator('#ms-dialog-body').inner_text();assert '未' in txt and '用户给定' in txt and p.locator('#ms-dialog-body .refs').count()==0;p.keyboard.press('Escape');assert not p.locator('#ms-dialog').is_visible();
  choice.select_option('af-whisper');fig.locator('[data-mid="describe"]').click();assert p.locator('#ms-dialog-body .refs a').count()>0;p.locator('#ms-dialog-body a[href="#stage-af3-2"]').click();p.wait_for_function("document.getElementById('model-af3').open && !document.getElementById('ms-dialog').open");assert p.locator('#stage-af3-2').is_visible();choice.select_option('pair');
  if wid>700:
   blob,filename=export(p,None);assert filename=='audio-encoder-milestones-pair-910B2.svg' and '425 张 910B2' in blob.decode();unit.select_option('orig');choice.select_option('all');blob,filename=export(p,'audio-encoder-milestones.svg');assert filename=='audio-encoder-milestones-all-orig.svg';poster=c.new_page();poster.set_viewport_size({'width':ms.W,'height':ms.H});poster.set_content('<!doctype html><meta charset="utf-8"><style>html,body{padding:0;margin:0;background:white}svg{display:block}</style>'+blob.decode().split('?>',1)[1]);poster.evaluate('document.fonts.ready');poster.locator('svg').screenshot(path=str(out/'audio-encoder-milestones.png'));pix=Image.open(out/'audio-encoder-milestones.png').convert('RGB');
   for q in poster.locator('svg').evaluate('''s=>[...s.querySelectorAll('[data-mid]')].map(a=>{const r=a.querySelector('rect'),b=r.getBoundingClientRect();return {id:a.dataset.mid,x:b.right-8,y:b.top+8,fill:r.getAttribute('fill')}})'''):
    color=tuple(bytes.fromhex(q['fill'][1:])); seen=pix.getpixel((round(q['x']*scale),round(q['y']*scale)));assert max(abs(a-b) for a,b in zip(color,seen))<5,('clipped PNG',q,seen)
   # Core two routes as a proof crop; not a substitute for the delivered complete graph.
   pix.crop((0,0,pix.width,min(pix.height,round(525*scale)))).save(qa/'milestones-core-crop.png');poster.close();checks['poster_px']=list(pix.size)
  else:
   unit.select_option('orig');p.locator('#ms-zoom').click();v=p.locator('#ms-viewport');assert v.evaluate('e=>e.scrollWidth>e.clientWidth') and p.evaluate('document.documentElement.scrollWidth')<=wid;v.evaluate('e=>e.scrollLeft=e.scrollWidth');p.locator('#ms-zoom').click();assert v.evaluate('e=>e.scrollWidth<=e.clientWidth+1');choice.select_option('all');v.screenshot(path=str(qa/'milestones-mobile-fit.png'))
  checks[str(wid)]={'secondary_graph_opened':True,'legal_paths_checked':len(T) if wid>700 else 8,'geometry_checked_all_units':True,'details_and_jumps':True};c.close()
 browser.close()
assert not net and not problems,(net,problems);checks.update(nodes=len(N),edges=len(allE),public_routes=sum(r['source']=='public' for r in T.values()),private_routes=sum(r['source']=='user'for r in T.values()),groups=len(g['scope_model_ids']),full_report_groups=len(pck['models']),network_requests=net,errors=problems,html_sha256=sha(html.read_bytes()),png_sha256=sha((out/'audio-encoder-milestones.png').read_bytes()),svg_sha256=sha((out/'audio-encoder-milestones.svg').read_bytes()));(qa/'milestone-validation.json').write_text(json.dumps(checks,indent=2,ensure_ascii=False)+'\n');print(json.dumps(checks,indent=2,ensure_ascii=False))
