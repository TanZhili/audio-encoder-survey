"""Verify three matched outputs: native PowerPoint objects, actual rendered PDF, offline HTML.
Requires the same dependencies as scripts/validate.py plus python-pptx. Render to
qa/three-routes/audio-encoder-three-routes.pdf with LibreOffice Impress before running.
"""
from zipfile import ZipFile
from collections import Counter
from itertools import combinations
from hashlib import sha256
import json, unicodedata, re
from bs4 import BeautifulSoup
from lxml import etree
from pptx import Presentation
from playwright.sync_api import sync_playwright
import pymupdf as fitz
from three_routes_content import *
from three_routes_graph import paths
Q=ROOT/'qa/three-routes';doc=ROOT/'audio-encoder-survey.html';pdf=Q/(Path(DECK).stem+'.pdf');pp=Presentation(ROOT/DECK); D=fitz.open(pdf);soup=BeautifulSoup(doc.read_bytes(),'html.parser');pkg=json.loads(soup.select_one('#research-data').string);check(pkg)
def norm(z):return ''.join(unicodedata.normalize('NFKC',z).split())

def check_render_page(sl,page):
    geom=[];nodes=0;cells=0
    for s in sl.shapes:
        x,y,w,h=(getattr(s,i).pt for i in ('left','top','width','height'))
        if s.has_table:
            yy=y
            for row in s.table.rows:
                xx=x
                for c,width in zip(row.cells,[col.width.pt for col in s.table.columns]):
                    geom.append(('cell / '+c.text[:28],xx,yy,width,row.height.pt,c.text));xx+=width;cells+=1
                yy+=row.height.pt
        elif s.has_text_frame and s.text.strip():
            geom.append((s.name,x,y,w,h,s.text));nodes+=s.name.startswith('Node / ')
    ctr=Counter();errors=[];errors_txt=[];blocks=page.get_text('rawdict')['blocks'];chars=[(c['c'],c['bbox']) for b in blocks if b.get('type')==0 for l in b['lines'] for v in l['spans'] for c in v['chars'] if c['c'].strip()];gaps=[]
    for tag,x,y,w,h,t in geom:
        # Associate rendered glyphs by centre position. An overflow past the defined shape or native cell loses glyphs.
        z=[(v,b) for v,b in chars if x-.35 <= (b[0]+b[2])/2 <= x+w+.35 and y-.35<=(b[1]+b[3])/2<=y+h+.35];text=''.join(v for v,b in z)
        if norm(text)!=norm(t):errors_txt.append((tag,norm(t),norm(text)))
        if not z:continue
        ex=min(b[0] for _,b in z);ey=min(b[1] for _,b in z);er=max(b[2] for _,b in z);eb=max(b[3] for _,b in z)
        if ex<x-1.6 or er>x+w+1.6 or ey<y-2.0 or eb>y+h+2.0:errors.append((tag,[round(n,1) for n in (ex-x,ey-y,x+w-er,y+h-eb)]))
        if tag.startswith('Node / '):gaps.append(min(ex-x,x+w-er))
        ctr['visible_text_shapes_or_cells']+=1
    assert not errors_txt,('PDF does not reproduce full original text inside its object',page.number+1,errors_txt)
    assert not errors,('rendered glyph bounding boxes exceed native object bounds',page.number+1,errors)
    assert all(min(a[1],a[2])>=0 and a[1]+a[3]<=961 and a[2]+a[4]<=540 for a in geom)
    for a,b in combinations(geom,2):
        ox=min(a[1]+a[3],b[1]+b[3])-max(a[1],b[1]);oy=min(a[2]+a[4],b[2]+b[4])-max(a[2],b[2]);assert ox<=1.1 or oy<=1.1,('overlapping text rectangles',a[0],b[0],ox,oy)
    return dict(native_nodes=nodes,native_table_cells=cells,all_text_boxes_cells=int(ctr['visible_text_shapes_or_cells']),visible_characters=len(norm(page.get_text())),roadmap_min_horizontal_ink_padding_pt=round(min(gaps),2) if gaps else None)

assert len(D)==len(pp.slides)==3
assert [m['id'] for m in soup.select('main > section')[:3]]==['three-brief','three-budget','three-own'];assert soup.select_one('.br-cta')['href']==DECK
res=[]
with ZipFile(ROOT/DECK) as z:
    assert z.testzip() is None
    for i,sl in enumerate(pp.slides,1):
        e=etree.fromstring(z.read(f'ppt/slides/slide{i}.xml'));ns={'p':'http://schemas.openxmlformats.org/presentationml/2006/main','a':'http://schemas.openxmlformats.org/drawingml/2006/main'};assert len(e.xpath('.//p:pic',namespaces=ns))==0
        con=e.xpath('.//p:cxnSp',namespaces=ns);tables=e.xpath('.//a:tbl',namespaces=ns);assert (len(con)==len(paths()) if i==1 else not con) and len(tables)==(1 if i==2 else 0)
        assert sl.slide_layout.name=='1_Chinese text page' and sl.has_notes_slide and 'https://' in sl.notes_slide.notes_text_frame.text
        d=check_render_page(sl,D[i-1]);d.update(slide=i,connectors=len(con));res.append(d)
        assert TITLES[i-1] in D[i-1].get_text();assert ROOT.joinpath(DECK).is_file()
    r=[a for a in pp.slides[1].shapes if a.has_table][0].table
    for tag,rec,xmlrow in zip(soup.select('#three-budget tbody tr'),ROWS,list(r.rows)[1:]):
        assert [norm(cell.get_text()) for cell in tag.select('td')]==[norm(x) for x in rec[:6]]==[norm(c.text) for c in xmlrow.cells]
    for tag in soup.select('[data-br-node]'):
        key=tag['data-br-node'];n=NODES[key];assert [t.text for t in tag.select('text')]==list(n[4:]);assert any(norm(sp.text)==norm(n[4]+n[5]) for sp in pp.slides[0].shapes if sp.has_text_frame)
    for v in OWN:
        for a,b in v['blocks']:assert norm(b) in norm(soup.select_one('#three-own').get_text()) and norm(b) in norm(D[2].get_text())

logs=[];network=[];browser=[]
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=str(next((Path.home()/'.cache/ms-playwright').glob('chromium-*/chrome-linux64/chrome'))),args=['--no-sandbox'])
    for width in [1380,390]:
        ctx=b.new_context(viewport={'width':width,'height':910 if width>700 else 844},offline=True,accept_downloads=True);p=ctx.new_page();p.on('pageerror',lambda e:logs.append(str(e)));p.on('request',lambda r:network.append(r.url) if r.url.startswith(('http://','https://')) else None);p.goto(doc.as_uri()+'#three-brief');p.evaluate('document.fonts.ready');assert p.locator('#br-route-svg g[data-br-node]').count()==22
        over=p.locator('#br-route-svg').evaluate('''s=>[...s.querySelectorAll('g[data-br-node]')].flatMap(g=>{const r=g.querySelector('rect').getBBox();return [...g.querySelectorAll('text')].filter(e=>{const v=e.getBBox();return v.x<r.x||v.x+v.width>r.x+r.width-.5||v.y<r.y-.6||v.y+v.height>r.y+r.height+.6}).map(x=>[g.dataset.brNode,x.textContent])})''');assert not over,over
        assert p.evaluate('document.documentElement.scrollWidth')<=width
        assert p.locator('.br-plain').is_visible()==(width<700)
        p.locator('.br-jump a[href="#three-budget"]').click();p.locator('#three-budget summary').click();assert len(p.locator('#three-budget .br-detail dt').all_text_contents())==11;assert p.locator('#three-budget details').evaluate('d=>d.open')
        p.goto(doc.as_uri()+'#three-own');assert p.locator('#three-own .br-card').count()==3
        p.locator('#three-own summary').click();p.locator('#three-own a[href="#six-detail-bj-pangu"]').click();assert p.locator('#six-detail-bj-pangu').evaluate('e=>e.open')
        if width>700:
            p.goto(doc.as_uri()+'#three-brief');p.locator('#three-brief').screenshot(path=str(Q/'brief-html-map.png'))
            with p.expect_download() as job:p.locator('.br-cta').click()
            assert sha256(Path(job.value.path()).read_bytes()).digest()==sha256((ROOT/DECK).read_bytes()).digest()
        browser.append({'viewport_px':width,'network_requests':len(network),'route_svg_labels_fit':True,'section_navigation_and_source_details':True});ctx.close()
    b.close()
assert not logs and not network,(logs,network)
report={'pptx':DECK,'html':doc.name,'sha256':{f.name:sha256(f.read_bytes()).hexdigest() for f in (ROOT/DECK,doc,pdf)},'render_engine':'LibreOffice Impress 26.2.7.3','slide_checks':res,'native_edits':'no slide-level raster pictures; native nodes/connectors, native table and text boxes','browser_offline':browser,'pptx_download_matches_on_disk':True,'verified_html_vs_pptx':{'graph_nodes':len(NODES),'resource_rows':len(ROWS),'native_table_dimensions':[len(r.rows),len(r.columns)],'project_routes':len(OWN)},'source_status':'Archived public facts / bounded estimates / undisclosed / internal plans distinguished.'};(Q/'validation.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print(json.dumps(report,indent=2,ensure_ascii=False))
