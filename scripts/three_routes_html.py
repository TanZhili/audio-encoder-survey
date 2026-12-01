"""Inline, offline HTML edition of the same three pages as the editable PowerPoint.
The parent archive's HTML generator calls integrate() after assembling the intact full report.
"""
from html import escape
from itertools import chain
from three_routes_content import *
from three_routes_graph import *

CSS='''
/* Standalone editorial module: selectors are scoped so the interactive atlas is unchanged. */
section.br3{background:#fff;border:1px solid #d5dadc;border-radius:8px;box-shadow:none;padding:26px clamp(15px,2.7vw,34px);color:#242b2f;scroll-margin-top:70px;font-family:"Microsoft YaHei",system-ui,"WenQuanYi Zen Hei",sans-serif;line-height:1.55}.br3 .br-k{margin:0 0 7px;color:#a60823;font-weight:750;font-size:13px;letter-spacing:.06em}.br3 h2{color:#20292e;margin:0 0 6px;font-size:clamp(23px,2.6vw,32px);line-height:1.25}.br3 .br-sub{margin:0 0 17px;color:#4b575e;font-size:16px}.br3 .br-jump{display:flex;flex-wrap:wrap;gap:6px 12px;align-items:center;margin:10px 0 16px}.br3 .br-jump a,.br3 .br-cta{font-size:14px}.br3 a{color:#8f1330;text-decoration-color:#c6949e}.br3 .br-jump .br-cta{color:white;background:#ad1230;text-decoration:none;padding:6px 12px;border-radius:4px;font-weight:bold}.br3 .br-fig{margin:0}.br3 .br-fig svg{width:100%;height:auto;display:block;font-family:"Microsoft YaHei",system-ui,"WenQuanYi Zen Hei",sans-serif}.br3 .br-key{margin:8px 0 0;padding:10px 14px;background:#f3f5f5;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:15px}.br3 .br-key p,.br3 .br-cost p,.br3 .br-card p,.br3 .br-proof p{margin:0}.br3 .br-key b,.br3 .br-plain b{color:#901327}.br3 .br-refs{display:flex;flex-wrap:wrap;gap:3px 8px;align-items:center;margin:8px 0 0;font-size:12px;color:#526068}.br3 .br-refs a{white-space:nowrap}.br3 .br-plain{padding-left:0;margin:6px 0 0;list-style:none;display:none}.br3 .br-plain li{padding:9px 0;border-top:1px solid #d9e0df}.br3 .br-twrap{overflow-x:auto;border:1px solid #cdd5d7;border-radius:4px}.br3 table{width:100%;min-width:880px;border-collapse:collapse;line-height:1.5;margin:0}.br3 th,.br3 td{text-align:left;padding:7px 10px;border:0;border-bottom:1px solid #d7dddf;vertical-align:middle;line-height:1.45;font-size:14px}.br3 thead th{background:#333e45;color:white;font-weight:700;position:static}.br3 tbody tr:nth-child(even){background:#f4f6f6}.br3 td:first-child{width:46px;font-weight:bold;color:#8f1330}.br3 td:nth-child(2){font-weight:650}.br3 td:nth-child(4),.br3 td:nth-child(5){white-space:nowrap}.br3 .br-cal,.br3 .br-team{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}.br3 .br-cost{padding:9px 12px;background:#eff5f3;border-top:2px solid #448074}.br3 .br-cost b{color:#18554c}.br3 h3{margin:15px 0 6px;font-size:17px}.br3 .br-foot{font-size:13px;color:#48565e;margin:10px 0 0}.br3 details{margin:10px 0 0;background:#f9faf9;border:1px solid #dce1e0;border-radius:4px;padding:8px 12px}.br3 summary{color:#78182a;font-weight:650}.br3 .br-detail{margin:8px 0 14px}.br3 .br-detail dt{font-weight:bold;margin:10px 0 2px}.br3 .br-detail dd{margin:0}.br3 .br-card{padding:13px 15px 12px;background:#f6f7f7;border-top:3px solid var(--br-accent);display:flex;flex-direction:column;justify-content:flex-start}.br3 .br-card h3{margin:0;color:var(--br-accent);font-size:19px}.br3 .br-path{font-weight:bold;font-size:14px;padding:3px 0 9px;border-bottom:1px solid #d6dcdd}.br3 .br-card h4{color:var(--br-accent);font-size:15px;margin:12px 0 2px}.br3 .br-card p{font-size:14.5px}.br3 .br-proof{margin-top:auto;padding-top:12px}.br3 .br-proof>div{background:var(--br-tint);padding:10px}.br3 .br-proof strong{font-size:12px;color:var(--br-accent)}.br3 .br-method{margin:13px 0 0;background:#eef2f1;padding:10px 14px;border-left:4px solid #333e45}.br3 .br-method p{margin:0}.br3 .br-method p+p{margin-top:4px}.br3 .br-evidence{color:#445158;font-size:14px}.br3 .br-swipe{display:none}
@media(max-width:750px){section.br3{padding:16px 13px}.br3 .br-key,.br3 .br-team,.br3 .br-cal{grid-template-columns:1fr;gap:9px}.br3 .br-plain{display:block}.br3 .br-fig{overflow-x:auto;border:1px solid #d5dbdc}.br3 .br-fig svg{min-width:830px}.br3 .br-swipe{display:block;color:#56626a;font-size:12px;margin:3px 0 6px}.br3 .br-team{margin-top:9px}.br3 .br-sub{font-size:15px}}
@media print{section.br3{break-inside:avoid}.br3 .br-jump,.br3 .br-swipe{display:none}.br3 .br-fig svg{min-width:0}.br3 .br-twrap{overflow:visible}.br3 table{min-width:0}.br3 th,.br3 td{font-size:9pt}.br3 .br-card p{font-size:9pt}}
'''

def esc(s):return escape(s,quote=True)
def br(s):return esc(s).replace('\n','<br>')

def refs(tokens,pkg):
    arr=[]
    for tok in dict.fromkeys(tokens.split()):
        label,url,name=source(tok,pkg)
        arr.append(f'<a href="{esc(url)}" target="_blank" rel="noopener noreferrer" title="{esc(name)}">{label}</a>')
    return '<span class="br-refs">原文：'+''.join(arr)+'</span>'

def svg():
    out=['<svg xmlns="http://www.w3.org/2000/svg" id="br-route-svg" viewBox="22 81 917 338" role="img" aria-labelledby="br-svg-title br-svg-desc"><title id="br-svg-title">三条训练路线与七个输出分支</title><desc id="br-svg-desc">共用声学输入和自监督分叉。直接训练 AED 的三个编码器互不继承：Whisper、FireRedASR2 和 AuT。</desc><defs>']
    for k,c in [('main','6E7D83'),('side',GOLD)]:out.append(f'<marker id="br-arrow-{k}" viewBox="0 0 6 6" markerWidth="4.7" markerHeight="4.7" refX="6" refY="3" orient="auto"><path d="M0,0 L6,3 L0,6 z" fill="#{c}"/></marker>')
    out.append('</defs>')
    for x,label in GRAPH_HEAD:out.append(f'<text x="{x}" y="93" font-size="10.5" font-weight="700" fill="#{GRAY}">{esc(label)}</text>')
    for (x,y),(xx,yy),arrow,side,frm,to in paths():
        tag='side' if side else 'main';extra=(f' marker-end="url(#br-arrow-{tag})"' if arrow else '')+(' stroke-dasharray="3 2"' if side else '')
        out.append(f'<path d="M{x},{y} L{xx},{yy}" fill="none" stroke="#{GOLD if side else "6E7D83"}" stroke-width="1.35"{extra}/>')
    for k,(style,y,x,w,t,b) in NODES.items():
        fill,bd,hc,bc=NODE_PALETTE[style];out.append(f'<g data-br-node="{k}"><rect x="{x}" y="{y-18}" width="{w}" height="36" rx="2" fill="#{fill}" stroke="#{bd}" stroke-width="0.85"/><text x="{x+7}" y="{y-2}" font-size="13" font-weight="700" fill="#{hc}">{esc(t)}</text><text x="{x+7}" y="{y+12}" font-size="12" fill="#{bc}">{esc(b)}</text></g>')
    return ''.join(out)+'</svg>'

IDS=['three-brief','three-budget','three-own'];sectionnames=['三条主线与分支','训练资源对照','自研分工与验证']
def start(i):return f'<section class="br3" id="{IDS[i]}"><p class="br-k">三页技术简报　/　0{i+1}　{sectionnames[i]}</p><h2>{TITLES[i]}</h2><p class="br-sub">{DECKS[i]}</p>'

def sections(pkg):
    check(pkg)
    jump='<div class="br-jump"><a class="br-cta" href="'+DECK+'">打开可编辑 PowerPoint（三页）</a><a href="#three-budget">第 2 页：训练资源 ↓</a><a href="#three-own">第 3 页：自研分工 ↓</a><a href="#map">完整六阶段原图 ↓</a></div>'
    g=start(0)+jump+'<p class="br-swipe">可左右滑动总图；完整文字路线在图下方。</p><figure class="br-fig">'+svg()+'</figure><ul class="br-plain">'+''.join('<li><b>'+esc(a)+'</b><br>'+esc(b)+'</li>' for a,b in PLAIN)+'</ul><div class="br-key">'+''.join('<p><b>'+esc(a)+'</b><br>'+esc(b)+'</p>' for a,b in READOUT)+'</div><details><summary>逐条阅读路线、核对模型与来源</summary><dl class="br-detail">'+''.join('<dt>'+esc(a)+'</dt><dd>'+esc(b)+refs(t,pkg)+'</dd>' for (a,b),t in zip(PLAIN,['seed@5 seed@18','newq@4 newq@5','wh3release af3final@26 qwen2@3 omni25@4','fire2@4 fire2@5','qwen#S2.SS2 qwen#S3']))+'</dl><p>AED＝注意力编码器—解码器；SSL＝自监督学习；ASR＝自动语音识别；LLM＝大语言模型；CTC＝连接时序分类。Qwen3-ASR 是另一份报告，以小型 AuT（300M/180M）开始，不能把它的 4,000 万 h 当成 Qwen3-Omni 的训练量。'+refs('q3asr@3',pkg)+'</p></details></section>'
    hd=['路线','模型 / 训练作业','数据量与监督类型','原卡数 × 型号','原卡时','哪些步骤计入']
    q=start(1)+'<p class="br-swipe">横向滑动可查看完整资源表，逐段依据可在表后展开。</p><div class="br-twrap"><table aria-label="三条路线的分阶段数据与原设备成本"><thead><tr>'+''.join('<th scope="col">'+esc(x)+'</th>' for x in hd)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+br(x)+'</td>' for x in r[:6])+'</tr>' for r in ROWS)+'</tbody></table></div><p class="br-foot">'+esc(FOOT_BUDGET)+'<br>'+esc(CAPACITY)+'</p><h3>三项可复算的独立参照：不能作为上表模型的预算</h3><div class="br-cal">'+''.join('<div class="br-cost"><p><strong>'+esc(t)+'</strong><br>'+esc(d)+'<br><b>'+esc(v)+'</b></p>'+refs(ref,pkg)+'</div>' for t,d,v,ref in BASELINES)+'</div><details><summary>查看各行原文、阶段范围及硬件口径</summary><dl class="br-detail">'+''.join('<dt>'+esc(r[0]+' · '+r[1])+'</dt><dd>'+esc(r[7])+refs(r[6],pkg)+'</dd>' for r in ROWS)+'</dl><p>H200／910B2 仅可做情景计算：假定有效利用率相同，128 张 A100 的标称 FP16 并行容量约对应 41 张 H200 SXM 或 107 张 910B2（PAK3），不是卡时或最低配置。见<a href="#budget">完整算力账本与交互折算器</a>。</p></details></section>'
    teams=[]
    for v,col,tint in zip(OWN,[RED,TEAL,GOLD],['FBF0F1','ECF4F2','F8F2E6']):
        teams.append(f'<article class="br-card" style="--br-accent:#{col};--br-tint:#{tint}"><h3>{esc(v["name"])}</h3><p class="br-path">{esc(v["path"])}</p>'+''.join('<h4>'+t+'</h4><p>'+br(b)+'</p>' for t,b in v['blocks'])+'<div class="br-proof"><div><strong>公开受控对照 / 非自研成绩</strong><p>'+br(v['proof'])+'</p></div></div></article>')
    own=start(2)+'<div class="br-team">'+''.join(teams)+'</div><div class="br-method"><p><strong>共同预算口径：</strong>'+esc(PLAN_CALL)+'</p><p>'+esc(PLAN_FORM)+'</p></div><details><summary>自研路线的证据边界与对照出处</summary><p class="br-evidence">内部路线依据项目账本，不代表已完成的训练、已批预算或达到的指标。</p><dl class="br-detail">'+''.join('<dt>'+v['name']+'</dt><dd>'+esc(v['more'])+f' <a href="#six-detail-{v["id"]}">原始项目路线记录</a>'+refs(v['refs'],pkg)+'</dd>' for v in OWN)+'</dl></details></section>'
    return g+q+own

def integrate(html,pkg):
    assert '<section class="br3"' not in html and html.count('<main>')==1
    html=html.replace('</style>',CSS+'</style>',1).replace('<main>','<main>'+sections(pkg),1)
    return html.replace('<div class="navin">','<div class="navin"><a href="#three-brief">三页决策简报</a>',1)
