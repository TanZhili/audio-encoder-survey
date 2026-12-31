"""Build only the standalone spatial survey, ledger, SVG and PNG. No remote I/O.

Python 3.10+ and Playwright Chromium; set SPATIAL_CHROMIUM to override browser.
All paper records live in spatial_survey_data.py. No scrape cache is required.
"""
from pathlib import Path
from html import escape as h
import json, os, re, sys
sys.dont_write_bytecode = True
from spatial_survey_data import DATA as D

ROOT=Path(__file__).resolve().parents[1]
SVG=ROOT/'figures/spatial-audio-encoder-paradigms.svg'
NAV=[('overview','决策'),('paradigms','总图'),('frontends','声学前端'),('encoders','编码器'),('datasets','数据集'),('examples','题例与判分'),('benchmarks','基准与消融'),('design','设计与排期'),('audit','口径审计'),('sources','来源与导出')]
COLORS=['#24586c','#514d79','#13624d','#89501d']
FILL=['#eef5f8','#f2f1f9','#eaf5ef','#fdf4e5']

def chromium(pw):
    options={'headless':True}
    custom=os.environ.get('SPATIAL_CHROMIUM')
    if custom: options['executable_path']=custom
    elif not Path(pw.chromium.executable_path).exists():
        cached=sorted((Path.home()/'.cache/ms-playwright').glob('chromium_headless_shell-*/**/chrome-headless-shell'))
        if cached: options['executable_path']=str(cached[-1])
    return pw.chromium.launch(**options)

def diagram():
    width=1280
    items=[]
    def box(x,y,w,height,bg,fg,lines,size=16,weight=500,stroke='none',anchor='middle'):
        items.append(f'<g><rect x="{x}" y="{y}" width="{w}" height="{height}" rx="6" fill="{bg}" stroke="{stroke}"/>')
        for i,line in enumerate(lines):
            base=y+height/2+(i-(len(lines)-1)/2)*26+size*.34
            xpos=x+w/2 if anchor=='middle' else x+18
            items.append(f'<text text-anchor="{anchor}" x="{xpos:g}" y="{base:g}" fill="{fg}" font-size="{size}" font-weight="{weight if not i else 400}">{h(line)}</text>')
        items.append('</g>')
    box(12,10,1256,53,'#12383a','#ffffff',['空间声学线索如何进入模型   /   四种路径'],22,700,anchor='start')
    for i,label in enumerate(['01  输入与观测','02  编码与预训练','03  融合与读出','04  输出与序列预算']):
        box(12+i*319,70,299,35,'#deebe4','#1a483f',[label],16,700)
    y=113
    for j,p in enumerate(D['paradigms']):
        c=COLORS[j];k=p['id'];title=f'{k}    {p["title"]}'
        items.append(f'<g data-route="{k}" tabindex="0" role="link" aria-label="筛选 {title}"><title>{title}</title>')
        # Column gutters belong to the route as well (touch, keyboard and centre click).
        items.append(f'<path d="M12 {y}h1256v{38+74*len(p["flow"])}H12Z" fill="transparent" pointer-events="all"/>')
        box(12,y,1256,38,c,'#fff',[title],18,700,anchor='start');y+=44
        for flow in p['flow']:
            for i,lines in enumerate(flow):
                x=12+i*319
                if i:
                    items.append(f'<path d="M{x-19} {y+34} h16 m-6 -5 6 5 -6 5" fill="none" stroke="{c}" stroke-width="2"/>')
                box(x,y,299,68,FILL[j] if i%2==0 else '#fff',c,lines,16,650,'#c1d5cd')
            y+=74
        items.append('</g>');y+=5
    box(12,y,1256,42,'#e3eee9','#174d49',['❄ 冻结    🔥 更新    ∥ 并行    ·    开关对应图示阶段，未标不推定。空间增量不含原语义序列。'],16,550,anchor='start')
    height=y+54
    svg=(f'<svg xmlns="http://www.w3.org/2000/svg" id="paradigm-svg" role="group" aria-labelledby="diagram-title" width="{width}" height="{height}" viewBox="0 0 {width} {height}" font-family="system-ui, Noto Sans CJK SC, Microsoft YaHei, WenQuanYi Zen Hei, sans-serif">'
         '<title id="diagram-title">空间音频编码的四种路径，横向按输入、编码、融合与输出阅读</title>'
         f'<rect width="{width}" height="{height}" fill="#f6faf7"/>'+''.join(items)+'</svg>')
    return svg,width,height

def raster(svg,w,height):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b=chromium(pw)
        pg=b.new_page(viewport={'width':w,'height':height},device_scale_factor=2,offline=True)
        pg.set_content('<!doctype html><meta charset="utf-8"><style>body{margin:0}svg{display:block}</style>'+svg)
        pg.evaluate('document.fonts.ready')
        pg.screenshot(path=str(SVG.with_suffix('.png')),animations='disabled')
        b.close()

def ref(keys,locator=''):
    if isinstance(keys,str):keys=keys.split()
    links=' '.join(f'<a class="ref" href="#ref-{k}" title="{h(D["sources"][k]["title"])}">{k}</a>' for k in keys)
    if not locator:return links
    p=re.search(r'p+\.?\s*(\d+)',locator);s=D['sources'][keys[0]]
    url=s.get('local',s['url'])
    if keys[0]=='twnhf' and ' : ' in locator:
        url=url.replace('/tree/','/blob/')+'/'+locator.split(' : ')[0]
    elif keys[0]=='bathf' and ' : ' in locator:
        url=next(m['url'] for f,m in D['manifest'].items() if f.endswith('/'+locator.split(' : ')[0]))
    if p and not url.endswith('.html') and ('pdf' in url or s.get('pages')):url+='#page='+p[1]
    elif keys[0]=='qwen': url+='#S2.SS2'
    return links+f' <a class="note" href="{h(url)}">{h(locator)}</a>'

def pretty(x):
    if x is None:return '未披露'
    if isinstance(x,dict):return '；'.join(f'{a}：{pretty(b)}' for a,b in x.items())
    if isinstance(x,list):return ' / '.join(map(pretty,x))
    if isinstance(x,int):return f'{x:,}'
    return str(x)

def text(x):return h(pretty(x))

def tag(p):return f'<span class="chip" data-p="{h(p)}">{h(p)}</span>'

def table(headers,rows,cls='',attrs='',row_attrs=None):
    if isinstance(headers,str):headers=headers.split('|')
    hs=''.join(f'<th scope="col">{h(c)}</th>' for c in headers)
    lines=[]
    for i,row in enumerate(rows):
        assert len(row)==len(headers),headers
        tr=row_attrs[i] if row_attrs else ''
        lines.append(f'<tr {tr}>'+''.join(f'<td>{c}</td>' for c in row)+'</tr>')
    return f'<div class="tablewrap" tabindex="0" role="region" aria-label="{h(headers[0])}等字段，可横向滚动"><table class="{cls}" {attrs}><thead><tr>{hs}</tr></thead><tbody>'+''.join(lines)+'</tbody></table></div>'

def local_table(k,n):
    v=next(q for q in D['papers'][k]['tables'] if q['id']==n)
    return f'<details><summary>{h(v["name"])} · {k} T{n}</summary>'+table(v['columns'],[[text(x) for x in row] for row in v['rows']])+f'<p class="note">{h(v.get("note",""))} {ref(k,"p"+str(v["physical_page"]))}</p></details>'

def head(i,anchor,title):
    return f'<section id="{anchor}"><a href="#top" class="up">回页首 ↑</a><h2><em>{i:02d}</em>{title}</h2>'

def see(id_,title):return f'<a href="#{id_}">{h(title)}</a>'

def expand(title,inside):return f'<details><summary>{h(title)}</summary>{inside}</details>'

def pairs(rows):
    return '<ul class="plainlist">'+''.join(f'<li><strong>{h(t)}</strong>{h(v)}</li>' for t,v in rows)+'</ul>'

def filter_bar(k,placeholder,fields):
    count=len(D[k+'s'])
    bits=[f'<form class="filters js-only" id="{k}-filter"><label>检索正文<input type="search" autocomplete="off" id="{k}-q" placeholder="{h(placeholder)}"></label>']
    for name,title,values in fields:
        bits.append(f'<label>{title}<select name="{name}" id="{k}-{name}"><option value="">全部</option>')
        for v in values:
            value,label=v if isinstance(v,tuple) else (v,v)
            bits.append(f'<option value="{h(value)}">{h(label)}</option>')
        bits.append('</select></label>')
    bits.append(f'<button type="button" id="{k}-reset">重置</button><output aria-live="polite" id="{k}-count">{count} / {count}</output></form><p id="{k}-empty" class="callout" hidden>没有匹配项，请减少关键词或重置条件。</p>')
    return ''.join(bits)

def overview(svg):
    parts=[head(1,'overview','先决定要保住什么，再决定在哪一层融合'),
    '''<p class="lead"><strong>要在同一台设备上既转写谈话，又回答“刚才右边那个人说了什么”，优先保留原语义塔，另接几何支路。</strong> 如果只需要每帧的位置，就让定位头直接输出角度；只想验证耳机双源绑定，先试冻结 Codec。四条路交付的东西不同，不能排成一张性能总榜。</p>
    <p class="note">SELD 同时检测声音事件并估计位置；DoA 指声源来向，FOA 是一阶 Ambisonics 声场表示。下文的 token 数只算语言模型实际接收的音频位置。结果按论文原表或作者发布清单核对，未在本地复训。</p>
    <div class="grid"><div class="tile"><h3>别在入口丢掉左右</h3><p>把 L 和 R 交换，(L+R)/2 丝毫不变，正确的左右答案却要翻转。模型再大也无法从同一输入唯一还原耳间时差和声级差。FOA 只取 W 同样无法保留方向互谱。</p><a href="#frontends">查看前端与单位 →</a></div>
    <div class="tile"><h3>先把序列算全</h3><p>2.5 是 Spatial-Omni 每秒多出的空间 token；12.5 是常见单路名义步率。SpheraAudio 按整秒双路交错为 26，AURA 六槽为 75。不能把增量与整条序列直接作比。</p><a href="#calculator">换算不同音频长度 →</a></div>
    <div class="tile"><h3>回放与绕行各管一件事</h3><p>旁路只能省掉单声道的额外 token。Mi 不做单声道回放时，越南语 WER 从 16.2% 升至 78.9%。若共享参数仍在更新，回退时还得复测旧任务。</p><a href="#bench-midasp-3">逐项查 18 个基准 →</a></div></div>
    <p class="conclusion"><strong>证据怎么读？</strong> 先单测感知头，再看同一考卷上的整机，最后只用控制了变量的行解释得失。SpheraAudio 在 SpheraQA 总分 60.18%，但运动方向只有 34.93%，低于 Spatial-Omni 的 45.36%。若产品要跟踪移动说话人，这一列比总分更有用。 <a href="#bench-audsp-1">原表与题量</a></p>
    <h3 id="paradigms">四种范式 · 由左向右读数据流</h3><p class="note">选图中一条路径，跳到对应的配方。每行从输入读到输出；上下两行写不同模型时表示替代路线。❄ 冻结，🔥 训练。图下有文字版。</p>
    <div class="tools"><button id="zoom" class="js-only" aria-pressed="false">放大总图</button><a href="#sources">导出矢量图 ↓</a><a href="#design">直接看三套自研方案 ↓</a></div>''',
    '<figure><div id="diagram-frame" class="figwrap" tabindex="0" aria-label="四范式总图，可横向滚动">'+svg+'</div><figcaption>图 1　按空间证据到达任务头或语言模型的路径分组。SAGE 只在预训时用全景深度辅助 RIR；DSAST 是先读事件表的边界情形。P3 中的 AND 指语义和几何两路同时参与。</figcaption></figure><div class="tiles">']
    for p in D['paradigms']:
        parts.append(f'<div class="tile"><h4>{tag(p["id"])} {h(p["title"])}</h4><p>{h(p["summary"])}</p>{ref(p["sources"])}</div>')
    return ''.join(parts)+'</div></section>'

def frontends():
    rows=[[h(v['name']),h(v['input']),'<code>'+h(v['formula'])+'</code>',h(v['reading'])+'<small>'+ref(v['sources'],v['locator'])+'</small>'] for v in D['frontends']]
    return head(2,'frontends','声道数相同，能测的量也可能不同')+'''<p>先查录音链路。耳机双耳、混音台立体声和两只独立麦克风都可能给出两个采样序列，只有采集或渲染协议才能说明两路之差代表什么。短时傅里叶变换（STFT）在同一时频格内比较复数；下表的窗长 / 帧移用采样点，f 为 Hz，c 为声速，M 在滤组式中表示 Mel 滤组，在阵列式中表示麦数。</p>'''+table('前端 / 格式|观测与张量|变换或方程|保留了什么，缺什么',rows,'features')+'''<p class="callout"><strong>先规定正方向，再算误差。</strong> 声波传播方向和从听者指向声源的方向相反。校准时用正前、左侧、上方三个已知点，逐项检验换序、符号、归一化与采样同步。静音处对除法设能量下限；近场和强混响下，不把单个时频格的主方向当作整场唯一声源。</p>'''+local_table('audsp',6)+local_table('audsp',7)+local_table('audsp',8)+'</section>'

def encoder_section():
    E=D['encoders']
    parts=[head(3,'encoders','编码器与整机：从哪组权重起步，哪一步开梯度'),'<p>独立检查点与下游整机分开列。Spatial-Dasheng 和 MiDashengLM-Spatial 不是两笔预训开销；SAVVY 是系统对照。速率只计送给语言主干的音频位置，不把 STFT 帧、轨道数或查询数当作每秒 token。</p>',
           filter_bar('encoder','例如：PIT、Spatial AuT、LoRA',[('paradigm','范式',[p['id'] for p in D['paradigms']]),('channel','输入格式',['双耳','立体声','FOA','HOA','阵列','单声道'])])]
    rows=[[see('enc-'+e['id'],e['name']),tag(e['paradigm']),h(e['date']),h(' / '.join(e['channels'])),h(e['token_rate']),h(e['initialization'])] for e in E]
    parts.append(table('系统 / 查看配方|路线|版本日期|输入|LLM 音频位置|初始化',rows,row_attrs=[f'data-mirror id="row-enc-{e["id"]}"' for e in E]))
    parts.append('<p class="note">E_sem：音频语义塔；E_spa：几何塔，单一空间塔也记此列；P：到任务嵌入或语言空间的桥；L：生成主干。❄ 冻结，🔥 更新，部分更新见行内说明，— 表示此步无该模块。P4 的通用 Codec 记在 E_sem。“未披露”限于所列一手证据，不从同族模型补数。</p>')
    for e in E:
        stage=table('阶段|数据、轮次或步数|监督与目标|E_sem|E_spa|P|L',[[h(s['stage']),h(s['data']),h(s['objective']),*[h(i) for i in s['switches']]] for s in e['stages']],'stages')
        parts.append(f'''<article class="recipe" data-item="encoder" id="enc-{e['id']}" data-paradigm="{e['paradigm']}" data-channel="{'|'.join(e['channels'])}">
        <h3>{tag(e['paradigm'])} {h(e['name'])}</h3><div class="meta">{h(e['date'])} · {h(' / '.join(e['channels']))} · 采样率（kHz）：{h(e['sample_rate_khz'])} · {ref(e['sources'],e['locator'])}</div>
        <p>{h(e['architecture'])}</p><div class="tiles"><div><b>初始化</b>　{h(e['initialization'])}<br><b>参数</b>　{h(e['parameters'])}</div><div><b>输出</b>　{h(e['token_rate'])}<br><b>单声道</b>　{h(e['mono'])}</div></div>{stage}
        <p class="note"><b>硬件与墙钟</b>　{h(e['compute'])}。 {h(e['detail'])}</p>'''.replace('。。','。'))
        if e['id'] in D['papers']:
            paper=D['papers'][e['id']]
            details=''.join('<h4>'+h(q['title'])+'</h4><p>'+h(q['text'])+'</p><div class="note">'+h(' · '.join(q['cites']))+'</div>' for section,notes in paper['notes'].items() if section!='相关工作导航' for q in notes)
            parts.append(expand('核对原文细节 · 张量、损失、课程与评测边界',details))
            if e['id']=='audsp':parts.extend([local_table('audsp',9),local_table('audsp',10)])
            if e['id']=='aura':parts.append(local_table('aura',7))
        parts.append('<div class="note">'+see('encoders','返回筛选 ↑')+'</div></article>')
    return ''.join(parts)+expand('上游参照 · Dasheng、MiDashengLM、Qwen3-Omni 的小时和卡时不转账',pairs([(i['title'],i['text']+' ｜ '+i['cite']) for i in D['upstream']]))+'</section>'

def dataset_section():
    groups=[('A','真实录音与综合评测基准'),('B','合成与混合预训练、问答语料'),('C','实测脉冲响应、头相关响应与仿真引擎'),('边界','空间生成数据，不计入理解训练量')]
    parts=[head(4,'datasets','从干声到考题：每套数据究竟有多少'),'''<p>同一段干声可以卷积出很多位置，一段空间波形又能问多道题。下表拆开源、房间、录音、渲染、时长和 QA。<strong>没有做波形级去重，唯一小时一律记未披露。</strong> 版本复用、裁切、再渲染和课程曝光不相加。许可只指所链版本；上游素材、肖像与衍生使用仍需另核。</p>
    <div class="grid"><div class="tile"><strong>2024 · 三维点 + 距离</strong><p>STARSS23 每 100 ms 标方向和厘米。F20°/1 要同类、角误差小于 20°、相对误差小于 1。最后的 1 不是一米。</p>'''+ref('d24 w24')+'''</div><div class="tile"><strong>2025 · 只看前半球</strong><p>每条 5 s，旋转视角再取 W±Y。开发 41.7 h / 评估 13.9 h 是衍生播放时长，不是新增实录。</p>'''+ref('d25 w25')+'''</div><div class="tile"><strong>2026 · 从点改成区域</strong><p>STAIRS26 在 360×180 网格交带置信度的声能掩码。COCO mAP 衡量形状，另算匹配区域强度的 Pearson r，按两项名次和排序。</p>'''+ref('d26')+'</div></div>',filter_bar('dataset','例如：STARSS23、HRTF、AudioSet',[('group','用途',groups)]),'<p class="note">宽表可横向滚动。首列链接指向数据页或论文；房间配置、RIR、BRIR 和 HRTF 的计数单位各不相同。</p>']
    for group,title in groups:
        items=[v for v in D['datasets'] if v['group']==group];rows=[];attrs=[]
        for d in items:
            attrs.append(f'id="{d["id"]}" data-item="dataset" data-group="{group}"')
            rows.append([f'<a href="{h(d["data_url"])}">{h(d["name"])}</a><small>{h(d["origin"])}</small><small>{ref(d["sources"],d["locator"])}</small>',h(d['channel_format'])+f'<small>Hz：{text(d["sample_rate_hz"])}</small>',text(d['dry_sources']),text(d['rooms_or_configurations']),text(d['max_overlap']),text(d['recordings_or_clip_count'])+'<small>渲染 / 衍生：'+text(d['rendered_or_derived_clips'])+'</small><b>'+text(d['reported_duration'])+'</b>',text(d['unique_audio_hours']),text(d['qa_pairs']),text(d['distance_labels'])+'<small>轨迹：'+text(d['trajectory'])+'</small>',text(d['split'])+'<small>许可：'+text(d['license'])+'</small>'+text(d['note'])])
        parts.append(f'<div class="asset-group"><h3>{group}　{title}</h3>'+table('资产与入口|声道与采样率|干声来源池|房间 / 响应 / 配置|最大重叠|录音或片段数 / 报告时长|唯一小时|衍生 QA 条数|距离与轨迹标注|划分、许可证与口径',rows,'assets',row_attrs=attrs)+'</div>')
    parts.append('<h3>从清单复核 SpatialSoundQA</h3><p>训练 III 的 872,312 行对应 18,373 个原声 ID、17,424 个响应路径。每行取非空的 (audio_id, reverb_id)，多源先排序，再跨行去重，得到 872,193 个键。键能检查重复配方，不能证明波形不同。</p>')
    rows=[]
    for key,v in D['manifest'].items():
        rows.append([f'<a href="{h(v["url"])}">{h(key.split("/")[-1])}</a>']+[text(v[x]) for x in ('rows','unique_audio_ids','unique_rir_ids','unique_unordered_source_rir_keys','unique_rir_prefixes')])
    parts.append(expand('发布文件逐项计数 · HF 固定修订 c531a88',table('问题文件|QA 行|原声 ID|响应路径|无序组合键|路径前缀',rows)))
    for k,n in [('aura',8),('audsp',11),('audsp',12)]:parts.append(local_table(k,n))
    return ''.join(parts)+'</section>'

CSS=r'''/* 空间专档沿用主档版心与色板，长表只在表内滚动。 */
:root{--ink:#182c34;--muted:#485e67;--green:#006657;--pale:#e8f3ee;--line:#c8d6d1;--paper:#fff;--base:#f2f5f0;--sand:#fcf4df;color-scheme:light}

*{box-sizing:border-box}
html{scroll-padding-top:68px}
body{margin:0;background:var(--base);color:var(--ink);font:16px/1.72 system-ui,-apple-system,'Noto Sans CJK SC','Microsoft YaHei','WenQuanYi Zen Hei',sans-serif;overflow-wrap:anywhere}
main,.navin,header .inside,footer{max-width:1260px;margin:auto;padding:0 34px}
header{background:linear-gradient(165deg,#0d2a2d 0%,#143b3e 100%);color:#fff;border-bottom:4px solid #8ec2a3}
header .inside{padding:40px 42px 34px}
header h1{font-size:clamp(30px,4vw,49px);line-height:1.22;letter-spacing:-.025em;margin:12px 0 14px}
header p{max-width:85ch;margin:8px 0;color:#e3f1ea;font-size:16.5px;line-height:1.68}
header a{color:#c0e6d0;white-space:nowrap}
header a:hover{color:white}
.eyebrow{font:600 12px/1.4 ui-monospace,monospace;letter-spacing:.14em;color:#a8d2bc}
.stats,.filters,.exports,.navin,.tools,.meta{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.stats{margin-top:19px}
.stats span{background:#214548;border:1px solid #355e61;padding:4px 11px;border-radius:5px;font-size:13px;color:#e7f4eb}
.nav{background:#e6efe9f5;backdrop-filter:blur(6px);border-bottom:1px solid #bccbc1;position:sticky;top:0;z-index:20}
.navin{gap:5px;padding-top:8px;padding-bottom:8px}
.nav a,.tools a{font-size:13.5px;font-weight:650;text-decoration:none;color:#1b4d41;padding:4px 10px;border-radius:15px;white-space:nowrap}
.nav a:hover,.tools a:hover{background:#d4e5dc}
.nav a.active{background:#16594a;color:#fff}
a{color:var(--green);text-decoration-color:#78a69b;text-underline-offset:3px}
a:hover{color:#954107}
a:focus-visible,button:focus-visible,summary:focus-visible,input:focus-visible,select:focus-visible,[tabindex]:focus-visible{outline:3px solid #b46009;outline-offset:2px}
section{background:var(--paper);border:1px solid var(--line);border-radius:12px;margin:22px 0;padding:28px clamp(17px,3vw,36px);min-width:0;box-shadow:0 1px 4px #102f320a}
h2{font-size:clamp(23px,2.9vw,32px);line-height:1.3;letter-spacing:-.025em;margin:4px 0 17px}
h3{font-size:21px;line-height:1.45;margin:1.7em 0 .52em;color:#194e54}
h4{font-size:17px;color:#184c47;margin:12px 0 5px}
p{margin:.6em 0}
h2 em,.serial{font:650 .8em ui-monospace,monospace;color:var(--green);margin-right:.65em}
small,.note,.meta,.hint,figcaption,footer{color:var(--muted);font-size:14px}
.lead{font-size:17px;max-width:66em}
.conclusion,.callout{background:var(--pale);border-left:4px solid var(--green);padding:13px 18px;border-radius:3px;margin:1em 0}
.callout{background:var(--sand);border-color:#b06c18}
.grid,.tiles,.calc-grid,.answers{display:grid;gap:13px;grid-template-columns:repeat(3,minmax(0,1fr));margin:1em 0}
.tiles,.answers{grid-template-columns:repeat(2,minmax(0,1fr))}
.tile,.box,.recipe,.case,.plan{border:1px solid var(--line);border-radius:8px;padding:14px 17px;min-width:0}
.tile h3,.tile h4,.plan h3,.case h4,.recipe h3{margin-top:0}
.tile p,.box p,.case p{font-size:15px}
.tile strong,.box strong{font-size:18px;color:#184c47}
.tile a,.ref{white-space:nowrap}
.ref{display:inline-block;color:#125e56;background:#e6f1eb;padding:1px 6px;border-radius:4px;text-decoration:none;font:600 12px/1.65 ui-monospace,monospace;vertical-align:middle}
.ref:hover{background:#d2e7dd}
.chip{display:inline-block;background:#e8f0f3;color:#214d64;font-size:12.5px;font-weight:650;padding:2px 8px;border-radius:4px}
.chip[data-p=P2]{background:#eff0fa;color:#454477}
.chip[data-p=P3]{background:#dff0e7;color:#166041}
.chip[data-p=P4]{background:var(--sand);color:#754919}
.meta{gap:6px;margin:5px 0}
.tools{margin:15px 0}
.tools a{border:1px solid var(--line)}
figure{margin:20px 0}
.scroll,.tablewrap,.figwrap{overflow:auto;max-width:100%;border:1px solid var(--line);border-radius:7px;margin:10px 0;overscroll-behavior-inline:contain}
.figwrap{background:#f6faf7}
.figwrap svg{display:block;width:100%;height:auto;min-width:1040px}
.figwrap.zoom svg{width:1460px}
svg [data-route]{cursor:pointer}
svg [data-route]:hover rect,svg [data-route]:focus rect{stroke:#b46915;stroke-width:3}
table{border-collapse:separate;border-spacing:0;width:100%;font-size:14px;line-height:1.52;font-variant-numeric:tabular-nums;min-width:720px}
th,td{text-align:left;vertical-align:top;padding:9px 11px;border-bottom:1px solid #d7e2df}
thead th{color:#fff;background:#174d53;font-weight:600;line-height:1.45}
tbody tr:nth-child(even){background:#f1f6f5}
tbody tr:last-child td{border-bottom:none}
tbody tr:hover{background:#fff6df}
td:first-child{font-weight:600}
td small{display:block;font-size:12.5px;margin-top:4px}
table.metrics{width:max-content;min-width:max(670px,100%);max-width:none}
table.metrics th{max-width:145px;min-width:74px}
table.metrics td:not(:first-child){white-space:nowrap}
table.metrics td:first-child{min-width:135px;max-width:245px}
table.metrics th:not(:first-child),table.metrics td:not(:first-child){text-align:right}
table.assets{min-width:1870px;table-layout:fixed}
table.assets th:nth-child(1){width:232px}
table.assets th:nth-child(5),table.assets th:nth-child(7){width:94px}
table.assets th:last-child{width:292px}
table.assets th:nth-child(3){width:195px}
table.assets td:first-child,.metrics td:first-child,.assets th:first-child,.metrics th:first-child{position:sticky;left:0;box-shadow:1px 0 #c5d6cf}
table.assets td:first-child,.metrics td:first-child{background:#e7f1ec;color:#193e3c}
table.features{min-width:975px}
table.features td:nth-child(1){width:16%}
table.features td:nth-child(3){width:27%}
table.stages{min-width:795px}
.stages td:nth-child(n+4){text-align:center;white-space:nowrap}
.stages th:nth-child(n+4){text-align:center}
.stages td:first-child{width:11%}
.stages td:nth-child(2){width:23%}
.stages td:nth-child(3){width:34%}
.compare td:first-child{width:21%}
.compare td:nth-child(2){width:39%}
.bench{margin:25px 0 34px}
.bench h4{font-size:18px;margin:5px 0}
.bench:target,.recipe:target,.case:target,.source:target{outline:2px solid #b08a3c;outline-offset:4px}
.recipe,.case,.plan{margin:15px 0;padding:20px}
.recipe h3,.case h4{display:flex;gap:10px;flex-wrap:wrap;align-items:center}
.recipe .tiles{margin:10px 0}
.case .question,.answer,.example-text{font:14.5px/1.63 ui-monospace,'SFMono-Regular',Consolas,'WenQuanYi Zen Hei',monospace;overflow-wrap:anywhere;white-space:pre-wrap;min-width:0}
.case .question{background:#f3f6f5;padding:12px 14px;border-radius:5px}
.answer{border-left:3px solid #a4cebb;padding:3px 12px;margin:.35em 0}
.prediction{border-color:#ccb77a}
.answers{margin:9px 0}
.answers>div{min-width:0}
.filters,.calc{background:#f0f5f2;border:1px solid var(--line);border-radius:8px;padding:14px;margin:15px 0}
.filters{align-items:end}
.filters label,.calc label{display:grid;gap:4px;font-size:13px;color:#335851;min-width:0}
.filters label:first-child{flex:1 1 195px}
.filters label{flex:0 1 auto}
.filters output{align-self:center;margin-left:auto;color:#175845;font-variant-numeric:tabular-nums;font-weight:650}
button,input,select{border:1px solid #9fb9ad;border-radius:5px;font:inherit;background:white;color:var(--ink);padding:8px 12px;min-width:0;max-width:100%;line-height:1.45}
input,select{font-size:15px}
button{color:#144f44;cursor:pointer;font-weight:600;font-size:14px}
button:hover{background:#dbeee4}
.exports button{background:#16594a;color:white;padding:10px 16px}
.exports button:hover{background:#103934}
output{font-variant-numeric:tabular-nums;color:#115441;font-weight:700}
.calc-grid{grid-template-columns:repeat(4,minmax(0,1fr))}
.calc h4{margin-top:20px}
.calc-grid input,.calc-grid select{width:100%}
.calc table{background:white}
.calc-grid label{font-size:14px}
.plainlist{list-style:none;padding:0}
.plainlist li{border-bottom:1px solid var(--line);padding:11px 0}
.plainlist strong{display:block;color:#174d53;font-size:16px}
.plainlist li:last-child{border:none}
.source{display:grid;grid-template-columns:108px minmax(0,1fr);gap:13px;border-bottom:1px solid var(--line);padding:10px 0;font-size:14.5px}
.source code{align-self:start;font-weight:600}
.source .note{margin-top:4px;font-size:13px}
.source a.local{font-weight:650;color:#78480a}
.scope{color:var(--muted)}
summary{cursor:pointer;color:var(--green);font-weight:650;padding:8px 0}
details{margin:12px 0}
code{background:#edf3f0;padding:1px 4px;border-radius:3px;font-size:.94em}
blockquote{margin:12px 0}
footer{padding-bottom:38px}
footer a{float:right}
.js-only{display:none}
.live .js-only{display:flex}
[hidden]{display:none!important}
body:not(.live) .calc .calc-grid,body:not(.live) .interactive{display:none}
.up{float:right;font-size:13px;margin:4px 0 0 8px}

@media(max-width:1080px){.navin{flex-wrap:nowrap;overflow-x:auto}
.filters label{flex:1 1 130px}
.calc-grid{grid-template-columns:repeat(2,minmax(0,1fr))}
.filters label:first-child{flex-basis:175px}
}

@media(max-width:780px){main,footer{padding:0 10px}
header .inside{padding:30px 21px 26px}
.navin{padding:7px 9px}
.nav a{font-size:13px;padding:5px 8px}
.tiles,.answers,.grid{grid-template-columns:minmax(0,1fr)}
section{margin:13px 0;padding:20px 15px}
h2{font-size:23px}
h3{font-size:19px}
header p,.lead{font-size:16px}
.tile,.box,.recipe,.case,.plan,.calc{padding:13px}
.filters label:first-child{flex-basis:100%}
.filters,.calc-grid{gap:9px}
.filters input,.filters select,.calc input,.calc select{font-size:16px;padding:7px 8px}
.source{grid-template-columns:minmax(0,1fr);gap:3px}
.source code{justify-self:start}
.up{float:none;display:block;margin:0 0 6px}
.metrics td:first-child,table.assets td:first-child{position:static}
.metrics th:first-child,.assets th:first-child{position:static}
table.assets th:nth-child(1){width:175px}
footer{padding-bottom:30px}
.exports button{width:100%}
.note,.meta{font-size:13px}
.calc-grid label{font-size:13px}
.stats span{font-size:12px}
.tools{gap:5px}
.tools a{font-size:13px}
.case .question{font-size:14px;padding:9px}
td,th{padding:8px 9px}
.calc-grid{grid-template-columns:1fr 1fr}
.filters output{font-size:15px}
}

@media print{@page{size:A4 landscape;margin:12mm}
.nav,.up,.filters,.exports,.tools,.interactive,.js-only,.calc-grid{display:none!important}
body,header,section{background:white;color:#142629}
header p,header a,.eyebrow{color:inherit}
main,header .inside,footer{max-width:none;padding:0}
section{padding:0;box-shadow:none;border:none;border-radius:0;break-before:page}
section:first-child{break-before:auto}
.tablewrap,.figwrap{overflow:visible;border:0}
.figwrap svg,.figwrap.zoom svg{min-width:0;width:100%}
table,table.assets,table.metrics,table.features,table.stages{min-width:0;width:100%;table-layout:fixed;font-size:8pt}
table.metrics td:not(:first-child),.stages td:nth-child(n+4){white-space:normal}
table.assets th:nth-child(n),table.metrics th{width:auto;min-width:0}
th,td{padding:3px;position:static!important}
thead th{background:#ddd;color:black}
td small{font-size:7pt}
tr,.case,.recipe,figure,.plan,.bench{break-inside:avoid}
thead{display:table-header-group}
a{color:inherit}
h2,h3,h4{break-after:avoid}
}

'''
JS=r'''(() => {
'use strict';
const $=id=>document.getElementById(id), all=sel=>[...document.querySelectorAll(sel)], data=JSON.parse($('spatial-research-data').textContent);
const routes={};
for(const key of ['encoder','dataset','example']){
 const form=$(key+'-filter'), q=$(key+'-q'), selects=[...form.querySelectorAll('select')];
 const items=all(`[data-item=${key}]`).map(el=>({el,text:el.textContent.toLowerCase(),mirror:$('row-'+el.id)}));
 const update=()=>{
   let count=0;
   const terms=q.value.toLowerCase().trim().split(/\s+/);
   for(const {el,text,mirror} of items){
     const show=terms.every(t=>text.includes(t)) && selects.every(s=>!s.value||el.dataset[s.name].split('|').includes(s.value));
     el.hidden=!show;if(mirror)mirror.hidden=!show;if(show)count++;
   }
   $(key+'-count').textContent=`${count} / ${items.length}`;
   $(key+'-empty').hidden=count>0;
   if(key==='dataset')for(const section of all('.asset-group'))section.hidden=!section.querySelector('[data-item]:not([hidden])');
 };
 const reset=()=>{q.value='';for(const s of selects)s.value='';update()};
 form.addEventListener('submit',e=>e.preventDefault());form.addEventListener('input',update);form.addEventListener('change',update);
 $(key+'-reset').addEventListener('click',reset);routes[key]={update,reset};update();
}
for(const a of all('a[href^="#"]'))a.addEventListener('click',()=>{
 const target=$(a.hash.slice(1));
 if(target?.hidden && target.dataset.item)routes[target.dataset.item].reset();
});
for(const route of all('[data-route]')){
 const go=()=>{routes.encoder.reset();$('encoder-paradigm').value=route.dataset.route;routes.encoder.update();location.hash='encoders';$('encoders').scrollIntoView()};
 route.addEventListener('click',go);route.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();go()}});
}
$('zoom').addEventListener('click',e=>{const large=$('diagram-frame').classList.toggle('zoom');e.target.textContent=large?'适应版心':'放大总图';e.target.setAttribute('aria-pressed',String(large))});
const fmt=new Intl.NumberFormat('en-US',{maximumFractionDigits:2});
const put=(id,n)=>{$(id).textContent=Number.isFinite(n)&&n>=0?fmt.format(n):'—'};
const num=id=>{const e=$(id);return e.validity.valid&&e.value!==''?e.valueAsNumber:NaN};
function calculate(){
 const t=num('seconds'),whole=Math.floor(t),tail=t-whole;
 const mono=whole*13+Math.ceil(Math.round(tail*100)/8);
 const count={shuffle:Math.ceil(t*2.5),single:Math.ceil(t*12.5),mono,dual:mono*2,codec:6*Math.ceil(t*50/4),pair:Math.ceil(t*2.5)+Math.ceil(t*12.5),phase:Math.ceil(t*6.25)};
 for(const [key,n] of Object.entries(count))put('out-'+key,n);
 for(const [code,chip] of [['h','H200 SXM'],['a','910B2 PAK3']]){
   const cards=num('cards'), hours=num('work')/(cards*num('q-'+code));
   put('hours-'+code,hours);put('cost-'+code,hours*cards);
   put('peak-'+code,num('source-hours')*data.peaks[$('chip').value]/data.peaks[chip]);
 }
 for(const name of ['render','label'])put(name+'-time',num(name+'-work')/num(name+'-q'));
}
$('calculator').addEventListener('input',calculate);$('calculator').addEventListener('change',calculate);
for(const b of all('button[data-seconds]'))b.onclick=()=>{$('seconds').value=b.dataset.seconds;calculate()};calculate();
const csv=items=>{
 const fields=Object.keys(items[0]);
 const esc=x=>'"'+String(x===null?'':typeof x==='object'?JSON.stringify(x):x).replaceAll('"','""')+'"';
 return '\ufeff'+[fields,...items.map(r=>fields.map(k=>r[k]))].map(r=>r.map(esc).join(',')).join('\r\n')+'\r\n';
};
function save(name,type,contents){
 const obj=URL.createObjectURL(new Blob([contents],{type}));const a=document.createElement('a');
 a.download=name;a.href=obj;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(obj),30000);
}
$('export-ledger').onclick=()=>save('spatial-evidence.json','application/json;charset=utf-8',JSON.stringify(data,null,2)+'\n');
for(const name of ['encoders','datasets'])$('export-'+name).onclick=()=>save('spatial-'+name+'.csv','text/csv;charset=utf-8',csv(data[name]));
$('export-diagram').onclick=()=>save('spatial-audio-encoder-paradigms.svg','image/svg+xml;charset=utf-8',$('svg-source').textContent);
const nav=all('nav a').map(a=>[a,$(a.hash.slice(1))]);let current=null;
function track(){const a=(nav.filter(([,s])=>s.getBoundingClientRect().top<105).at(-1)||nav[0])[0];if(a!==current){current?.classList.remove('active');a.classList.add('active');current=a;const n=a.parentElement;n.scrollLeft=a.offsetLeft-n.offsetLeft-14}}
window.addEventListener('scroll',track,{passive:true});document.body.classList.add('live');track();
})();'''

def example_section():
    E=D['examples']
    parts=[head(5,'examples','从题面到判分：先把左右、坐标和时间说清楚'),table('协议|原点与轴|实现时要防的错位|定位',[[h(x) for x in row] for row in D['coordinates']]),
    '<p class="note">坐标来源：'+ref('audsp s23 d24 midasp bat aura owl phase dsa')+'</p>',
    '''<h3 id="controls">防捷径与反事实评测协议</h3><div class="tiles">''']
    for title,desc,k,loc in D['protocols']:
        parts.append(f'<div class="tile"><h4>{h(title)}</h4><p>{h(desc)}</p>{ref(k,loc)}</div>')
    parts.append('</div>'+local_table('audsp',13)+local_table('midasp',4))
    ntest=sum(v['kind']=='测试原题' for v in E)
    parts.append(f'<h3 id="explorer">原题、模板与模型回答</h3><p>其中 <strong>{ntest} 道测试原题</strong>直接取自作者发布的 eval / test 与实录诊断清单，可按文件名及样本 ID 复查。另收开发题、论文图例、模板、监督目标和输出，按展示位置计，不当作独立测试样本。排版换行与字形归一；原文没给真值或预测的，不代填。</p>')
    parts.append('''<div class="tools"><a href="#ex-58">TWNM 盲测</a><a href="#ex-60">真实场景</a><a href="#ex-74">双耳发布题</a><a href="#ex-01">极坐标</a><a href="#ex-03">时标轨迹</a><a href="#ex-14">选项对、解释错</a><a href="#ex-16">空间问答</a><a href="#controls">回判分协议</a></div>''')
    parts.append(filter_bar('example','例如：Monster Mountain、CONTENT、clockwise',[(k,label,sorted(set(i[k] for i in E))) for k,label in [('collection','题库'),('kind','证据性质')]]))
    def quote(v,cls):
        if isinstance(v,dict):return ''.join(f'<small>{h(k)}</small>'+quote(z,cls) for k,z in v.items())
        return f'<div lang="en" class="{cls}">{text(v)}</div>'
    for i,e in enumerate(E,1):
        kind=e['kind'];question=e['question'];ans=e['reference'];pred=e['prediction']
        parts.append(f'''<article class="case" id="{e['id']}" data-item="example" data-kind="{kind}" data-collection="{h(e['collection'])}"><div class="meta">{tag(kind)} {h(e['collection'])} · {ref(e['sources'],e['locator'])}</div><h4><span class="serial">{i:02d}</span>{h(e['type'])}</h4>''')
        if question:parts.append(quote(question,'question'))
        if ans or pred:
            parts.append('<div class="answers">')
            if ans:
                title='监督目标' if kind=='训练目标' else '参考 / 格式要求' if kind=='作答模板' else '参考答案或原图真值'
                parts.append('<div><strong>'+title+'</strong>'+quote(ans,'answer')+'</div>')
            if pred:parts.append('<div><strong>模型回答</strong>'+quote(pred,'answer prediction')+'</div>')
            parts.append('</div>')
        parts.append('<div class="note">'+h(e['scope'])+'　'+see('explorer','回题库 ↑')+'</div></article>')
    return ''.join(parts)+'</section>'

def benchmark_section():
    parts=[head(6,'benchmarks','先看任务与输入，再看分数'),'''<p>所有读数来自所引版本，不是本次复跑。横评比较交付系统；同文干预才回答某个改动有没有用。误差列向下，命中率向上；“–”或“-”沿用原表，不按零计。表格可横向滚动。</p><div class="tools">''']
    titles=['独立编码器 · 检测、方向、距离与轨迹','空间问答、开放词表检索与实际迁移','单声道能力保留 · 转写、情感与通用理解','八个选型问题 · 同场对照及证据边界']
    parts.extend(see('results-'+str(i),f'6.{i}　{title.split(" · ")[0]}') for i,title in enumerate(titles,1));parts.append('</div>')
    summaries=['先查有没有语言模型参与。F45°/1、F20° 与整轨 Acc@20° 约束不同；模拟场景、真实事件与定位筛选子集分列。','以下按出表论文分组。即使都写 SpatialSoundQA，原版、重建版、换解码器和换坐标映射也不能合成一条排名。','只有同一基座的对照才能审计遗忘。换底座、换推理提示和只给一个声道都是混杂因素。','读第二列先看改了哪一个变量。跨表专训与迁移、SFT 到 RL 的连续训练不等价于等计算量实验。']
    for part,title in enumerate(titles,1):
        parts.append(f'<h3 id="results-{part}">6.{part}　{title}</h3><p>{summaries[part-1]}</p>')
        if part==4:
            parts.append(table('待验证追问|同场读数|可带走判断与外推禁区',[[h(q),h(r)+'<small>'+see('bench-'+link,'查数字与分母')+'</small>',h(z)] for q,r,z,link in D['ablations']],'compare'))
            parts.append('<p class="note">强化学习的配对检验见 '+ref('twn','p8')+'。以下保留原始子表、读出消融和合成题诊断；未把它们混入跨系统总榜。</p>')
        for t in D['benchmarks']:
            if t['part']!=part:continue
            rows=[[h(c) for c in row] for row in t['rows']]
            parts.append('<article class="bench" id="bench-'+t['id']+'"><div class="meta">'+tag(t['kind'])+ref(t['sources'],t['locator'])+'</div><h4>'+h(t['title'])+'</h4>'+table(t['columns'],rows,'metrics','data-bench')+'<p class="note">'+h(t['note'])+'　'+see('results-'+str(part),'回本组 ↑')+'</p></article>')
    return ''.join(parts)+'</section>'

def calculator():
    def field(id_,label,v='',minimum=0,step='any'):
        return f'<label>{label}<input id="{id_}" type="number" min="{minimum}" step="{step}" value="{v}" inputmode="decimal" placeholder="填实测值"></label>'
    def out(id_,v='—'):return f'<output id="{id_}">{v}</output>'
    rows=[]
    for key,label,rate in [('shuffle','SO 仅空间增量',2.5),('single','单路名义步率',12.5),('pair','示例：12.5 语义 + 2.5 空间',15),('mono','Sphera 单声道整秒块',13),('dual','Sphera 双流交错',26),('codec','AURA 六槽',75),('phase','PhaseCoder 仅空间前缀',6.25)]:
        import math
        values=[f'{math.ceil(rate*t):,}' for t in (10,60,1800)]
        rows.append([label,str(rate),*values,out('out-'+key,values[1])])
    peaks=''.join(f'<option value="{h(k)}">{h(k)} · {v}</option>' for k,v in D['peaks'].items())
    return '''<div class="calc" id="calculator"><h3>音频序列和排期估算器</h3><p>先算语言主干看到的音频位置。下表不含文字、边界符、窗口重叠与回答；30 分钟是连续成本推演，不表示原模型支持这个上下文。</p><div class="calc-grid">'''+field('seconds','音频长度（整秒）',60,1,1)+''.join(f'<button type="button" data-seconds="{n}">{t}</button>' for n,t in [(10,'10 秒'),(60,'60 秒'),(1800,'30 分钟')])+'''</div>'''+table('接口|tok/s|10 s|60 s|30 min|当前 token 数',rows,'metrics')+'''<p class="note">Sphera 按完整 1 s 块独立上取整。AURA 的 50 Hz 先每四帧合窗，再乘六；PhaseCoder 的前缀列按 6.25 Hz 名义速率向上取整，未计 30 秒补齐；原接口每 30 秒有 188 个空间和 188 个语义 token。Pixel Shuffle 的不足一组按一组计。示例双路相加是容量假设，不是 Spatial-Omni 原机总速率。</p>
    <h4>训练排期 · 以实测吞吐为准</h4><p>固定精度、优化器与长度分桶，预热后测至少 200 个稳态步。令 W 为全部训练曝光的有效 token 数，q 为对应集群每卡每小时的有效 token 吞吐。<code>T=W/(N·q)</code> 小时；卡时为 N·T。两种卡分别填 q，不能拿一个吞吐乘峰值比冒充实测。</p>
    <div class="calc-grid">'''+field('work','训练量 W（token）')+field('cards','各集群卡数 N',8,1,1)+field('q-h','H200 SXM · q（token/卡时）')+field('q-a','910B2 PAK3 · q（token/卡时）')+'''</div>
    <h4>另算峰值等效卡时 · 只看容量</h4><p class="note">下拉框为主档稠密 FP16 标称 TFLOPS。假设利用率相同，原卡时 × 原峰值 / 目标峰值。未公开卡型或墙钟不代填；峰值换算不参加实测排期。</p><div class="calc-grid"><label>原卡型与峰值<select id="chip">'''+peaks+'</select></label>'+field('source-hours','原作业卡时')+'</div>'+table('目标平台|实测吞吐推算墙钟 h|训练卡时|等利用率峰值折算卡时',[[k,out('hours-'+code),out('cost-'+code),out('peak-'+code)] for k,code in [('H200 SXM · 989.5','h'),('昇腾 910B2 PAK3 · 376','a')]])+'''<h4>造数排期 · 两项都不并入训练卡时</h4><div class="calc-grid">'''+field('render-work','渲染段数')+field('render-q','渲染集群吞吐（段/h）')+field('label-work','教师制标题数')+field('label-q','教师服务吞吐（题/h）')+'</div><p>RIR 物理渲染：'+out('render-time')+' h　｜　LLM 制标：'+out('label-time')+' h</p><p class="note">空值、无效值或零吞吐显示 —。渲染与制标按整组资源的实测吞吐分别估墙钟，是否并行取决于依赖，不默认求和。</p></div>'

def design_section():
    parts=[head(7,'design','三套自研方案：先跑哪一组实验'),'''<p class="callout"><strong>以下是待验证的工程方案，不是内部实测。</strong> 沿用 <a href="audio-encoder-survey.html#six-map">主档六列</a>：① 声学表征，② 掩码自监督，③ AED / CTC，④ LLM-ASR，⑤ 通用理解，⑥ 空间。它们是可跳过、可汇合的能力节点。复用权重不重复收取上游预训练卡时。</p><div class="tools">''']
    parts.extend(see('plan-'+str(i),v['name'].split(' · ')[0]) for i,v in enumerate(D['blueprints']));parts.append('<a href="#gates">上线门禁</a><a href="#calculator">序列与卡时</a></div>')
    for i,v in enumerate(D['blueprints']):
        parts.append(f'<article class="plan" id="plan-{i}"><h3>{h(v["name"])}</h3><strong>{h(v["fit"])}</strong><p>{h(v["basis"])}</p>'+pairs(v['steps'])+'<p class="conclusion"><strong>适用边界　</strong>'+h(v['limit'])+'</p>'+ref(['aura','audsp midasp so','phase savvy'][i])+'</article>')
    parts.append('<h3>合成与切分 · 每个样本都能追到原始输入</h3>'+pairs(D['pipeline'])+ref('midasp ss ssc gpu pyroom metu arni motus sadie hut')+'<h3 id="gates">五项上线门禁</h3>'+table('检查|放行条件',[[h(k),h(v)] for k,v in D['gates']])+calculator())
    return ''.join(parts)+'</section>'

def audit_section():
    parts=[head(8,'audit','口径审计：哪些数字不能相加'),'<div class="tiles">']
    for title,desc,keys in D['audit']:parts.append(f'<div class="tile"><h4>{h(title)}</h4><p>{h(desc)}</p>{ref(keys)}</div>')
    parts.append('</div><h3>技术底稿 · 对照协议、数据来源和例外</h3>')
    for row in D['technical_notes']:
        body=re.sub(r'\[原文或数据入口\]\([^)]*\)','',row['evidence']).replace('**','').replace('`','')
        parts.append(expand(row['name'],'<div class="meta">'+ref(row['sources'],row['locator'])+'</div>'+''.join('<p>'+h(para.strip().removeprefix('- '))+'</p>' for para in body.splitlines() if para.strip())))
    return ''.join(parts)+'</section>'

def source_section():
    parts=[head(9,'sources','一手来源与离线导出'),'<p>PDF 按封面起算物理页，版本日期不等于首次发表日。来源按独立入口计，预印本、会议原文、发布记录分别列出，不等于独立论文数。标有“本地”的文件已在同仓库 sources/；其他链接仅在主动点击时访问，离线浏览与导出均不依赖它们。</p><div class="exports js-only">']
    for id_,name in [('ledger','完整空间账本 JSON'),('encoders','编码器配方 CSV'),('datasets','空间数据集 CSV'),('diagram','四范式总图 SVG')]:parts.append(f'<button type="button" id="export-{id_}">导出{name}</button>')
    parts.append('</div><p class="note">导出全量记录，不受筛选影响。CSV 为 UTF-8，列表与嵌套字段保留 JSON；完整账本还含逐式记录、阶段表、问题清单计数与页面证据。</p>')
    for key,s in D['sources'].items():
        v=' · '.join(str(x) for x in [s.get('version'),s['date'],s['method'],s.get('license')] if x)
        extra=''
        if s.get('local'):extra+=' · <a class="local" href="'+h(s['local'])+'">本地 '+h(s['local'])+'</a>'
        if s.get('conference'):
            c,url=s['conference'];extra+=' · <a href="'+h(url)+'">'+h(c)+'</a>'
        parts.append(f'<div class="source" id="ref-{key}"><code>{key}</code><div><a href="{h(s["url"])}">{h(s["title"])}</a><div class="note">{h(v)}{extra}</div></div></div>')
    return ''.join(parts)+'</section>'

def page(svg):
    stats=''.join(f'<span>{len(D[key])} {title}</span>' for key,title in [('encoders','份配方'),('datasets','项语料与资产'),('examples','条题例与指令'),('benchmarks','张结果表'),('sources','个一手入口')])
    nav=''.join(see(key,label) for key,label in NAV)
    data=json.dumps(D,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
    return f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="双耳、立体声、FOA 与麦阵的空间感知、几何编码和问答。逐阶段训练方案、物理前端、题例、受控消融与吞吐排期。"><title>空间音频编码器：从双耳定位到多声源问答</title><style>{CSS}</style></head>
<body id="top"><header><div class="inside"><div class="eyebrow">研究档案　/　SPATIAL AUDIO ENCODERS　·　{D['as_of']}</div><h1>空间音频编码器：从双耳定位到多声源问答</h1><p>谁在说话，在哪儿，什么时候换了位置？先分清录音里能测到什么，再看编码器读出了什么、语言模型又用了多少。</p><p><a href="audio-encoder-survey.html">音频编码器主档</a>　/　<a href="audio-decoder-survey.html">音频生成与解码器</a>　/　<a href="#calculator">算序列与排期</a></p><div class="stats">{stats}</div></div></header>
<nav class="nav" aria-label="章节"><div class="navin">{nav}</div></nav>
<main><noscript><p class="callout">脚本已关闭。全文、图表和题例可直接阅读；交互筛选、下载与动态排期需启用脚本。</p></noscript>
{overview(svg)}
{frontends()}
{encoder_section()}
{dataset_section()}
{example_section()}
{benchmark_section()}
{design_section()}
{audit_section()}
{source_section()}
</main><footer><a href="#top">回页首 ↑</a>截至 {D['as_of']} · 作者报告值与清单复核，不是本地复训成绩。统计单位以各表说明为准。</footer>
<script id="spatial-research-data" type="application/json">{data}</script>
<textarea hidden id="svg-source">{h(svg)}</textarea>
<script>{JS}</script></body></html>\n'''

def build():
    svg,w,height=diagram()
    html=page(svg)
    obj=json.dumps(D,ensure_ascii=False,indent=2)+'\n'
    for path in [SVG.parent,ROOT/'ledger']:path.mkdir(exist_ok=True)
    raster(svg,w,height)
    SVG.write_text(svg,'utf-8')
    (ROOT/'ledger/spatial-evidence.json').write_text(obj,'utf-8')
    (ROOT/'spatial-audio-encoder-survey.html').write_text(html,'utf-8')
    print('Built spatial archive:',len(html.encode()),'bytes;',w,height,'SVG;',w*2,height*2,'PNG')

if __name__=='__main__':build()
