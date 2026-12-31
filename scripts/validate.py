from pathlib import Path
from bs4 import BeautifulSoup as BS
from playwright.sync_api import sync_playwright
from urllib.parse import urldefrag
import json,hashlib,base64,re,subprocess,csv,io,sys,datetime
import pymupdf
R=Path(__file__).resolve().parents[1];out=R/'qa';p=R/'audio-encoder-survey.html';blob=p.read_bytes();s=BS(blob,'html.parser');pkg=json.loads(s.find(id='research-data').string); assert pkg==json.loads((R/'ledger/evidence.json').read_text());h=lambda b:hashlib.sha256(b).hexdigest()
models=pkg['models'];stages=sum(len(m['stages']) for m in models);sr=pkg['sources'];cost=pkg['resources']; pd=R/'sources';
assert len(models)==len(s.select('.model')) and stages==len(s.select('article.stage')); assert all(len(x.select('dt'))==len(x.select('dd'))==5 for x in s.select('.stage')); assert set('ABCDEFGHIJ')=={m['route'] for m in models}
ids=[t['id'] for t in s.select('[id]')];assert len(ids)==len(set(ids)); links=[a['href']for a in s.select('a[href]')]; assert not {a[1:]for a in links if a.startswith('#')}-set(ids); assert not s.select('script[src],link[rel="stylesheet"],img[src^="http"],iframe,object,foreignObject');assert not re.search(b'[\x00-\x08\x0b\x0c\x0e-\x1f]',blob)
for k,x in sr.items():
 z=(pd/x['file']).read_bytes();assert x['bytes']==len(z) and x['sha256']==h(z),k
 if x['file'].endswith('.pdf'):assert z.startswith(b'%PDF-')
 if x['file'].endswith('.json'):json.loads(z)
assert len({urldefrag(a)[0] for a in links if a.startswith('https://')})==sum(x['used']for x in sr.values())==len(s.select('.sourcelist li'))
for k in ['af3','af3final','fire2','rwthpdf','af2final','qwen2']:
 z=pymupdf.open(pd/sr[k]['file']);assert len(z)==sr[k]['pages'];z.close()
def page(k,i):
 with pymupdf.open(pd/sr[k]['file']) as d:return ' '.join(d[i-1].get_text().split())
assert '512 NVIDIA A100' in page('af3final',26) and '128 NVIDIA A100' in page('af3',19);assert '128×A100' in page('af3final',41) and '13,246,961' in page('af3final',26);assert 'post-hoc by freezing the encoder and decoder' in page('fire2',4);assert 'pre-trained weights from the encoder of FireRedASR2-AED' in page('fire2',5)
assert cost['af512']['count']==512 and cost['af512']['targets']['H200']['cards']==162 and cost['af128']['targets']['910B2']['cards']==107; assert all(cost[k]['card_hours'] is None for k in ['af128','af512','nd','step21']);assert [cost[k]['card_hours']for k in ['af2a','af2b','af2c']]==[12288,15360,1536];assert sum(cost[k]['card_hours']for k in ['af2a','af2b','af2c'])==29184 and cost['jp-run']['card_hours']==224
at=pkg['af_tables'];assert len(at['caption_rows'])==32 and sum(r[1] for r in at['caption_rows'])==13246961;assert len(at['recipe_rows'])==51 and at['core_weighted_subtotals']==[11373659,14163200,17976759,0,470000];assert pkg['musicqa_counts']=={'mupre':{'records':42867,'distinct_audio_names':4763},'muft':{'records':70011,'distinct_audio_names':7779}}
old=(R/'legacy/audio-encoder-free.pdf').read_bytes();assert base64.b64decode(s.select_one('a[download]')['href'].split(',',1)[1])==old
for entry in pkg['legacy']:
 name=entry['file']; saved=(R/'legacy'/name).read_bytes()
 assert len(saved)==entry['bytes'] and h(saved)==entry['sha256'],name
 original=R.parent/'encoder-free'/name
 if original.is_file() and name.startswith('audio-encoder-free.'):
  assert saved==original.read_bytes(),name
subprocess.run(['node','--check',str(R/'scripts/ui.js')],check=True)
errors=[];network=[];layouts=[]; interactive={};
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=str(next((Path.home()/'.cache/ms-playwright').glob('chromium-*/chrome-linux64/chrome'))),headless=True,args=['--no-sandbox'])
 for w,ht in [(1360,900),(390,844)]:
  ctx=b.new_context(viewport={'width':w,'height':ht},offline=True,accept_downloads=True);pg=ctx.new_page();pg.on('pageerror',lambda e:errors.append(str(e)));pg.on('console',lambda m:errors.append(m.text) if m.type=='error' else None);pg.on('request',lambda x:network.append(x.url) if x.url.startswith(('https://','http://')) else None);pg.goto(p.as_uri());pg.evaluate('document.fonts.ready'); assert pg.locator('#hits').inner_text()==f'显示 {len(models)} / {len(models)} 组'
  assert pg.locator('.model:visible').count()==len(models); wid=pg.evaluate('document.documentElement.scrollWidth');assert wid<=w,(w,wid);pg.screenshot(path=str(out/f'cover-{w}.png'))
  pg.locator('#checkpoint-atlas').evaluate('d=>d.open=true')
  assert pg.locator('.figwrap svg').bounding_box()['width']>850; pg.locator('.figwrap').scroll_into_view_if_needed();pg.locator('.figwrap').screenshot(path=str(out/f'map-{w}.png'));assert pg.locator('.figwrap').evaluate('e=>e.scrollWidth>=e.clientWidth');
  pg.locator('#search').fill('FireRed');assert pg.locator('.model:visible').count()>=1;pg.locator('#route').select_option('C');assert pg.locator('.model:visible').count()==1;pg.locator('#expand').click();assert pg.locator('#model-fire').evaluate('e=>e.open');assert '冻结' in pg.locator('#stage-fire-2').inner_text();pg.locator('#collapse').click();pg.locator('#clear').click();assert pg.locator('.model:visible').count()==len(models);pg.locator('#search').fill('nothing-matches-000777');assert pg.locator('.model:visible').count()==0;pg.locator('#clear').click()
  pg.evaluate("location.hash='stage-af3-2'");pg.wait_for_function("document.querySelector('#model-af3').open");assert '512' in pg.locator('#stage-af3-2').inner_text();pg.locator('#stage-af3-2').screenshot(path=str(out/f'card-{w}.png'))
  pg.locator('#clock').fill('96');r=pg.locator('#calcout').inner_text();assert '12,288' in r and '107 张' in r
  pg.locator('#ea').fill('0.5');assert '213 张' in pg.locator('#calcout').inner_text();pg.locator('#n').fill('0');assert '正的' in pg.locator('#calcout').inner_text();pg.locator('#n').fill('128');pg.locator('#clock').fill('');assert '卡时未知' in pg.locator('#calcout').inner_text();
  if w>700:
   for ident,ext in [('export','json'),('csv','csv')]:
    with pg.expect_download() as di:pg.locator('#'+ident).click()
    d=di.value;raw=Path(d.path()).read_bytes(); assert d.suggested_filename.endswith('.'+ext)
    if ext=='json':assert pkg==json.loads(raw)
    else:assert len(list(csv.reader(io.StringIO(raw.decode('utf-8-sig')))))==stages+1
   interactive['downloads']='JSON object equals ledger; CSV parsed with stage count'
  layouts.append(dict(viewport=w,document_width=wid,model_filter=True,calculator=True,deep_link=True));ctx.close()
 ctx=b.new_context(java_script_enabled=False,offline=True);pg=ctx.new_page();pg.goto(p.as_uri());pg.locator('#model-af3 summary').click();assert pg.locator('#stage-af3-2').is_visible();ctx.close();b.close()
assert not errors and not network,(errors,network)
result={'file':p.name,'sha256':h(blob),'bytes':len(blob),'model_groups':len(models),'stages':stages,'grouped_routes':len({m['route'] for m in models}),'capability_columns':len(pkg['six_stage']['columns']),'six_stage_routes':len(pkg['six_stage']['routes']),'cited_snapshots':len(s.select('.sourcelist li')),'total_source_files':len(sr),'verified_source_hashes':len(sr),'external_links_checked_against_sources':len(set(a for a in links if a.startswith('https:'))),'layouts':layouts,'without_js_readable':True,'errors':errors,'runtime_network':network,'interactive':interactive,'verified_at':datetime.datetime.now().astimezone().isoformat()};(out/'validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
