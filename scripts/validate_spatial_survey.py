"""Acceptance checks for the *published* spatial survey. No writes outside qa/ and TMPDIR.
Requires bs4, pymupdf, pillow, node, playwright and a local Chromium installation.
Optional: SPATIAL_CHROMIUM=/path/to/chrome; SPATIAL_PDFS=/path/to/external/pdfs.
"""
from pathlib import Path
import csv, hashlib, io, json, os, re, subprocess, sys, tempfile
from xml.etree import ElementTree as ET
from bs4 import BeautifulSoup
from PIL import Image, ImageStat
import pymupdf
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
HTML = ROOT/'spatial-audio-encoder-survey.html'
LEDGER = ROOT/'ledger/spatial-evidence.json'
SVG = ROOT/'figures/spatial-audio-encoder-paradigms.svg'
PNG = SVG.with_suffix('.png')
REPORT = ROOT/'qa/spatial-validation.json'
IDS = 'overview paradigms frontends encoders datasets examples benchmarks design audit sources'.split()

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def static(data):
    raw = HTML.read_text('utf-8')
    doc = BeautifulSoup(raw,'html.parser')
    assert json.loads(doc.select_one('#spatial-research-data').string) == data
    assert not re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', raw + LEDGER.read_text() + SVG.read_text())
    ids = [t['id'] for t in doc.select('[id]')]
    assert len(set(ids)) == len(ids) and set(IDS) <= set(ids)
    links = [a['href'] for a in doc.select('[href^="#"]')]
    assert all(link[1:] in ids for link in links), set(l[1:] for l in links)-set(ids)
    assert all((ROOT/a['href'].split('#')[0]).is_file() for a in doc.select('a[href]') if not a['href'].startswith(('https://','http://','#')))
    assert not doc.select('[src],[srcset],link,iframe,object,embed,svg image,svg use')
    assert not re.search(r'@import|url\(\s*[\'\"]?(?!#)[a-z/]',doc.style.text,re.I)
    assert all('#'+i in links for i in IDS)
    cards={card['id']:card for card in doc.select('article[data-item=example]')}
    assert len(cards)==len(data['examples'])
    for e in data['examples']:
        card=cards[e['id']]
        assert card and card['data-kind']==e['kind']
        if e['question']:assert card.select_one('.question').get_text()==e['question']
    assert all(src in data['sources'] for v in data['frontends']+data['paradigms'] for src in v['sources'])
    assert len(data['gates'])==5 and len(data['frontends'])>=12
    assert len(doc.select('main > section')) == 9
    assert SVG.read_text() in raw and ET.parse(SVG).getroot().get('id') == 'paradigm-svg'
    scripts = doc.select('script:not([type="application/json"])')
    assert len(scripts)==1 and scripts[0].string
    subprocess.run(['node','--check','-'],input=str(scripts[0].string),text=True,check=True)
    assert len(data['encoders'])>=18 and len(data['datasets'])>=35 and len(data['examples'])>=20
    assert len(data['ablations']) == 8 and len(data['blueprints']) == 3
    actual=[row for row in data['examples'] if row['kind']=='测试原题']
    assert len(actual)>=20 and len(set(row['question'] for row in actual))==len(actual)
    assert sum(bool(row['reference']) for row in actual)>=20
    assert sum(int(row[2].replace(',','')) for row in data['papers']['aura']['tables'][6]['rows'])==1720888
    assert len({s['url'] for s in data['sources'].values()})==len(data['sources'])
    assert {e['paradigm'] for e in data['encoders']}==set('P1 P2 P3 P4'.split())
    for key in ('datasets','encoders','examples','benchmarks'):
        assert len({x['id'] for x in data[key]}) == len(data[key])
        for x in data[key]:
            assert x['locator'] and x['sources'] and set(x['sources'])<=data['sources'].keys(),x['id']
    for x in data['encoders']:
        assert x['stages'] and all(len(s['switches'])==4 and s['objective'] and s['data'] for s in x['stages'])
    for d in data['datasets']:
        assert all(k in d for k in ('dry_sources','unique_audio_hours','rooms_or_configurations','qa_pairs','distance_labels','trajectory','license','max_overlap','split','reported_duration'))
        assert d['unique_audio_hours'] in ('未披露','不适用')
    assert len(doc.select('#benchmarks table[data-bench]'))==len(data['benchmarks'])
    for t in data['benchmarks']:
        rendered=doc.select_one('#bench-'+t['id'])
        assert all(len(r)==len(t['columns']) for r in t['rows']),t['id']
        assert [[c.get_text() for c in row.select('td')] for row in rendered.select('tbody tr')]==t['rows'], t['id']
    for role, rows in [('encoder',data['encoders']),('dataset',data['datasets']),('example',data['examples'])]:
        assert len(doc.select(f'[data-item={role}]'))==len(rows)
    assert len(doc.select('[data-mirror]'))==len(data['encoders'])
    assert all(doc.find(id='ref-'+k) and v['url'].startswith(('http:','https:')) and v['date'] for k,v in data['sources'].items())
    key = next(v for v in data['manifest'].values() if v['rows']==872312)
    assert [key[k] for k in ('unique_audio_ids','unique_rir_ids','unique_unordered_source_rir_keys')]==[18373,17424,872193]
    assert sum(int(r[1].replace(',','')) for r in next(t for t in data['benchmarks'] if t['id']=='audsp-1')['rows'][:14])==20492
    return dict(json_equal=True,unique_ids=len(ids),internal_links=len(links),control_chars=0,external_assets=0,node_check='pass',tables=len(doc.select('table')),benchmark_rows=sum(len(t['rows']) for t in data['benchmarks']))

def paper_checks(data):
    checks={'midasp':{7:['31.6','42.5','44.3'],9:['55.4','33.1','72.6','36.6'],10:['78.9','16.2'],19:['vehicle engine'],20:['Taylor Swift']},
            'audsp':{7:['20,492','7,877','60.18'],8:['95.8','93.2','85.3'],9:['13.47','4.79','62.79'],17:['24.92'],22:['18.25','15.24'],23:['85.79','7.66'],27:['230.11','50.11']},
            'aura':{8:['278,665'],15:['64.63','48.21','80.84'],16:['44.50','34.80'],17:['1.94'],26:['55,008','278,784','514,784','872,312'],27:['tuning fork']}}
    for src in data['sources'].values():
        if src.get('local'): assert sha(ROOT/src['local'])==src['sha256']
    more=os.environ.get('SPATIAL_PDFS')
    if more: checks.update(data['supplement_checks'])
    out={}
    for key, pages in checks.items():
        f=ROOT/data['sources'][key]['local'] if 'local' in data['sources'][key] else Path(more)/(key+'.pdf')
        with pymupdf.open(f) as doc:
            for n, terms in pages.items():
                text=' '.join(doc[int(n)-1].get_text().split())
                for term in terms:
                    assert term in text,(key,n,term)
            out[key]=dict(pages=len(doc),physical_pages=pages,sha256=sha(f))
    return out

BBOX='''() => {
 const texts=[...document.querySelectorAll('#paradigm-svg text')], results=[], errors=[];
 const view=document.querySelector('#paradigm-svg').viewBox.baseVal;
 const box=b=>[b.x,b.y,b.x+b.width,b.y+b.height];
 for (const t of texts){
   const b=box(t.getBBox()), r=box(t.parentNode.querySelector('rect').getBBox());
   if (b[2]<=b[0]||b[3]<=b[1]||b[0]<r[0]+2||b[1]<r[1]+1||b[2]>r[2]-2||b[3]>r[3]-1||r[0]<0||r[1]<0||r[2]>view.width||r[3]>view.height)errors.push([t.textContent,b,r]);
   for(const [p,c] of results)if(b[0]<p[2] && b[2]>p[0] && b[1]<p[3] && b[3]>p[1])errors.push(['overlap',c,t.textContent]);
   results.push([b,t.textContent]);
 }
 return {text_count:texts.length, errors};
}'''

def test_filters(pg,data):
    records={}
    for key,word,field,value in [('encoder','Spatial AuT','paradigm','P3'),('dataset','STARSS23','group','A'),('example','Monster Mountain','collection','SpheraQA')]:
        base=f'[data-item={key}]'
        items=pg.locator(base)
        initial=len(data[key+'s'])
        box=pg.locator('#'+key+'-q')
        def check(n):
            count=pg.locator(base+':visible').count()
            label=pg.locator('#'+key+'-count').inner_text()
            assert count==n and label==f'{n} / {initial}',(key,n,count,label)
            if key=='encoder': assert pg.locator('[data-mirror]:visible').count()==count
        check(initial)
        pg.locator('#'+key+'-'+field).select_option(value)
        check(sum(r[field]==value for r in data[key+'s']))
        box.fill(word)
        expected=items.evaluate_all('(els,v)=>els.filter(e=>e.dataset[v.f]===v.a && e.textContent.toLowerCase().includes(v.q.toLowerCase())).length',dict(f=field,a=value,q=word))
        assert 0<expected<initial,(key,expected)
        check(expected)
        box.fill('__missing__');check(0)
        pg.locator('#'+key+'-reset').click();check(initial)
        if key=='encoder':
            pg.select_option('#encoder-channel','FOA')
            check(sum('FOA' in e['channels'] for e in data['encoders']))
            pg.click('#encoder-reset')
        records[key]=dict(total=initial,query=word,matched=expected,empty=True,reset=True)
    pg.locator('svg [data-route="P4"]').first.click()
    assert pg.locator('#encoder-paradigm').input_value()=='P4'
    assert pg.locator('[data-item=encoder]:visible').count()==sum(e['paradigm']=='P4' for e in data['encoders'])
    pg.click('#encoder-reset')
    return records

def test_calc(pg):
    def val(i):return float(pg.locator('#'+i).inner_text().replace(',',''))
    checks={}
    for t in (10,60,1800):
        pg.fill('#seconds',str(t))
        got=[val('out-'+k) for k in ['shuffle','single','dual','codec','mono']]
        assert got==[t*2.5,t*12.5,t*26,t*75,t*13],got
        checks[str(t)]=got
    for k,v in {'work':120000,'cards':8,'q-h':300,'q-a':200,'render-work':600,'render-q':10,'label-work':300,'label-q':20,'source-hours':1000}.items():pg.fill('#'+k,str(v))
    pg.select_option('#chip','A100')
    got=[val(i) for i in ['hours-h','cost-h','hours-a','cost-a','render-time','label-time','peak-h','peak-a']]
    assert got==[50,400,75,600,60,15,round(312000/989.5,2),round(312000/376,2)],got
    pg.fill('#q-h','0');assert pg.inner_text('#hours-h')=='—'
    pg.fill('#q-h','600');assert val('hours-h')==25
    return dict(tokens=checks,scheduling=got,zero_guard=True)

def downloads(pg,data):
    out={}
    with tempfile.TemporaryDirectory() as name:
        for key,ext in [('ledger','json'),('encoders','csv'),('datasets','csv'),('diagram','svg')]:
            with pg.expect_download(timeout=10000) as event:pg.click('#export-'+key)
            job=event.value
            f=Path(name)/job.suggested_filename
            assert f.suffix=='.'+ext
            job.save_as(f)
            out[key]=dict(name=f.name,bytes=f.stat().st_size)
            if ext=='json':assert json.loads(f.read_text())==data
            elif ext=='svg':assert f.read_bytes()==SVG.read_bytes() and ET.parse(f).getroot().get('id')=='paradigm-svg'
            else:
                rows=list(csv.DictReader(io.StringIO(f.read_text('utf-8-sig'))))
                assert list(rows[0])==list(data[key][0]) and len(rows)==len(data[key])
                for row,item in zip(rows,data[key]):
                    for field,v in item.items():
                        if isinstance(v,(list,dict)):assert json.loads(row[field])==v
                        else:assert row[field]==str(v if v is not None else '')
                out[key].update(rows=len(rows),schema=list(rows[0]))
    return out

def browser_test(browser,width,height,js,data):
    ctx=browser.new_context(offline=True,java_script_enabled=js,accept_downloads=True,viewport={'width':width,'height':height})
    pg=ctx.new_page(); errors=[]; requests=[]
    pg.on('console',lambda msg:errors.append(msg.text) if msg.type=='error' else None)
    pg.on('pageerror',lambda exc:errors.append(str(exc)))
    pg.on('request',lambda req:requests.append(req.url) if req.url!=HTML.as_uri() else None)
    pg.goto(HTML.as_uri(),wait_until='load');pg.evaluate('document.fonts.ready')
    size=pg.evaluate('document.documentElement.scrollWidth')
    assert size<=width,(width,size)
    for k in ('encoder','dataset','example'):
        assert pg.locator(f'[data-item={k}]:visible').count()==len(data[k+'s'])
    assert pg.locator('table[data-bench]:visible').count()==len(data['benchmarks'])
    assert pg.locator('#paradigm-svg').is_visible() and pg.locator('#encoders .recipe').first.is_visible()
    boxes=pg.evaluate(BBOX);assert boxes['text_count']>=60 and not boxes['errors'],boxes
    result=dict(viewport=[width,height],javascript=js,scrollWidth=size,svg=boxes,offline=True)
    if js:
        result.update(filters=test_filters(pg,data),calculator=test_calc(pg),downloads=downloads(pg,data))
        assert pg.evaluate('document.documentElement.scrollWidth')<=width
    else:
        assert '78.9' in pg.inner_text('#benchmarks') and 'Spatial AuT' in pg.inner_text('#encoders')
    assert not errors and not requests,(errors,requests)
    result.update(console_page_errors=errors,network_requests=requests)
    ctx.close();return result

def public_items(data):
    # Release files are optional, not HTML runtime dependencies. If supplied, prove
    # each literal question, option and disclosed label against the pinned versions.
    items=[row for row in data['examples'] if row['kind'] in ('测试原题','开发原题')]
    test=[row for row in items if row['kind']=='测试原题']
    result=dict(test=len(test),test_labeled=sum(row['reference'] is not None for row in test),development=len(items)-len(test),verified_files=0,verified_items=0)
    if not os.environ.get('SPATIAL_PDFS'):return result
    base=Path(os.environ['SPATIAL_PDFS'])
    names={'data/test/metadata.jsonl':'twn_test.jsonl','data/dev/metadata.jsonl':'twn_dev.jsonl','starss23_qa_500/metadata_public.jsonl':'twn_real.jsonl'}
    files={}
    for filename,proof in data['published_splits'].items():
        path=base/names.get(filename,filename)
        if not path.exists():continue
        assert sha(path)==proof['sha256'],filename
        if filename in names:
            rows=[json.loads(line) for line in path.read_text().splitlines()]
            records={row['sample_id']:row for row in rows}
            assert {k:sum(x['level']==k for x in rows) for k in ('L1','L2','L3')}==proof['levels']
            if filename.startswith('starss23'):assert len({x['recording_id'] for x in rows})==62
        else:
            rows=json.loads(path.read_text())['data']
            # The three non-binary subtypes each restart question_id at zero.
            records={(row['question_type'],str(row['question_id'])):row for row in rows}
            if filename=='eval-stage3-nonbinary.json':
                assert len({row['question_id'] for row in rows})==3232 and len(records)==9696
        assert len(records)==len(rows)==proof['rows']
        files[filename]=records
    result['verified_files']=len(files)
    for x in items:
        filename,qid=x['locator'].split(' : ')
        if filename not in files:continue
        obj=files[filename][qid if filename in names else (x['type'],qid)]
        q=obj['question'];a=obj.get('answer')
        if filename in names:
            q+='\n'+'\n'.join(k+') '+obj['option_'+k.lower()] for k in 'ABCD')
            a=obj.get('gold_letter',obj.get('answer_letter'))
            if obj.get('answer_text'):a+=' · '+obj['answer_text']
        assert (q,a)==(x['question'],x['reference']),x['id']
        result['verified_items']+=1
    return result


def main():
    if not __debug__:raise RuntimeError('Do not use python -O to run acceptance checks')
    assert HTML.exists() and LEDGER.exists(), 'Build the spatial archive first'
    data=json.loads(LEDGER.read_text('utf-8'))
    report={'counts':{k:len(data[k]) for k in ('paradigms','frontends','encoders','datasets','examples','benchmarks','ablations','sources')},'static':static(data),'pdf':paper_checks(data)}
    report['release_verification']=public_items(data)
    report['counts'].update(sections=9,blueprints=len(data['blueprints']),gates=len(data['gates']),test_examples=report['release_verification']['test'])
    assert report['release_verification']['test_labeled']>=20
    with Image.open(PNG) as im:
        w,h=im.size;ink=ImageStat.Stat(im.convert('L')).stddev[0]
        root=ET.parse(SVG).getroot()
        assert (w,h)==(int(root.get('width'))*2,int(root.get('height'))*2) and ink>15
        report['png']=dict(width=w,height=h,luminance_std=round(ink,3))
    from build_spatial_survey import chromium
    with sync_playwright() as pw:
        browser=chromium(pw)
        report['chromium']=browser.version
        report['browsers']=[browser_test(browser,w,h,js,data) for w,h in [(1360,900),(390,844)] for js in [True,False]]
        browser.close()
    report.update(status='PASS',errors=0,sha256={str(f.relative_to(ROOT)):sha(f) for f in [HTML,LEDGER,SVG,PNG]})
    REPORT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('PASS',report['counts'],report['static'],report['png'],report['chromium'])

if __name__=='__main__':
    sys.dont_write_bytecode=True
    main()
