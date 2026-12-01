from pathlib import Path
from bs4 import BeautifulSoup as B
import re,json
R=Path(__file__).resolve().parents[1]; src=R/'sources'; out=R/'ledger'; s=B((src/'af3html.html').read_bytes(),'html.parser')
def rows(id):
 t=s.find(id=id).select_one('table'); ret=[]
 for row in t.select('tr'):
  vals=[]
  for e in row.select(':scope>td,:scope>th'):
   for q in e.select('.ltx_note,.ltx_Math,.ltx_cite, .ltx_tag_note'):q.decompose() if not q.find_parent('math') else None
   v=' '.join(e.stripped_strings).strip(); vals.append(v)
  ret.append(vals)
 return ret
# Read the rendered text of each cell in the actual papers. Retain dashes/blank cells rather than assigning an undocumented weight.
def extract(id):
 t=s.find(id=id).select_one('table'); ret=[]
 for tr in t.select('tr'):
  rr=[]
  for td in tr.select(':scope >td,:scope >th'):
   for x in td.select('cite,.ltx_note'):x.decompose()
   text=' '.join(td.stripped_strings).strip(); pieces=text.split()
   if len(pieces)==2 and pieces[0]==pieces[1]:text=pieces[0]
   rr.append(text)
  ret.append(rr)
 return ret
a=extract('A1.T5'); b=extract('A7.T11'); assert len(a[-1])==2 and a[-1][-1]=='13,246,961';assert len(b[0])==8
for i,r in enumerate(b):
 assert len(r)==8,(i,r)
 if i: assert all(x in ['','-','1.0','2.0','3.0','4.0','6.0','8.0'] for x in r[3:]),r
cap=[(r[0],int(r[1].replace(',',''))) for r in a[1:-1]]
# Core foundation subset: does NOT include rows 1–4 whose prose vs. table assignment is disputed.
# Label as a subtotal, not the published full corpus or unique audio. Do not multiply again by Table 12 epochs.
def num(x):
 x=x.lower().replace(',','').replace(' ','');return int(round(float(x.rstrip('k'))*(1000 if x.endswith('k') else 1)))
subs=[sum(num(r[2])*float(r[i]) for r in b[5:] if r[i] not in ['','-']) for i in range(3,8)]
d=dict(caption_rows=cap,caption_published=int(a[-1][-1].replace(',','')),caption_rowsum=sum(v for _,v in cap),recipe_rows=b,core_weighted_subtotals=subs,core_definition='Table 11 rows excluding AudioSkills-XL, LongAudioXL, AF-Think and AF-Chat; sum listed pairs × cell weight; no extra factor for Table 12 epochs; not deduplicated.')
(out/'af-tables.json').write_text(json.dumps(d,indent=2,ensure_ascii=False)); print(len(cap),d['caption_published'],d['caption_rowsum'],len(b)-1,subs)
