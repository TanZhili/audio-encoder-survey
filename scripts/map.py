"""Render checkpoint lineages from a grounded node/edge ledger, entirely offline."""
from pathlib import Path
from html import escape as e
from collections import defaultdict
from itertools import pairwise
from math import ceil
import re,unicodedata,json
LANES=[('A','语音自监督'),('B','联合 CTC + AED'),('C','FireRedASR2 的 AED 分支'),('D','Whisper 与二次 AED'),('E','其他监督语音塔'),('F','通用声音、音乐与双塔'),('G','离散语义 / codec'),('H','无独立深塔')]
COLORS={'tower':('#edf5fb','#326689','#d8e9f5'),'middle':('#fff4de','#8e5b16','#f6e5c1'),'join':('#ebf5ef','#166650','#cbe5d7'),'post':('#eef0fa','#525f92','#dfe3f6'),'side':('#fcf1e8','#93552e','#f3dfcf'),'basis':('#f2eff8','#6c558b','#e6dff0')}
PHASES=['获得声学表征','可选：再训练 / 适配','接 LLM 或共享主干','后训练 / 输出支路']
OVERVIEW='w3 afw af3base afchat q2audio luise seed-llm hybrid rw-llm fr-aed fr-ts fr-llm gran-ctc gran-llm whv2 beats salmonn clap af2j mimi moshi shallow mel'.split()
OVERVIEW_ROWS=[1,2,10,21,23,24,26,5,6,36,40,43]
LABELS={('w3','q2audio'):'直接复用 Whisper encoder',('luise','seed-llm'):'用转写监督接入语言模型',('hybrid','rw-llm'):'取联合训练后的 encoder',('fr-aed','fr-llm'):'绕过时间戳头，取 AED encoder',('gran-ctc','gran-llm'):'保留字符 CTC 的声学塔',('clap','af2j'):'取音频塔的稠密表征',('mimi','moshi'):'传入离散音频码',('shallow','mel'):'浅前端直接投影',('whv2','salmonn'):'语音塔',('beats','salmonn'):'声音塔',('whv2','wavllm'):'语音语义塔',('wavlm-base','wavllm'):'说话人 / 声学塔'}
UNIT={'orig':'原卡','H200':'H200','910B2':'910B2'}
# Stub edges of this type connect a reading category to a representative node, never two checkpoints.
BRANCH={'w3':'AED 转写','whv2':'AED 转写','beats':'声音 SSL','wavlm-base':'语音 SSL','luise':'语音 SSL','luise-ml':'语音 SSL','w2b':'对比 SSL','w2l':'对比 SSL','hux':'聚类 SSL','jphu':'语音 SSL','wavlm-l':'语音 SSL','svbrq':'BEST-RQ','usmssl':'BEST-RQ','gemma-small':'专用深塔','hybrid':'CTC+AED','fr-aed':'AED 转写','gran-ctc':'纯 CTC','freeze-ctc':'纯 CTC','owsm':'监督 ASR','q3tower':'多任务 AED','q3asr-t':'监督 AED','q30ssl':'语音 SSL','stepenc':'多任务监督','clap':'音文对比','mert':'音乐 SSL','mhubert':'离散单位','mimi':'神经 codec','shallow':'无深塔','clap-t':'教师信号'}
SOURCE='audio'; CW=282; GAP=29; START=89; FONT="'WenQuanYi Zen Hei','Noto Sans CJK SC','Microsoft YaHei',Arial,sans-serif"

def fmt(x):return f'{x:,.1f}'.removesuffix('.0')
def lns(p):return [x.split('|') for x in p.read_text().splitlines() if x.strip() and not x.startswith('#')]
def splittext(text, px, size):
    # A conservative font-independent width bound; verify actual glyph extents in Chromium.
    toks=re.findall(r'[A-Za-z0-9][A-Za-z0-9.,/:+×%-]*|\s+|.',text); out=[];buf='';w=0
    for t in toks:
        wt=sum(1.04 if unicodedata.east_asian_width(c) in ('W','F') else .37 if c==' ' else .73 for c in t)*size
        if buf and w+wt>px:out.append(buf.rstrip());buf='';w=0
        if not buf and t.isspace(): continue
        buf+=t;w+=wt
    if buf:out.append(buf.rstrip())
    return out or ['']

# Only the short version on the face of the card. Full hardware records/upper bounds remain in the inspector.
RAW={
 'nd':'张数、墙钟未披露','w2base':'64×V100 · 约 1.6 天','w2ls,w2lv':'128×V100 · 分别约 2.3 / 5.2 天','g8or24':'8 GPU（BASE）· 时间未知','hubert-dev':'256 GPU（XL）· 型号/时间未知',
 'jp-run':'4×A100 · 约 56 h / 单次','slam-run':'4 GPU × 4 h；型号未报','sv-cluster':'8×A100 机器；作业规模不明','rwdev':'卡型/数未报；1 轮对照 28.1–32.1 h','fr8':'8 GPU（整组实验）；时长未报',
 'af512':'512×A100 80GB · 墙钟未披露','af128':'128×A100 80GB · 墙钟未披露','gran32':'32×H100 · 660k 步；时长未报','qrl':'仅 RL：32×A100 · ≤1 天','afclap8':'8×A100 80GB · 12 轮，时长未报','af2a,af2b,af2c':'128×A100 · 约 4 天 / 5 天 / 12 h',
 'beatsdev':'SSL：16 GPU · 型号/时间未报','mert64':'64×A100 40GB · 墙钟未披露','wavllm32':'32×V100 · 400k＋150k 步','mu1':'微调说明：1×V100 · 约 2 天','usmtpu':'TPU · 芯片数/时间未知','llama65':'两段合计：4×L40 · 约 65 h','step21':'四段合计 21 天；卡型/数未报','gpt96':'96×A100 · 每段墙钟未报','gpt8':'8×A100 · 4,200 步','moshih':'H100 · 张数/时间未披露','mel16':'16×H100 · 3 遍，墙钟未报','msp16':'16×H200 · 80k 步，墙钟未报','dota12,dota8':'8×A100 · 12帧 85 h / 8帧 120 h','rich8':'8 GPU · <1 天；A100/H100 未分型','card2':'2×A6000 48GB · 每段 1 轮','gem12':'整机 12,288×TPUv4；音频分摊未知','inksys':'GB300 NVL72 系统；卡数/时间未报','owsmm':'64×A100 · 估计 24,600 卡时'}
def costlabels(n,res,peaks):
    key=','.join(n['res']);k=n['id'];rr=[res[i] for i in n['res']];r=rr[0];cs={}
    if k=='shallow': return {u:'无独立造塔环节；不适用' for u in UNIT}
    if k=='gemma-small':return {'orig':'整机 4,096 / 6,144 个 TPUv6e','H200':'音频分摊未知，不折算','910B2':'音频分摊未知，不折算'}
    if k in ('wavlm-base','wavlm-l'):
        cards=32 if k=='wavlm-base' else 64;cs['orig']=f'{cards}×V100 · 墙钟未披露'
        for u in ('H200','910B2'):cs[u]=f'约 {ceil(cards*peaks["V100"]/peaks[u])} 张 · 卡时未知'
        return cs
    assert key in RAW,(k,key);cs['orig']=RAW[key]
    for u in ('H200','910B2'):
        if not all(u in a['targets'] for a in rr):cs[u]='未作换算；见原设备及范围';continue
        ts=[x['targets'][u] for x in rr];cards=ts[0]['cards']; assert all(z['cards']==cards for z in ts)
        prefix={'qrl':'仅 RL：','llamaout':'两段合计：','llamain':'两段合计：','mu':'微调说明：'}.get(k,'');v=[a['card_hours'] for a in ts]; suffix='卡时未知'
        if all(x is not None for x in v):
            if k=='af2j':suffix=f'三段约 {fmt(sum(v))} 卡时'
            elif len(v)>1:suffix='分别约 '+' / '.join(fmt(x) for x in v)+' 卡时'
            else:suffix=('≤ ' if r['status']=='upper' else '约 ')+fmt(v[0])+' 卡时'
        cs[u]=f'{prefix}约 {cards} 张 · {suffix}'
    return cs

def load_graph(ledger,models,resources,peaks):
    mkeys={m['id']:m for m in models};stageids={f'{m["id"]}-{j}' for m in models for j in range(1,len(m['stages'])+1)};nodes=[dict(id=SOURCE,row=0,col=-1,type='source',badge='共享起点',title='音频输入',task='',data='',res=[],stages=[],note='共用的输入类别，不表示相同训练集。',cost={})];routes=[]
    for f in ('lineage-nodes-main.psv','lineage-nodes-audio.psv'):
        for k,r,c,typ,badge,title,task,data,rs,st,note in lns(ledger/f):
            node=dict(id=k,row=int(r),col=int(c),type=typ,badge=badge,title=title,task=task,data=data,res=rs.split(),stages=st.split(),note=note)
            assert set(node['res'])<=resources.keys() and set(node['stages'])<=stageids,(k,rs,st);node['cost']=costlabels(node,resources,peaks);nodes.append(node)
    by={n['id']:n for n in nodes};assert len(by)==len(nodes)
    for k,title,grp,chain in lns(ledger/'lineage-paths.psv'):
        ch=[p.split() for p in chain.split(';')];groups=grp.split();assert set(groups)<=mkeys.keys() and all(c[0]==SOURCE and set(c)<=by.keys() for c in ch);routes.append(dict(id=k,name=title,groups=groups,family=mkeys[groups[0]]['route'],chains=ch))
    edges=sorted({(a,b) for r in routes for c in r['chains'] for a,b in pairwise(c)}); assert all(a==SOURCE or by[a]['col']<by[b]['col'] for a,b in edges); assert {b for a,b in edges if a==SOURCE}==set(BRANCH)
    graph=dict(nodes=nodes,routes=routes,edges=edges,overview=OVERVIEW,edge_semantics={'from_audio':'按音频来源选择的起点，不表示同一语料或权重','solid':'已核查的权重 / 表征接入或训练先后','dashed':'旁路、训练教师或无独立输入深塔的设计选择'},version='branch-map-v1');assert set(by)=={x for edge in edges for x in edge}
    return graph

def make_views(g):
    by={n['id']:n for n in g['nodes']};edges=g['edges'];views={}; routes=g['routes']
    def add(k,name,ids,ee,order=None,chains=None):
        rows=sorted({by[i]['row'] for i in ids if i!=SOURCE}); rows=order if order else rows;assert sorted(rows)==sorted({by[i]['row'] for i in ids if i!=SOURCE})
        views[k]=dict(name=name,nodes=[SOURCE]+sorted(set(ids)-{SOURCE},key=lambda j:(by[j]['col'],by[j]['row'])),edges=[list(e) for e in ee],rows=rows,chains=chains or [])
    ns={SOURCE,*OVERVIEW};add('overview','代表分支',ns,[e for e in edges if set(e)<=ns],OVERVIEW_ROWS)
    add('all','完整谱系',by,edges)
    for family,label in LANES:
        chosen=[r for r in routes if r['family']==family]; ns={j for r in chosen for c in r['chains'] for j in c};ee=sorted({p for r in chosen for c in r['chains'] for p in pairwise(c)});add('family-'+family,label,ns,ee)
    for r in routes:
        ns={x for c in r['chains'] for x in c};ee=sorted({p for c in r['chains'] for p in pairwise(c)});add('trace-'+r['id'],r['name'],ns,ee,chains=r['chains'])
    return views

def text(x,y,s,size=15,color='#18363d',weight=400,attrs=''):
    return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{color}" {attrs}>{e(s)}</text>'
def nodetext(n):
    # Each row in a given node has one assignment, even if the official sequence continues elsewhere.
    vals=[('badge','',n['badge'],12.5),('title','',n['title'],18),('task','任务',n['task'],14.5),('data','数据',n['data'],14.5)]
    layout=[];yy=19
    for key,label,val,sz in vals:
        ls=splittext(val,CW-(63 if label else 25),sz);layout.append((key,label,ls,sz,yy));yy+=max(1,len(ls))*(sz+3.5)+(3 if key=='badge' else 4)
    modes={u:splittext(n['cost'][u],CW-64,14) for u in UNIT};base=yy+1;hh=base+(max(map(len,modes.values()))-1)*17+12
    return layout,modes,base,int(hh+1)

def svg(g,view,lookup=None,vid='overview'):
    by=lookup or {n['id']:n for n in g['nodes']};ids=view['nodes'];edges=view['edges'];rows=view['rows'];verts=[by[j] for j in ids if j!=SOURCE];cols=sorted({n['col'] for n in verts}); idx={c:i for i,c in enumerate(cols)}
    afdetail=(vid=='family-D' or vid in ('trace-af3','trace-af3-chat')) and 'af3base' in ids
    nd={n['id']:nodetext(n) for n in verts};row_h={r:max(nd[n['id']][3] for n in verts if n['row']==r) for r in rows};W=START+len(cols)*(CW+GAP)-GAP+16; ys={}; ypos=125
    for r in rows:ys[r]=ypos;ypos+=row_h[r]+19
    H=ypos+13;xy={n['id']:(START+idx[n['col']]*(CW+GAP),ys[n['row']],nd[n['id']][3]) for n in verts};paneH=H
    afsteps=[('S1 · 对齐','只训连接器 P','转写、分类、声音描述','基础行小计 ≈1,137 万加权对','1 轮'),('S2 · 打开声学塔','训 E＋P；冻语言主干','扩充短音频识别与理解','基础行小计 ≈1,416 万加权对','1 轮'),('S3 · 全量微调','训 E＋P＋L','短音频技能问答与推理','基础行小计 ≈1,798 万加权对；另加技能集','1 轮'),('S3.5 · 得到 AF3','只训语言侧 LoRA','长音频问答、按需推理','LongAudio-XL 约 100 万对；AF-Think 25 万对','2 轮')]
    if vid=='trace-af3-chat' or vid=='family-D': afsteps.append(('S4 · 可选 AF3-Chat','恢复全量微调','多音频多轮对话','约 7.5 万对话；另混 47 万个助手样本','2 轮'))
    if afdetail: H+=len(afsteps)*37+109
    ctag='原卡 = 作者作业；未报 ≠ 零' if len(cols)>=3 else '阶段数据，不跨段相加';vwmin=min(W,1070 if len(cols)>2 else (670 if len(cols)==2 else 360));modeheight='等利用率、标称 FP16 情景；非实测，也非最低张数。'
    parts=[f'<svg id="route-figure" xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" style="--flow-min:{vwmin}px;--flow-native:{W}px;font-family:{FONT}" role="group" aria-labelledby="diagram-title diagram-desc"><title id="diagram-title">音频训练多分支流程图 · {e(view["name"])}</title><desc id="diagram-desc">各分支按初始化权重、监督方式及是否接入 LLM 相连。起点表示数据选择；虚线表示旁路、架构选择或教师。节点列出本阶段任务、数据量、资源，可打开出处。</desc><defs>']
    for key,color in [('input','#9baea9'),('step','#24806a'),('aside','#ac7139'),('design','#897098')]:parts.append(f'<marker id="ga-{key}" viewBox="0 0 10 8" refX="9" refY="4" markerWidth="7" markerHeight="6" orient="auto"><path d="M0 0 L10 4 L0 8 Z" fill="{color}"/></marker>')
    heading=('音频与语音训练谱系  /  ' if len(cols)>1 else '路线  /  ')+view['name'];parts.extend(['</defs>',f'<rect width="{W}" height="{H}" rx="9" fill="#fafcf9"/>',text(15,27,heading,18,'#124c46',700),text(15,50,ctag,13,'#436259')]);
    if len(cols)>=3:
        for u,label in UNIT.items():
            ds=''+(' display="none"' if u!='orig' else '');ms='原设备与训练耗时' if u=='orig' else f'{label}：'+modeheight
            parts.append(text(W-455,28,ms,13,'#476157',500,'data-show-unit="'+u+'"'+ds))
    parts.append('<g aria-hidden="true">');
    for c in cols:
        xx=START+idx[c]*(CW+GAP);colc=['#2e6281','#916221','#1c654e','#5c6388'][c];bg=['#f1f6f8','#fbf8ed','#e6f3eb','#f2f3fa'][c];parts.extend([f'<rect x="{xx-6}" y="69" width="{CW+12}" height="{paneH-77}" rx="7" fill="{bg}"/>',text(xx+4,97,'0'+str(c+1)+'   '+PHASES[c],15,colc,700)])
    parts.append('</g>'); outgoing=defaultdict(list);incoming=defaultdict(list)
    for a,b in edges:outgoing[a].append(b);incoming[b].append(a)
    if SOURCE in ids:
        parts.append('<g data-node="audio" aria-label="共同起点：音频输入"><rect x="9" y="78" width="60" height="32" rx="7" fill="#173f40"/>'+text(17,100,'音频输入',11.7,'#ffffff',700)+'</g>')
    edlabels=[]; tabs=[]
    for a,b in edges:
        x2,y2,h2=xy[b];ins=sorted(incoming[b],key=lambda j:by[j]['row']); ty=y2+h2/2+(ins.index(a)-(len(ins)-1)/2)*27
        mode='input' if a==SOURCE else 'design' if a=='shallow' else 'aside' if b in ('fr-ts','llamaout') or a=='clap-t' else 'step';color={'input':'#a9b9b4','step':'#24806a','design':'#897098','aside':'#ac7139'}[mode];dash={'input':'2 5','design':'7 4','aside':'5 4','step':''}[mode]
        if a==SOURCE:
            path=f'M39 110 V{ty:g} H{x2-3:g}';tabs.append((ty,BRANCH[b]))
        else:
            x,y,h=xy[a]; sx=x+CW; sy=y+h/2;bus=sx+12;path=f'M{sx:g} {sy:g} H{bus:g} V{ty:g} H{x2-3:g}'
            if (a,b) in LABELS and x2-sx>CW-20 and not any((n['row']==by[b]['row'] and idx[by[a]['col']]<idx[n['col']]<idx[by[b]['col']])for n in verts):edlabels.append((int((sx+x2)/2),ty,LABELS[a,b]))
        dashattr=f' stroke-dasharray="{dash}"' if dash else '';parts.append(f'<path data-edge-from="{a}" data-edge-to="{b}" data-kind="{mode}" d="{path}" fill="none" stroke="{color}" stroke-width="{1.4 if mode=="input" else 2.2}" stroke-linejoin="round"{dashattr} marker-end="url(#ga-{mode})"/>')
    for ty,lab in tabs:
        parts.append(f'<rect x="5" y="{ty-11:g}" width="68" height="22" rx="6" fill="#e5ede4" stroke="#b3c7ba"/>');parts.append(text(39,ty+4,lab,11.7,'#365e4d',700,'text-anchor="middle"'))
    for cx,cy,lab in edlabels:
        wid=max(45,int(len(lab)*14+14));parts.append(f'<rect x="{cx-wid/2:g}" y="{cy-10:g}" width="{wid}" height="20" rx="6" fill="#f7faf5"/>');parts.append(text(cx,cy+4,lab,12.5,'#42675b',500,'text-anchor="middle"'))
    for n in verts:
        k=n['id'];x,y,h=xy[k];bg,edge,foot=COLORS[n['type']];lay,modes,base,_=nd[k];hint=n['note'];a=f'<a href="#stage-{n["stages"][0]}" data-node="{k}" data-height="{h}" data-width="{CW}" transform="translate({x} {y})" tabindex="0" role="link" aria-label="{e(n["title"]+"，"+n["task"]+"，"+n["data"]+"，"+n["cost"]["orig"]+"。打开阶段证据",quote=True)}">';parts.extend([a,f'<title>{e(n["title"]+"："+hint)}</title>',f'<rect class="graph-card" width="{CW}" height="{h}" rx="8" fill="{bg}" stroke="{edge}" stroke-width="1.2"/>',f'<path d="M1 {base-14} H{CW-1} V{h-8} Q{CW-1} {h-1} {CW-8} {h-1} H8 Q1 {h-1} 1 {h-8} Z" fill="{foot}"/>']);
        for key,lab,ls,sz,yy in lay:
            if lab:parts.append(text(11,yy,lab,12,'#4c625e',650))
            for j,line in enumerate(ls):parts.append(text(49 if lab else 11,yy+j*(sz+3.5),line,sz,edge if key=='badge' else '#1f383b',700 if key in ('badge','title') else 450))
        for u,ls in modes.items():
            ds=' display="none"' if u!='orig' else '';parts.append(f'<g data-show-unit="{u}"{ds}>');parts.append(text(10,base,UNIT[u],11,'#324d49',700))
            for j,line in enumerate(ls):parts.append(text(50,base+j*17,line,14,'#253f3d',550))
            parts.append('</g>')
        parts.append('</a>')
    if afdetail:
        y0=paneH+8;parts.append(f'<g data-af-inset="1"><rect x="10" y="{y0}" width="{W-20}" height="{H-y0-8}" rx="8" fill="#f0f6ef" stroke="#bed4c6"/>');parts.append(text(28,y0+25,'拆开 LLM 课程：哪些权重在更新？',18,'#185947',700));parts.append(text(28,y0+47,'E 音频编码器 · P 连接器 · L 语言主干。数据为表 11 可复算部分或注明的集合，并非各阶段的完整去重总量。',13,'#455f52'))
        for i,(sn,grad,task,vol,ep) in enumerate(afsteps):
            yy=y0+73+37*i;parts.append(f'<path d="M25 {yy+9} H{W-25}" stroke="#d0dfd4"/>');parts.extend([text(28,yy,sn,14,'#17583f',700),text(171,yy,grad,14),text(347,yy,task,14),text(555,yy,vol,14),text(W-58,yy,ep,13,'#315442',600)])
        for u,label in UNIT.items():
            mode=' data-show-unit="'+u+'"'+(' display="none"' if u!='orig' else '');line='这些步骤各用 128 张 A100 80GB，逐段墙钟未披露；不是把卡数按阶段相加。' if u=='orig' else f'等墙钟情景：每阶段 {label} '+by['af3base']['cost'][u]+'。不是实测。';parts.append(text(28,H-18,line,13,'#275b49',600,mode))
        parts.append('</g>')
    parts.append('</svg>');return ''.join(parts)

def build_widget(g,views):
    by={n['id']:n for n in g['nodes']};pictures={k:svg(g,v,by,k) for k,v in views.items()}; families=dict(LANES)
    opts='<optgroup label="全局视图"><option value="overview">代表分支（默认）</option><option value="all">全部模型，同一张图</option></optgroup>'
    opts+='<optgroup label="按训练路线">'+''.join(f'<option value="family-{k}">{k} · {e(t)}</option>' for k,t in LANES)+'</optgroup>'
    for fam,name in LANES:
        opts+=f'<optgroup label="{e(fam+" · "+name)}">'+''.join(f'<option value="trace-{r["id"]}">{e(r["name"])}</option>' for r in g['routes'] if r['family']==fam)+'</optgroup>'
    quick=[('overview','代表分支'),('trace-whisper','Whisper'),('trace-af-whisper','AF-Whisper'),('trace-af3','AF3'),('trace-firered','FireRed 两支'),('trace-seed','Seed-ASR'),('trace-sal','SALMONN 双塔'),('all','完整图')]
    directory='<details class="path-index"><summary>文字版谱系索引（含所有可选路径）</summary><ul>'+''.join('<li><b>'+e(r['name'])+'</b>：'+'；'.join(' → '.join(f'<a href="#stage-{by[k]["stages"][0]}">{e(by[k]["title"])}</a>' for k in c if k!=SOURCE) for c in r['chains'])+'</li>' for r in g['routes'])+'</ul></details>'
    wid='<div class="flow-tools noprint"><div class="flow-pickers"><label>查看哪条路径<select id="lineage-view">'+opts+'</select></label><label>图中算力口径<select id="lineage-unit"><option value="orig">原设备（实报）</option><option value="H200">折 H200 SXM（估算）</option><option value="910B2">折 910B2（估算）</option></select></label><button type="button" id="flow-zoom" aria-pressed="false">适合屏宽</button><button type="button" id="flow-save">保存当前图 SVG</button></div><div class="flow-quick">'+''.join(f'<button type="button" data-view-target="{v}" aria-pressed="{str(v=="overview").lower()}">{e(t)}</button>' for v,t in quick)+'</div></div><div class="flow-legend"><span><i class="src"></i>输入或设计选择</span><span><i></i>权重、表征或下一训练阶段</span><span><i class="side"></i>旁路 / 训练专用</span></div><div id="lineage-status" aria-live="polite" class="trace-note">代表分支：从同一个声学模型出发，可以直接接入 LLM、继续训练编码器，或者止于识别与时间戳。</div><div id="lineage-cost-note" class="small">节点标本阶段的原设备。未披露不是零；不要把重复语料、串行阶段的并行卡数相加。</div><div class="figwrap flow-scroll" id="flow-scroll" tabindex="0" aria-label="训练谱系；窄屏可左右滑动">'+pictures['overview']+'</div><p class="caption">图 1 · 蓝色为声学底座，黄色为可选中间训练，绿色为接入语言主干，紫色为后训练，棕色为旁路。多个模型落在绿色栏，表示同一类阶段，不表示它们共享语言模型权重。点任一模型节点查完整数据、更新参数与原文。在手机上可切到单条路径或轻点“适合屏宽”。</p>'+directory+'<dialog id="flow-dialog" aria-labelledby="flow-dialog-title"><div class="flow-dialog-head"><span class="kicker">节点证据</span><button id="flow-close" type="button" aria-label="关闭节点证据">关闭 ×</button></div><div id="flow-detail"></div></dialog>'
    return wid,pictures
