"""Representation-first graph: waveform/low-level input -> training objective -> learned representation -> bridge/LLM/output."""
from pathlib import Path
from html import escape as E
from itertools import pairwise
from collections import defaultdict
from functools import lru_cache
from math import ceil
import re,unicodedata,json
from PIL import ImageFont
W,H=1910,1660;CW=268;GAP=42;START=16;FONT="'WenQuanYi Zen Hei','Noto Sans CJK SC','Microsoft YaHei',Arial,sans-serif"
COLS=['原始音频 / 声学输入','表示学习目标','得到的表示特性','接入方式','LLM / 共享主干','最终能力']
COLORS={'input':('#f2f7fb','#35647a','#e0edf4'),'train':('#fff6e4','#94631c','#f7e6c4'),'representation':('#e8f3ee','#2f725d','#d1e8dc'),'milestone':('#e5f1f8','#226887','#cce3ee'),'bridge':('#f4eff9','#70558b','#e6d9ef'),'output':('#edf5ee','#4b7651','#d5e8d7')}
UNIT={'orig':'原设备','H200':'H200','910B2':'910B2'}

def lns(path):return [[v.strip() for v in l.split('|')] for l in Path(path).read_text().splitlines() if l.strip() and not l.startswith('#')]
def wrap(text,limit,size):
    toks=re.findall(r'[A-Za-z0-9][A-Za-z0-9.,/:+×%-]*|\s+|.',text);out=[];buf='';width=0
    for t in toks:
        wt=sum(1.04 if unicodedata.east_asian_width(c) in ('W','F') else .37 if c==' ' else .73 for c in t)*size
        if buf and width+wt>limit:out.append(buf.rstrip());buf='';width=0
        if not buf and t.isspace():continue
        buf+=t;width+=wt
    if buf:out.append(buf.rstrip())
    return out or ['']
@lru_cache(None)
def font(size):return ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',round(size*4))
def measure(s,size):return font(size).getlength(s)/4
def text(x,y,s,size=14,color='#1d383b',weight=400,limit=0,extra=''):
    if limit and measure(s,size)>limit:
        size=max(11.5,size*limit/measure(s,size))
    return f'<text x="{x}" y="{y}" font-size="{size:.2f}" font-weight="{weight}" fill="{color}" {extra}>{E(s)}</text>'

def load(ledger,models,resources,peaks,ref):
    model_ids={m['id'] for m in models};stage_ids={f'{m["id"]}-{i}' for m in models for i in range(1,len(m['stages'])+1)};nodes=[]
    for row in lns(Path(ledger)/'representation-nodes.psv'):
        k,col,rr,kind,badge,title,form,props,examples,resids,refs=row; k=k.strip();resids=resids.split() if resids.strip()!='-' else []
        assert set(resids)<=resources.keys(),(k,resids);stage=[]
        for m in models:
            for i,s in enumerate(m['stages'],1):
                if any(k.lower() in str(v).lower() for v in [title,form,props,examples]) and (f'{m["id"]}-{i}' in stage_ids):stage.append(f'{m["id"]}-{i}')
        nodes.append(dict(id=k,col=int(col),row=int(rr),kind=kind,badge=badge,title=title,form=form,props=props,examples=examples,res=resids,refs=[ref(x) for x in refs.split()] if refs!='-' else [],stages=stage,note=props+'；代表模型：'+examples))
    by={n['id']:n for n in nodes};assert len(by)==len(nodes)
    routes=[]
    for row in lns(Path(ledger)/'representation-paths.psv'):
        k,group,comb,chains,binding=row; group=group.strip();k=k.strip();assert group in model_ids,(k,group);cs=[x.split() for x in chains.split(';')];assert all(c[0]=='wave' and set(c)<=by.keys() for c in cs),(k,cs);routes.append(dict(id=k,group=group,name=k,combination=comb,binding=dict(x.split('=',1) for x in binding.split(';')),chains=cs))
    edges=[];e_routes=defaultdict(list)
    for r in routes:
        for e in sorted({x for c in r['chains']for x in pairwise(c)}):e_routes[e].append(r['id'])
    for (a,b),rr in e_routes.items():edges.append(dict(a=a,b=b,routes=rr,kind='and' if len(rr)>1 and b in ('asr-repr','sound-repr','multi-repr') else 'path'))
    assert {r['group'] for r in routes}==model_ids,(model_ids-{r['group'] for r in routes})
    return dict(version='representation-first-v1',nodes=nodes,routes=routes,edges=edges,columns=COLS,dimensions=[W,H],semantics='The same representation-characteristic node can be reached by different objectives; no weights are merged unless a route explicitly says so.')

def paths_for(g,route_ids):
    by={n['id']:n for n in g['nodes']};rs=[r for r in g['routes'] if r['id'] in route_ids];ids={x for r in rs for c in r['chains']for x in c};es={(e['a'],e['b']) for e in g['edges'] if any(r['id'] in e['routes'] for r in rs)};return rs,ids,es

def make_views(g):
    allids={n['id'] for n in g['nodes']};allr=[r['id'] for r in g['routes'];];
