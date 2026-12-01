"""Exercise all lineage views/units; render legible standalone preview from the shipped offline HTML."""
from pathlib import Path
import json,sys,hashlib,datetime,re,xml.etree.ElementTree as ET
from bs4 import BeautifulSoup as B
from playwright.sync_api import sync_playwright
from PIL import Image
R=Path(__file__).resolve().parents[1]; html=R/'audio-encoder-survey.html';s=B(html.read_bytes(),'html.parser');pkg=json.loads(s.select_one('#research-data').string);g=pkg['lineage'];views=json.loads(s.select_one('#lineage-graphics').string); n={v['id']:v for v in g['nodes']};full_edges=set(tuple(e) for e in g['edges']);routes={r['id']:r for r in g['routes']}; qa=R/'qa'; img=R/'figures';img.mkdir(exist_ok=True);errors=[];net=[]; report={}; ns={'s':'http://www.w3.org/2000/svg'}
for k,source in views.items():
 svg=ET.fromstring(source);vg={el.attrib['data-node'] for el in svg.iter() if 'data-node' in el.attrib};eg={(el.attrib['data-edge-from'],el.attrib['data-edge-to'])for el in svg.iter() if 'data-edge-from'in el.attrib}; assert eg<=full_edges and set(n)>=vg
 if k=='all':assert vg==set(n) and eg==full_edges
 if k.startswith('trace-'):
  cs=routes[k[len('trace-'):]]['chains'];assert vg=={i for c in cs for i in c} and eg=={(a,b) for c in cs for a,b in zip(c,c[1:])}
 assert all(x.get('href','').startswith('#stage-') for x in svg.findall('.//s:a',ns));
 assert len(vg)==len([el for el in svg.iter() if 'data-node' in el.attrib]),k
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=str(next((Path.home()/'.cache/ms-playwright').glob('chromium-*/chrome-linux64/chrome'))),headless=True,args=['--no-sandbox']);
 for w,height,dpr in [(1360,900,1.5),(390,844,1)]:
  ctx=browser.new_context(viewport={'width':w,'height':height},device_scale_factor=dpr,offline=True,accept_downloads=True);p=ctx.new_page();p.on('console',lambda m:errors.append(m.text) if m.type=='error' else None);p.on('pageerror',lambda x:errors.append(str(x)));p.on('request',lambda r:net.append(r.url) if r.url.startswith(('http:','https:')) else None)
  p.goto(html.as_uri());p.evaluate('document.fonts.ready');p.locator('#checkpoint-atlas').evaluate('d=>d.open=true'); box=p.locator('#flow-scroll');view=p.locator('#lineage-view');unit=p.locator('#lineage-unit');assert p.locator('#lineage-view option').count()==len(views);assert p.locator('#route-figure').count()==1
  if w>700:
   # The report deliberately clips horizontal overflow. Rasterize the exact SVG in an isolated *unclipped* canvas so all four columns survive PNG export.
   poster=ctx.new_page();raw=p.locator('#route-figure').evaluate('s=>s.outerHTML');poster.set_content('<!doctype html><meta charset="utf-8"><style>*{box-sizing:border-box}html,body{margin:0;padding:0;background:white}svg{display:block}</style>'+raw);poster.evaluate('document.fonts.ready');ps=poster.locator('svg');dims=ps.evaluate('s=>[s.viewBox.baseVal.width,s.viewBox.baseVal.height]');poster.set_viewport_size({'width':int(dims[0]),'height':int(dims[1])});ps.screenshot(path=str(img/'audio-encoder-lineage.png'),animations='disabled');
   points=ps.evaluate('''s=>[...s.querySelectorAll('a[data-node]')].map(a=>{const r=a.querySelector('rect'),ab=r.getBoundingClientRect(),bb=s.getBoundingClientRect();return {k:a.dataset.node,x:ab.right-bb.x-8,y:ab.top-bb.y+8,fill:r.getAttribute('fill')}})''');pix=Image.open(img/'audio-encoder-lineage.png').convert('RGB');fx=pix.width/dims[0];fy=pix.height/dims[1]
   for q in points:
    actual=pix.getpixel((round(q['x']*fx),round(q['y']*fy)));target=tuple(bytes.fromhex(q['fill'][1:]));assert max(abs(x-y) for x,y in zip(actual,target))<4,('PNG clipped at card',q,actual,target)
   poster.close()
  # Sweep geometry over complete graph: for every visible glyph per node ensure no overflow into the next card.
  view.select_option('all');
  overflow=[]
  for mode in ['orig','H200','910B2']:
   unit.select_option(mode);bad=p.evaluate('''()=>[...document.querySelectorAll('#route-figure a[data-node]')].flatMap(a=>[...a.querySelectorAll('text')].filter(t=>!t.closest('[display="none"]')).flatMap(t=>{const b=t.getBBox();return b.x<0||b.x+b.width>Number(a.dataset.width)+.1||b.y<0||b.y+b.height>Number(a.dataset.height)+.1?[a.dataset.node+':'+t.textContent+':'+JSON.stringify([b.x,b.y,b.width,b.height])]:[]}))''');overflow.extend(bad)
  assert not overflow,overflow
  for k in (views.keys() if w>700 else ['overview','family-A','trace-af3','trace-sal','trace-firered','trace-card','all']):
   view.select_option(k);assert p.locator('#route-figure').get_attribute('data-view')==k and p.locator('#lineage-status').inner_text().strip(); assert p.locator('#route-figure a[data-node]').count()>=1
  p.locator('[data-view-target="trace-af3"]').click(); assert 'Audio Flamingo 3' in p.locator('#lineage-status').inner_text() and p.locator('#route-figure [data-node="afchat"]').count()==0
  for mode,expected in [('orig','512×A100'),('H200','162 张'),('910B2','425 张')]:
   unit.select_option(mode);assert expected in p.locator(f'#route-figure [data-node="afw"] [data-show-unit="{mode}"]').text_content(); assert p.locator(f'#route-figure [data-node="afw"] [data-show-unit="{mode}"]').get_attribute('display') is None
  node=p.locator('#route-figure [data-node="afw"]');node.click();assert p.locator('#flow-dialog').is_visible();assert '13,246,961' in p.locator('#flow-detail').inner_text(); assert '512×A100' in p.locator('#flow-detail').inner_text();assert p.locator('#flow-detail a[href^="https://"]').count()>0
  p.locator('#flow-dialog a[href="#stage-af3-2"]').click();p.wait_for_function("document.getElementById('model-af3').open");assert not p.locator('#flow-dialog').is_visible()
  p.locator('[data-view-target="trace-firered"]').click(); assert p.locator('#route-figure [data-edge-from="fr-ts"]').count()==0 and p.locator('#route-figure [data-edge-from="fr-aed"]').count()==2
  p.locator('[data-view-target="trace-sal"]').click();assert p.locator('#route-figure [data-edge-to="salmonn"]').count()==2
  if w<700:
   p.locator('[data-view-target="trace-af3"]').click();p.locator('#flow-zoom').click();assert p.locator('#flow-zoom').get_attribute('aria-pressed')=='true';assert box.evaluate('x=>x.scrollWidth<=x.clientWidth+1');p.locator('#map').scroll_into_view_if_needed();p.locator('#flow-scroll').screenshot(path=str(qa/'branch-mobile-fit.png'));p.locator('#flow-zoom').click();assert box.evaluate('x=>x.scrollWidth>x.clientWidth')
  if w>700:
   view.select_option('trace-af3');unit.select_option('H200');
   with p.expect_download() as di:p.locator('#flow-save').click()
   d=di.value;raw=Path(d.path()).read_bytes();xml=ET.fromstring(raw);assert d.suggested_filename=='audio-lineage-trace-af3-H200.svg';assert len(xml.findall('.//s:a',ns))==3 and all(z.get('href').startswith('https://') for z in xml.findall('.//s:a',ns)); tx=' '.join(xml.itertext());assert '162 张' in tx and '41 张' in tx and '同有效利用率' in tx
   assert p.locator('#route-figure [data-af-inset]').count()==1 and '只训连接器 P' in p.locator('#route-figure [data-af-inset]').text_content();view.select_option('trace-af3-chat');assert 'S4 · 可选 AF3-Chat' in p.locator('#route-figure [data-af-inset]').text_content();view.select_option('overview');unit.select_option('orig');
   with p.expect_download() as di:p.locator('#flow-save').click()
   di.value.save_as(str(img/'audio-encoder-lineage.svg'))
  assert p.evaluate('document.documentElement.scrollWidth')<=w,(w,p.evaluate('document.documentElement.scrollWidth'))
  report[str(w)]={'offline':True,'node_bounds_passed':True,'interactive':True};ctx.close()
 browser.close()
assert not errors and not net,(errors,net); png=img/'audio-encoder-lineage.png';im=Image.open(png);assert im.width>1500 and im.height>1200 and im.convert('RGB').getextrema()!=( (255,255),(255,255),(255,255) ); report.update(graph={'models_in_ledger':len(pkg['models']),'selectable_paths':len(routes),'vertices':len(n),'model_stage_vertices':len(n)-1,'edges':len(full_edges),'offline_views':len(views),'preview_px':im.size},errors=errors,network=net,html_sha256=hashlib.sha256(html.read_bytes()).hexdigest());(qa/'branch-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));print(json.dumps(report,ensure_ascii=False,indent=2))
