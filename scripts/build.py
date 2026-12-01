from pathlib import Path
from html import escape as esc
import json, re, hashlib, base64, math, datetime, csv
from bs4 import BeautifulSoup as BS
from map import LANES,load_graph,make_views,build_widget
import milestones as ms
import six_stages as six
NL = chr(10)
R=Path(__file__).resolve().parents[1]; L=R/'ledger'; S=R/'sources'; B=R/'scripts'; manifest=json.loads((S/'manifest.json').read_text()); at=json.loads((L/'af-tables.json').read_text()); assert at['caption_rowsum']==at['caption_published']
H={'V100':125,'A100':312,'H100':989.5,'H200':989.5,'910B2':376,'L40':181.05}; used=set(); tags={k[0]:k[1] for k in LANES}; sha=lambda b:hashlib.sha256(b).hexdigest(); date=max(x['retrieved'] for x in manifest.values() if x.get('retrieved'))
def lines(f):return [l.strip() for l in (L/f).read_text().splitlines() if l.strip() and not l.startswith('#')]
titles=dict(l.split('|',1) for l in lines('source-titles.psv'))
assert all('file' in row for row in manifest.values()),[(k,v) for k,v in manifest.items() if 'file' not in v]
sortkeys=list(titles)+sorted(set(manifest)-set(titles)); ids={k:f'S{i:02d}' for i,k in enumerate(sortkeys,1) if k in manifest}; parsed={}
def ref(s):
 m=re.fullmatch(r'([\w-]+)(?:@(\d+)|#([\w.-]+))?',s);assert m,s;k,page,frag=m.groups();r=manifest[k];used.add(k); assert 'file' in r,s
 u=r['url'];lbl=ids[k];
 if page: assert r.get('pages') and 0<int(page)<=r['pages'],(s,r);u+='#page='+page;lbl+='·p'+page
 if frag:
  if k not in parsed:parsed[k]=BS((S/r['file']).read_bytes(),'html.parser')
  assert parsed[k].find(id=frag),(s,'unresolved');u+='#'+frag
 return dict(key=k,url=u,label=lbl,title=titles.get(k) or r.get('title') or k)
def refhtml(refs):return '<span class="refs">'+''.join(f'<a href="{esc(z["url"],quote=True)}" target="_blank" rel="noopener noreferrer" title="{esc(z["title"],quote=True)}">{z["label"]}</a>' for z in refs)+'</span>'
def cites(s):return refhtml([ref(x) for x in s.split()])
def prose(fname):return re.sub(r'\{\{([^{}]+)\}\}',lambda m:cites(m[1]),(B/fname).read_text())
def num(n):return None if n=='-' else float(n)
resources={}
for l in lines('compute.psv'):
 k,name,dev,chip,n,wall,hours,status,note,rr=l.split('|'); n=num(n);wall=num(wall);hours=num(hours); old=hours if hours is not None else n*wall if n is not None and wall is not None else None
 r=dict(id=k,name=name,device=dev,chip=chip,count=n,wall=wall,reported_card_hours=hours,card_hours=old,status=status,note=note,sources=[ref(x) for x in rr.split()] if rr!='-' else [],targets={});resources[k]=r
 for tgt in ['H200','910B2']:
  if chip in H:r['targets'][tgt]=dict(cards=math.ceil(n*H[chip]/H[tgt]) if n else None,card_hours=old*H[chip]/H[tgt] if old is not None else None)
models=[]; atlas_models=[]
tags.update({'I':'空间音频与声源定位','J':'连续声学 VAE / 并行语义塔'})
for file in ['routes-core.psv','routes-systems.psv','routes-extensions.psv','routes-frontier.psv']:
 for l in lines(file):
  if l.startswith('@'):
   key,route,name,note=l[1:].split('|');assert route in tags;m=dict(id=key,route=route,name=name,note=note,stages=[]);models.append(m)
   if file!='routes-frontier.psv':atlas_models.append(m)
  else:
   name,data,labels,obj,schedule,cc,ss,loc=l.split('|');keys=cc.split(',');assert set(keys)<=set(resources);m['stages'].append(dict(name=name,data=data,labels=labels,objective=obj,schedule=schedule,compute=keys,sources=[ref(x) for x in ss.split()],locator=loc))
assert len({m['id'] for m in models})==len(models) and all(m['stages'] for m in models); stagecount=sum(len(m['stages']) for m in models)
fmt=lambda x: '—' if x is None else f'{x:,.1f}'.removesuffix('.0');
def hours(r,v=None):
 x=r['card_hours'] if v is None else v
 if x is None:return '—'
 return ('≤ ' if r['status']=='upper' else '< ' if r['status']=='strictupper' else '≈ ')+fmt(x)
def orig(r):
 if r['id']=='nd':return '卡型、卡数、墙钟：未披露 / 未查到。'
 raw=(fmt(r['count'])+' × ' if r['count'] and not r['device'].startswith('8 GPU') else '')+r['device'];t=r['wall']; wrote='；墙钟 '+('≤' if r['status']=='upper' else '<' if r['status']=='strictupper' else '约 ')+fmt(t)+' h' if t else ('；作者估计 '+fmt(r['reported_card_hours'])+' 卡时' if r['reported_card_hours'] else '；见范围说明，无标准整段墙钟');return raw+wrote+'。'+r['note']
def model_html(m):
 parts=[]
 for j,x in enumerate(m['stages'],1):
  fields=[('数据量与数据类型',x['data']),('标注 / 训练信号',x['labels']),('训练目标 / 更新参数',x['objective']),('轮次 / 步数等',x['schedule'])];dl=''.join(f'<dt>{n}</dt><dd>{esc(v)}</dd>' for n,v in fields)
  costs='<br>'.join(esc(orig(resources[k]))+(f' <a href="#cost-{k}">看折算</a>' if resources[k]['targets'] else '') for k in x['compute']);dl+=f'<dt>集群 / 墙钟</dt><dd>{costs}</dd>';parts.append(f'<article class="stage" id="stage-{m["id"]}-{j}"><h4>{j:02d}　{esc(x["name"])}</h4><dl>{dl}</dl><p class="source">原文定位：{esc(x["locator"])}　{refhtml(x["sources"])}</p></article>')
 return f'<details class="model" id="model-{m["id"]}" data-route="{m["route"]}"><summary><span class="pill">{m["route"]}</span>{esc(m["name"])} <span class="numstage">{len(parts)} 条记录</span></summary><div class="sheet"><p class="model-note">{esc(m["note"])}</p>'+''.join(parts)+'</div></details>'
def table(headers,rows,cls=''):
 return f'<div class="tablewrap"><table class="{cls}"><thead><tr>'+''.join('<th scope="col">'+h+'</th>' for h in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(v)+'</td>' for v in row)+'</tr>' for row in rows)+'</tbody></table></div>'
rawrows=[]
for r in resources.values():
 if r['id']=='nd': continue
 target=[]
 for t in ['H200','910B2']:
  z=r['targets'].get(t,{}); ch=z.get('card_hours'); count=z.get('cards');target.append(('' if count is None else '<b>'+str(count)+'</b> 张')+(' · '+hours(r,ch)+' 卡时' if ch is not None else (' · 卡时未知' if count is not None else '不折算')))
 if r['wall'] is not None: wt=('< ' if r['status']=='strictupper' else '≤ ' if r['status']=='upper' else '≈ ')+fmt(r['wall'])+' h'
 elif r['reported_card_hours']:wt='≈ '+fmt(r['reported_card_hours']/r['count'])+' h（反推）'
 else: wt='未给整段'
 rawrows.append([f'<span id="cost-{r["id"]}">{esc(r["name"])}</span><br>{refhtml(r["sources"])}',((fmt(r['count'])+' × ') if r['count'] and not r['device'].startswith('8 GPU') else '')+esc(r['device']),wt+'<br>'+hours(r)+' 卡时' if r['card_hours'] is not None else wt+'<br>卡时未知',*target,esc(r['note'])]);
ct=table(['阶段 / 配置','原硬件','墙钟 / 原卡时','H200 SXM<br>整数卡 / 情景卡时','910B2 PAK3<br>整数卡 / 情景卡时','范围 / 不能外推到哪里'],rawrows,'costtable tight')
# CPU-only validation of release index, not a count of labels guessed from paper prose.
mu={}
for k in ('mupre','muft'):
 z=json.loads((S/manifest[k]['file']).read_bytes());mu[k]={'records':len(z),'distinct_audio_names':len({x['audio_name'] for x in z})}
assert [v['records'] for v in mu.values()]==[42867,70011]
lineage=load_graph(L,atlas_models,resources,H);lineage['scope_model_ids']=[m['id'] for m in atlas_models]; views=make_views(lineage); widget,pictures=build_widget(lineage,views)
(L/'lineage.json').write_text(json.dumps(lineage,ensure_ascii=False,indent=2)+NL)
jsdata=lambda obj:json.dumps(obj,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
widget+='<noscript><p class="flow-noscript">未启用脚本：代表分支图、文字谱系索引与后文阶段证据均可阅读。切换模型、设备与导出 SVG 需要启用脚本。</p></noscript><script type="application/json" id="lineage-graphics">'+jsdata(pictures)+'</script>'
milestones=ms.load(L,lineage,atlas_models,ref);milestones['scope_model_ids']=lineage['scope_model_ids'];primary,master_svg=ms.widget(milestones,resources,refhtml)
(L/'milestones.json').write_text(json.dumps(milestones,ensure_ascii=False,indent=2)+NL)
axis=six.load(L,models,resources,ref);atlas=six.widget(axis,models,resources,refhtml,orig)
(L/'six-stages.json').write_text(json.dumps(axis,ensure_ascii=False,indent=2)+NL)
top=prose('body-top.html').replace('%%SIX_STAGES%%',atlas).replace('%%MILESTONES%%',primary).replace('%%MILESTONE_NOTES%%',prose('milestone-notes.html')).replace('%%DIAGRAM%%',widget);bud=prose('body-budget.html').replace('%%COSTTABLE%%',ct)
mdl='<section id="models"><p class="kicker">04 / 可检索的逐阶段配方卡</p><h2>按模型逐段查：训练语料、监督信号、解冻范围与集群规模</h2><p class="reading">同一张卡片内的步骤按真实训练先后排列；写“未披露”代表在本档案核查的一手文献、模型卡或配置中无法落实到该具体阶段，绝不等于零成本。阅读“联训”时请直接核对“训练目标 / 更新参数”一栏，分清到底有没有改动声学塔或语言主干。</p><div class="controls"><label>按模型、语料、损失或机制检索<input type="search" id="search" placeholder="如  FireRed、SPIRIT、CTC、空间、LoRA"></label><label>路线分类<select id="route"><option value="">全部</option>'+''.join(f'<option value="{k}">{k} · {esc(n)}</option>' for k,n in tags.items())+'</select></label><button id="clear" type="button">重置</button><button id="expand" type="button">展开当前结果</button><button id="collapse" type="button">收起全部</button><span class="small" id="hits" aria-live="polite"></span></div><div class="models">'+''.join(model_html(m) for m in models)+'</div></section>'
app=prose('body-appendix.html'); ar=[(esc(n),fmt(v)) for n,v in at['caption_rows']];br=[list(map(esc,r)) for r in at['recipe_rows'][1:]]; app=app.replace('%%AFTABLES%%','<details><summary>AF-Whisper · 32 个来源及逐项训练对数（表 5）</summary>'+table(['来源','音频—描述对'],ar+[('<b>合计</b>',fmt(at['caption_rowsum']))])+'</details><details><summary>AF3 · 50 行数据配方（arXiv 表 11；保留原始矛盾和空格）</summary>'+table(['语料','小时','对数','S1','S2','S3','S3.5','S4'],[[('-' if v=='-' else '空白' if not v else v) for v in r] for r in br])+'</details>')
legacy=R/'legacy'; lp='audio-encoder-free.pdf'; binary=(legacy/lp).read_bytes(); app=app.replace('%%OLDPDF%%',f'<a download="{lp}" href="data:application/pdf;base64,{base64.b64encode(binary).decode()}">另存原报告 PDF（历史原件，含视觉章节）</a>')
# Arm's-length scope: community cards may evolve after the training run.
# Render source catalogue only for documents actually cited; full evidence manifest retained for export.
refdocs={}
for k,r in manifest.items():
 label=titles.get(k) or (r.get('title') or k); refdocs[k]=dict(id=ids[k],title=label,url=r['url'],file=r['file'],sha256=r['sha256'],bytes=r['bytes'],retrieved=r['retrieved'],pages=r.get('pages'),used=k in used)
refs='<section id="sources"><p class="kicker">08 / 一手来源与结构化导出</p><h2>引文目录、本地快照与机器可读账本</h2><p class="reading">下列 '+str(len(used))+' 份被正文、路线图或阶段卡直接引证的一手材料均存有本地快照并校验 SHA-256；同一工作的正式会议版与预印本、数据卡、启动脚本及 JSON 索引分别独立编号，不虚报为论文篇数。点击编号直达原文（PDF 页码对应文件物理页序）。</p><ul class="sourcelist">'+''.join(f'<li><b>{r["id"]}</b> · <a target="_blank" rel="noopener noreferrer" href="{esc(r["url"],quote=True)}">{esc(r["title"])}</a> <span>{r["retrieved"]} · {r["file"].split(".")[-1].upper()}</span></li>' for k in sortkeys if k in used and (r:=refdocs[k]))+'</ul><p><button type="button" id="export">导出完整证据与折算 JSON</button> <button type="button" id="csv">导出逐阶段 CSV 台账</button></p><p class="small reading">导出的 JSON 完整包含本页全部路线图、阶段配方、来源 URL、原件 SHA-256、AF 表 5/11 原始行以及 H200 / 910B2 折算未取整浮点值。本 HTML 为零外部依赖离线单文件，无需联网或本地构建目录即可完整交互与查阅。</p></section>'
pkg=dict(as_of=date,models=models,six_stage=axis,milestones=milestones,lineage=lineage,resources=resources,hardware_peaks=H,sources=refdocs,af_tables=at,musicqa_counts=mu,legacy=[{'file':p.name,'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}for p in sorted(legacy.iterdir()) if p.is_file()],compute_convention='FP16 nominal scenario; u_target/u_source=1 unless changed; original durations may be approximate or upper bounds. No measured cross-platform equivalence.'); jp=json.dumps(pkg,ensure_ascii=False,indent=2);(L/'evidence.json').write_text(jp+NL);
nav=[('map','六阶段图'),('six-transitions','跨段预算'),('six-guide','阶段拆解'),('six-evidence','路线档案'),('summary','核心判断'),('three','梯度与机制'),('compare','受控对照'),('models','详细配方'),('budget','H200 / 910B'),('choose','立项选型'),('audit','数据复算'),('sources','来源 / 导出')]
intro='<section id="summary"><p class="kicker">决策摘要</p><h2>立项前先想清三个问题：喂什么监督、动哪块梯度、拿什么算排期</h2><div class="leadgrid"><article><b>任务边界决定前端起点</b><p>只有无转写录音就先复用或补训自监督表征；有可靠配对转写可直接造识别塔（或用词表对齐 CTC 兼顾热插拔与投机加速）。一旦业务还要听环境声、音乐、说话语气或三维方位，单靠逐字稿微调远远不够，必须引入富描述、表现力单元或多声道几何线索。</p></article><article><b>“接入 LLM”不是一种训练策略</b><p>双冻结只训线性桥、锁死 LLM 反传更新声学塔、冻塔训 Q-Former 加 LoRA、三端全参联训，乃至砍掉外置深塔让语言主干前中层隐式学声学——架构框图看似差不多，显存开销、抗遗忘能力与模块可替换性截然不同。</p></article><article><b>缺墙钟就别硬凑总卡时</b><p>卡数只反映并行规模，乘上真实墙钟才是卡时；录音小时、问答对数、多模态混合 token 与多轮曝光更不能混算。跨 H200 SXM 与昇腾 910B2 折算只提供等有效利用率下的算术参照，真实排期必须基于目标集群分桶实测吞吐。</p></article></div><p class="small reading">范围与缩写：聚焦输入端语音识别（ASR）、副语言属性、环境声、音乐与空间音频理解，兼顾声学 VAE、离散语义/神经 codec 与无独立深塔方案。SSL＝自监督学习；AED＝注意力编码器—解码器；CTC＝连接时序分类；VAE＝变分自编码器；FOA＝一阶 Ambisonics；SSD＝自投机解码；CE＝交叉熵；LoRA＝低秩适配。数据栏 h 指音频小时，硬件栏 h 指墙钟小时；M=百万，B=十亿，T=万亿。所有数字均溯源至作者公开材料，不含自训重跑基准。</p></section>'
assert top.count('<section id="three">')==1
top=top.replace('<section id="three">',intro+'<section id="three">',1)
all_css=(B/'style.css').read_text()+(B/'lineage.css').read_text()+(B/'milestones.css').read_text()+(B/'six-stages.css').read_text()
all_js='<script>'+(B/'ui.js').read_text()+'</script><script>'+(B/'lineage.js').read_text()+'</script><script>'+(B/'milestones.js').read_text()+'</script><script>'+(B/'six-stages.js').read_text()+'</script>'
html='<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="音频与语音输入编码器的六阶段训练路线图、逐阶段数据配方与 H200、昇腾 910B2 算力审计"><title>音频与语音编码器：训练路线图、数据配方与算力审计</title><style>'+all_css+'</style></head><body><header><div class="inside"><div class="eyebrow">RESEARCH ARCHIVE　/　AUDIO &amp; SPEECH INPUT ENCODERS</div><h1>音频与语音编码器<br>训练路线图、数据配方与算力审计</h1><p>从原始波形、频谱与连续 VAE，到自监督、监督识别、通用听觉理解与三维空间定位：沿真实检查点拆解每条路线的起点、跳站、梯度流向、数据口径与跨芯片算力账本。</p><div class="stats">'+''.join('<span>'+s+'</span>' for s in [date,f'六阶段 · {len(axis["routes"])} 条路线',f'{len(models)} 组模型 / 方案',f'{stagecount} 条阶段记录',f'{len(used)} 份一手引证','零依赖离线单文件'])+'</div></div></header><nav class="nav" aria-label="章节导航"><div class="navin">'+''.join(f'<a href="#{k}">{v}</a>' for k,v in nav)+'</div></nav><main>'+top+mdl+bud+app+refs+'<p class="foot">独立研究档案 · 原 encoder-free 专题保持未改。<a href="#map">返回顶部路线图 ↑</a></p></main><script type="application/json" id="research-data">'+jp.replace('<',r'\u003c')+'</script>'+all_js+'</body></html>'
from three_routes_html import integrate as add_three_route_brief
html=add_three_route_brief(html,pkg)
assert not re.search(r'%%\w+%%|\{\{[^}]+\}\}',html);(R/'audio-encoder-survey.html').write_text(html);print('model groups',len(models),'stages',stagecount,'cited',len(used),'archived',len(manifest),'six routes',len(axis['routes']),'trace choices',len(lineage['routes']),'nodes',len(lineage['nodes']),'edges',len(lineage['edges']),'offline views',len(pictures),'bytes',len(html.encode()))
