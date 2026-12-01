"""Capability graph: many checkpoints can inhabit the same typed milestone. Paths are bound, never freely recombined."""
from pathlib import Path
from html import escape
from collections import defaultdict
from itertools import pairwise
from functools import lru_cache
import math, re
from PIL import ImageFont
W,H=1652,1386
FONT="'WenQuanYi Zen Hei','Noto Sans CJK SC','Microsoft YaHei','PingFang SC',sans-serif"
E=escape
PALETTE={'front':('#f2f7fb','#92afbd','#315a70','#193943'),'entry':('#edf1ea','#8a9b8a','#3b5e4f','#233c34'),'state':('#e4f2ed','#4f8f7e','#276654','#153f38'),'middle':('#fdf5e5','#bb9b60','#765c29','#443b20'),'w':('#eaf4fb','#5796b4','#257493','#17485b'),'private':('#fff2e9','#ba7050','#96482a','#673321'),'side':('#f9f5ed','#b39a73','#7e6646','#4d4030'),'link':('#f6f6ef','#aaa991','#716d4c','#383d2c'),'output':('#edf5ee','#8cae92','#496f50','#263e30'),'post':('#edf2fa','#98abc8','#576b8c','#34445e')}
WBLUE='#1c7295'; FBROWN='#ae5835'; OTHER='#55756d'; SIDE='#947b56'

def records(path):return [[v.strip() for v in l.strip().split('|')] for l in path.read_text().splitlines() if l.strip() and not l.lstrip().startswith('#')]

def load(ledger,lineage,models,ref):
    stage_set={f'{m["id"]}-{i}' for m in models for i in range(1,len(m['stages'])+1)}; prev={r['id']:r for r in lineage['routes']}; nodes=[];routes=[]
    for k,kind,rect,badge,title,lines,note,links,refs in records(ledger/'milestone-nodes.psv'):
        st=links.split() if links!='-' else []; assert set(st)<=stage_set,(k,st)
        nodes.append(dict(id=k,kind=kind,rect=list(map(int,rect.split(','))),badge=badge,title=title,lines=lines.split('~'),note=note,stage_links=st,refs=[ref(t) for t in refs.split()] if refs!='-' else []))
    nodesby={n['id']:n for n in nodes};assert len(nodes)==len(nodesby)
    for k,merge,paths,bindings in records(ledger/'milestone-routes.psv'):
        old=prev.get(k);assert old or k=='ours';chs=[x.split() for x in paths.split(';')];assert all(set(c)<=nodesby.keys() for c in chs); sel=dict(pair.split('=',1)for pair in bindings.split(';'))
        r=dict(id=k,name=old['name'] if old else '自研：FireRedASR2 encoder → LLM 联训扩能',groups=old['groups'] if old else ['fire'],family=old['family'] if old else '项目',source='public' if old else 'user',merge=merge,selection=sel,chains=chs,detail_chains=old['chains'] if old else [['audio','fr-aed','project-llm']]);
        if not old:r['private_budget']=dict.fromkeys(['data','labels','device','n','wall','training_completed'])
        routes.append(r)
    assert set(prev)=={r['id']for r in routes if r['source']=='public'};rr={r['id']:r for r in routes};assert len(rr)==len(routes)
    pairs=defaultdict(list)
    for r in routes:
        for edge in sorted({x for ch in r['chains'] for x in pairwise(ch)}):pairs[edge].append(r['id'])
    w={e for c in rr['af3-chat']['chains'] for e in pairwise(c)};f={e for c in rr['ours']['chains'] for e in pairwise(c)};edges=[]
    for (a,b),ids in pairs.items():
        private='ours-connect' in (a,b) or b=='ours-product';tag=('private' if private else 'w' if (a,b) in w else 'f' if (a,b) in f else 'side' if b=='stamp' or (a,b)==('continuous','distil') else 'other');edges.append(dict(a=a,b=b,routes=ids,tag=tag,meaning='用户给定的自研路线，不冒充公开实训' if private else '训练专用教师信号' if (a,b)==('continuous','distil') else '官方时间戳终点' if b=='stamp' else '选定检查点下的训练、复用或能力阶段归类'))
    return dict(version='typed-milestones-v1',nodes=nodes,routes=routes,edges=edges,dimensions=[W,H],legend='W=Whisper→AF-Whisper→AF3；F=FireRedASR2-AED→自研LLM扩能。相同节点是同类能力/训练操作，不是同一权重。仅按登记路线解释边。',init_scope='随机初始化表示从零复现的设计起点；不推断 large-v3 或 FireRedASR2-AED 已发布权重的未披露初始化历史。')

# Explicit corridor routing. All segments between endpoints are kept outside training/state boxes.
PORTS={
 ('wh-aed','asr'):(190,226,478),('fire-aed','asr'):(325,282,491),('other-asr','asr'):(466,347,503),
 ('ssl','continuous'):(629,680,484),('contrast','continuous'):(788,720,497),('existing','continuous'):(929,762,507),
 ('codec','units'):(1073,1068,488),('shallow-fit','shallow-state'):(1220,1224,491),
 ('asr','describe'):(212,174,780),('asr','ours-connect'):(270,325,815),('asr','stamp'):(303,468,805),('asr','direct'):(328,571,792),('asr','dual'):(353,744,777),
 ('continuous','direct'):(677,657,805),('continuous','dual'):(713,803,814),('continuous','distil'):(757,1141,771),
 ('units','unit-use'):(1054,1032,793),('shallow-state','distil'):(1195,1184,809),('shallow-state','native'):(1264,1265,803),
 ('describe','llm'):(174,294,1105),('ours-connect','llm'):(327,327,1116),('direct','llm'):(601,374,1134),('dual','llm'):(776,414,1120),('unit-use','llm'):(1025,449,1104),('distil','native'):(1168,1197,1122),
 ('llm','af3-product'):(290,162,1353),('llm','ours-product'):(341,396,1378),('llm','asr-product'):(378,554,1370),('llm','qa-product'):(417,760,1359),('llm','talk-product'):(452,962,1347),('native','bare-product'):(1232,1232,1367)}
VERT={('continuous','asr-ft'):636,('asr-ft','asr'):636,('continuous','units'):614,('af3-product','afchat-product'):1516}

def points(edge,nd):
    a,b=edge['a'],edge['b']; x,y,w,h=nd[a]['rect'];X,Y,Wb,Hb=nd[b]['rect']
    if (a,b) in VERT:
        m=VERT[a,b];down=Y>y;return [(m,y+h if down else y),(m, Y-2 if down else Y+Hb+2)]
    if a=='start':
        sy=278 if b=='wh-aed' else 319 if b=='fire-aed' else 372;ty=Y+Hb//2;bx=182 if b=='wh-aed' else 199 if b=='fire-aed' else 187
    else:sy,ty,bx=PORTS[a,b]
    return [(x+w,sy),(bx,sy),(bx,ty),(X-2,ty)]

@lru_cache(maxsize=None)
def face(size):return ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',size)
def span(s,size):return face(round(size*4)).getlength(s)/4

def txt(x,y,val,size=14,fill='#213b39',weight=400,limit=0,attrs=''):
    # Keep labels at a comfortable nominal size; compress only very slightly when font metrics require it.
    length=span(val,size)*(1.027 if weight>=600 else 1.0)
    if limit and length>limit:
        ns=max(12.0,min(size,size*limit/length));length=span(val,ns)*(1.027 if weight>=600 else 1.0);size=ns
        if length>limit:attrs+=f' textLength="{limit:.2f}" lengthAdjust="spacingAndGlyphs"'
    return f'<text x="{x}" y="{y}" font-size="{size:.2f}" font-weight="{weight}" fill="{fill}" {attrs}>{E(val)}</text>'

# Currency is reported on each specific stage. Only named *examples* can be converted on a composite face.
SWITCH={
 'describe':(2,'af512',''), 'af3-product':(1,'af128','S1–S3.5：'), 'contrast':(1,'afclap8','AF-CLAP：'), 'distil':(1,'card2','CARD：')}

def graphic(g,resources):
    nd={n['id']:n for n in g['nodes']}; res=resources
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" id="milestone-figure" width="{W}" height="{H}" viewBox="0 0 {W} {H}" style="font-family:{FONT}" role="group" aria-labelledby="ms-svg-title ms-svg-desc"><title id="ms-svg-title">音频训练全图：可复用的中间产物与后续训练</title><desc id="ms-svg-desc">Whisper 与 FireRedASR2 的 ASR 训练汇入唯一一个已获得 ASR encoder 节点。AF3 选 Whisper 做描述式 AED，自研选 FireRed 直接接入语言模型扩展非转写能力。只有为各模型登记的路径成立。</desc><defs>'];cols={'w':WBLUE,'f':FBROWN,'private':FBROWN,'side':SIDE,'other':OTHER}
    for k,c in cols.items():out.append(f'<marker id="ms-arrow-{k}" viewBox="0 0 9 8" markerWidth="6.4" markerHeight="6.4" refX="7.5" refY="4" orient="auto"><path d="M 0 0 L 8 4 L 0 8 Z" fill="{c}"/></marker>')
    out.extend(['</defs>',f'<rect width="{W}" height="{H}" fill="#fcfdf9"/>',txt(16,27,'补充图 1b · 共同中间产物总图　｜　前半段产出什么，后半段从哪里接着训',22,'#193f3c',710),txt(16,52,'同一个绿框＝同类可复用产物或训练工序（绝非合并权重）。选定模型后只沿该路线绑定的检查点读，不可跨路线随意拼接。',13.8,'#435f58')]);
    # Legend lives inside the file as well, so it survives PNG/SVG export.
    for x,c,sw,t,dash in [(865,WBLUE,3,'W 公开 AF3',''),(1002,FBROWN,3,'F 公开前段',''),(1140,FBROWN,3,'F 自研设想','7 4'),(1285,OTHER,2.2,'其他公开路线',''),(1448,SIDE,2.2,'旁路 / 教师','3 4')]:
        out.append(f'<path d="M{x} 27 h20" stroke="{c}" stroke-width="{sw}" stroke-dasharray="{dash or "none"}"/>');out.append(txt(x+26,32,t,12.6,c,650))
    for x,w,t in [(13,163,'01　起点'),(207,259,'02　前半段 / 学什么'),(512,251,'03　取得的可复用产物'),(822,271,'04　后半段 / 怎么接'),(1143,200,'05　共同训练工序'),(1392,245,'06　产物 / 用途')]:
        out.append(f'<rect x="{x}" y="69" width="{w}" height="31" rx="5" fill="#eaf0e9"/>');out.append(txt(x+8,90,t,15,'#38594f',680,limit=w-16))
    edges=sorted(g['edges'],key=lambda z:{'other':0,'side':1,'w':2,'f':3,'private':4}[z['tag']]);
    for z in edges:
        pts=points(z,nd);p='M '+' L '.join(f'{x:g} {y:g}' for x,y in pts);k=z['tag'];c=cols[k];sw=3.3 if k in ('w','f','private') else 1.8;ds=' stroke-dasharray="8 5"' if k=='private' else ' stroke-dasharray="3 4"' if k=='side' else ''
        out.append(f'<g data-from="{z["a"]}" data-to="{z["b"]}" data-kind="{k}"><path d="{p}" fill="none" stroke="#fcfdf9" stroke-linejoin="round" stroke-width="{sw+2.8}"/><path d="{p}" fill="none" stroke="{c}" stroke-width="{sw}"{ds} stroke-linejoin="round" marker-end="url(#ms-arrow-{k})"/></g>')
    for n in g['nodes']:
        k=n['id'];x,y,w,h=n['rect'];fill,stroke,badge,ink=PALETTE[n['kind']];
        if k=='asr':fill,stroke,badge,ink='#d9efe2','#267556','#276346','#123f2e'
        if k=='wh-aed':fill,stroke,badge,ink='#e8f3f9',WBLUE,WBLUE,'#1a4557'
        if k=='fire-aed':fill,stroke,badge,ink='#fcf1e7',FBROWN,FBROWN,'#613c24'
        hot=k in ('wh-aed','fire-aed','asr','describe','ours-connect','llm','af3-product','ours-product'); dash=' stroke-dasharray="7 3"' if n['kind']=='private' else '';fallback='#ms-record-'+k
        out.append(f'<a href="{fallback}" data-mid="{k}" transform="translate({x},{y})" tabindex="0" aria-label="{E(n["title"]+"。"+n["note"],quote=True)}"><title>{E(n["title"]+"："+n["note"])}</title><rect class="ms-card" width="{w}" height="{h}" rx="8" stroke="{stroke}" fill="{fill}" stroke-width="{2.7 if hot else 1.2}"{dash}/>')
        out.append(txt(12,18,n['badge'],12.4,badge,670,w-24));out.append(txt(12,43,n['title'],19 if k=='asr' else 17.8,ink,720,w-24));ln=n['lines'];gap=min(24,max(15,(h-63)/max(1,len(ln)-1))); first=65 if len(ln)>1 else 61
        for i,line in enumerate(ln):
            yy=round((h-9) if len(ln)==1 else 64+i*min(24,(h-76)/(len(ln)-1)),1);size=15.1 if k in ('asr','start') else 14.2;strong=(k=='asr' and i in (1,2,4)) or (k=='ours-connect' and i==2);fontcolor=(FBROWN if k=='asr' and i==2 else WBLUE if k=='asr' and i==1 else ink)
            if k in SWITCH and i==SWITCH[k][0]:
                ix,rc,prefix=SWITCH[k]; rr=res[rc]
                for u in ['orig','H200','910B2']:
                    t=line;disp='' if u=='orig' else ' display="none"'
                    if u!='orig':
                        key=rr['targets'].get(u,{});t=(prefix+f'≈{key["cards"]} 张 {u}；卡时未知' if key.get('cards') else '无可靠换算；见原设备')
                    out.append(txt(12,yy,t,size,fontcolor,620,w-24,f'data-ms-unit="{u}"{disp}'))
            else:out.append(txt(12,yy,line,size,fontcolor,650 if strong else 400,w-24))
        out.append('</a>')
    out.extend([txt(16,1329,'* 随机初始化是从零复现的逻辑起点；large-v3 公告披露训练语料与伪标教师，未详述其初始权重。FireRed 二代 AED 的初始化细节也未单列。',14,'#435f58',500),txt(16,1352,'A / B / C / D 是不同类的中间产物；AND 是同一系统必须同时提供的两项输入。灰线：其他公开路线；点线：对齐旁路或教师；桔色虚线：自研方向。',14,'#435f58',500)])
    for u,txt0 in [('orig','算力为原配置；小时、问答对、训练曝光和卡时分别计量。未披露不等于零。'),('H200','H200 SXM 张数为等利用率、稠密 FP16 标称算力的等墙钟估算，非实测或最低配置；无墙钟不计卡时。'),('910B2','910B2 指天翼云 PAK3 的 FP16 标称配置。按同利用率估算，非实测或最低配置；无墙钟不计卡时。')]:
        disp='' if u=='orig' else ' display="none"';out.append(txt(16,1375,txt0,13,'#546a60',500,attrs=f'data-ms-unit="{u}"{disp}'))
    out.append('</svg>');return ''.join(out)

def widget(g,resources,refhtml):
    by={n['id']:n for n in g['nodes']};fig=graphic(g,resources);options=['<option value="all">全部方案（默认）</option><option value="pair">对比 W 与 F 两条长路线</option>']
    for r in g['routes']:options.append('<option value="'+r['id']+'">'+E(r['name'])+'</option>')
    quick=[('all','全部方案'),('pair','并看 W / F'),('af-whisper','止于 AF-Whisper'),('af3','AF3 整机'),('ours','自研扩能'),('firered','FireRed 官方'),('slam','SSL 再学 ASR'),('sal','SALMONN 双塔'),('moshi','离散 / Moshi')]
    controls='<div class="ms-tools noprint"><div class="ms-tools-row"><label>在同一张图上追踪<select id="ms-choice">'+''.join(options)+'</select></label><label>阶段算力<select id="ms-unit"><option value="orig">作者原设备</option><option value="H200">H200 SXM（估算）</option><option value="910B2">昇腾 910B2（估算）</option></select></label><button type="button" id="ms-zoom" aria-pressed="false">放大读数</button><button type="button" id="ms-save">保存当前图 SVG</button></div><div class="ms-quick">'+''.join(f'<button type="button" data-ms-select="{k}" aria-pressed="{str(k=="all").lower()}">{E(t)}</button>'for k,t in quick)+'</div></div>'
    status='<div id="ms-status" role="status" aria-live="polite"><b>全图</b> · 蓝色 W 和棕色 F 都经过同一个 A；其余模型按实际具备的前端能力分流。</div>'
    evidence=[]
    for n in g['nodes']:
        letters='用户给定的自研方向；没有公开的内部实训记录。' if n['kind']=='private' else '证据 / 方法定位：'+refhtml(n['refs']);evidence.append(f'<details id="ms-record-{n["id"]}" class="ms-record"><summary>{E(n["badge"])} · {E(n["title"])}</summary><p>{E(n["note"])}</p><p>{letters}</p></details>')
    index=[]
    for r in g['routes']:
        walk='；'.join(' → '.join(by[k]['title'] for k in ch) for ch in r['chains']); sel='；'.join(f'{by[k]["title"] if k in by else k}：{v}' for k,v in r['selection'].items());index.append(f'<li><b>{E(r["name"])}</b>　{E(walk)}<br><span>{E(sel)}</span></li>')
    details='<details class="ms-index"><summary>无法使用交互时：展开全部方案的路径与检查点绑定</summary><ol>'+''.join(index)+'</ol></details><details id="ms-evidence-index" class="ms-index"><summary>图上各节点的定义与证据</summary>'+''.join(evidence)+'</details>'
    after='<p class="caption">图 1b · 一幅图里的公共阶段只画一次。A 是“已经训出能支持转写的 encoder”，而非两套权重融合；B 直接接语言模型时不经过 A，B 加转写监督后才转入 A。点模型查看它的合法路径，点方框看来源；两条线交叉但没有框的位置不代表汇合。</p><div id="ms-route-info" class="ms-route-info" hidden></div>'+details+'<dialog id="ms-dialog" aria-labelledby="ms-dialog-title"><div class="flow-dialog-head"><span class="kicker">阶段说明</span><button id="ms-close" type="button">关闭 ×</button></div><div id="ms-dialog-body"></div></dialog>'
    return controls+status+'<div id="ms-viewport" class="ms-viewport" tabindex="0" aria-label="可放大和横向滚动的共同中间产物总图">'+fig+'</div>'+after,fig
