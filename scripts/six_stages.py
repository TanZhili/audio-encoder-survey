"""Six fixed capability columns; the order of a route is its directed paths, not the column order."""
from html import escape as E
from graphlib import TopologicalSorter
from itertools import pairwise
from collections import defaultdict

import re
import unicodedata

CIRC = '①②③④⑤⑥'
KINDS = {'input':'输入', 'train':'训练', 'reuse':'继承', 'side':'旁路', 'plan':'自研规划', 'via':'中间造塔'}
COLORS = {'input':('#f2f5f5','#657b80'), 'train':('#e0f1ea','#176452'), 'reuse':('#edf3fb','#396589'),
          'side':('#fcf2df','#966019'), 'plan':('#fff1eb','#b44225'), 'via':('#f3edf7','#724e78')}
W, LEFT, COL, BOX, BH, PITCH = 1388, 218, 193, 166, 68, 100
HEAD, PAD = 132, 13
UNITS = {'orig':'作者原设备', 'H200':'H200 SXM 情景', '910B2':'910B2 情景'}

def load_transitions(folder):
    items = []
    p = folder / 'stage-transitions.psv'
    if not p.exists():
        return items
    for no, row in rows(p):
        tid, path, pub, own, task, data, comp, notes = row
        items.append(dict(id=tid, path=path, public=pub, own=own, task=task, data=data, compute=comp, notes=notes))
    return items

def rows(p):
    for no, line in enumerate(p.read_text().splitlines(), 1):
        if line.strip() and not line.lstrip().startswith('#'):
            yield no, [s.strip() for s in line.split('|')]

def ids(s):
    return [] if s == '-' else s.split()

def load(folder, models, resources, ref):
    cols = []
    for no, row in rows(folder/'six-columns.psv'):
        k, title, sub, method, data, cost, check, rr = row
        cols.append(dict(id=k, title=title, sub=sub, method=method, data=data, cost=cost, check=check, refs=[ref(i) for i in ids(rr)]))
    assert len(cols) == len({c['id'] for c in cols}) == 6
    cards = {f'{m["id"]}-{j}': s for m in models for j,s in enumerate(m['stages'],1)}
    routes = []
    for no, row in rows(folder/'six-routes.psv'):
        first = row[0]
        if first.startswith('@'):
            k, group, title, sub, chains, feat, note = row
            r = dict(id=k[1:], group=group, name=title, sub=sub, chains=[c.split() for c in chains.split(';')],
                     featured=feat=='1', note=note, stops=[], transitions=[])
            assert re.fullmatch('[a-z0-9-]+', r['id']) and feat in ('0','1')
            routes.append(r); continue
        if first.startswith('~'):
            k, name, data, cost, links, ss, method = row
            a, b = k[1:].split('>'); key = a+'-'+b
            rec = dict(id=key, fr=a, to=b, kind='via'); r['transitions'].append(rec)
        else:
            k, slot, kind, name, data, cost, links, ss, method = row
            col,*track = map(int,slot.split('.')); track = track[0] if track else 1
            assert 1 <= col <= 6 and track in (1,2) and kind in KINDS and kind!='via', (r['id'],no,slot)
            rec = dict(id=k, col=col, track=track, kind=kind); r['stops'].append(rec)
        links = ids(links); assert set(links) <= cards.keys(), (r['id'],no,links)
        assert cost in {*resources, 'up','na'}, (r['id'],cost)
        rr = [ref(t) for t in ids(ss)] + [z for i in links for z in cards[i]['sources']]
        rr = list({z['url']: z for z in rr}.values()); assert rr or rec['kind']=='plan' or r['group']=='自研路线'
        rec.update(name=name, data=data, cost=cost, cards=links, refs=rr, method=method)
    assert len({r['id'] for r in routes})==len(routes)
    for r in routes:
        stops = {n['id']: n for n in r['stops']}
        assert set(stops) == {k for c in r['chains'] for k in c} and len(stops)==len(r['stops'])
        assert len({(n['col'], n['track']) for n in stops.values()})==len(stops)
        assert all(c and len(c)==len(set(c)) for c in r['chains'])
        r['edges'] = [list(e) for e in dict.fromkeys(e for c in r['chains'] for e in pairwise(c))]
        assert all([t['fr'],t['to']] in r['edges'] for t in r['transitions'])
        r['join'] = 'AND' if len({c[-1] for c in r['chains']})==1 and len(r['chains'])>1 else '分支' if len(r['chains'])>1 else '单线'
    return dict(version='six-stages-v3', columns=cols, routes=routes, transitions=load_transitions(folder), units=UNITS,
                convention='列表示能力类别而非时间先后；只按每行箭头读训练顺序。蓝框＝继承既有权重（历史另计）；橙红虚框＝自研规划路线（港研1 / 北京·盘古→北京 / 港研2）；紫框＝挂临时头做中间造塔，不属于所跨过的能力站。')

def fmt(x):
    return f'{x:,.1f}'.removesuffix('.0')

def short_cost(n, resources):
    k = n['cost']
    if k in ('na','up','nd'):
        v = '固定变换 · 无造塔' if k=='na' else '继承 · 历史另计' if k=='up' else '自研待测 · 独立建账' if n['kind']=='plan' else '卡时未披露'
        return dict.fromkeys(UNITS,v)
    rr=resources[k]; count=rr['count']; ch=rr['card_hours']; chip=rr['chip']
    special = {'hubert-dev':'256×GPU · 墙钟未知','g8or24':'8×GPU · 墙钟未知','rwdev':'1 轮消融 · 28–32 h',
               'midalign':'8×GPU · ≈192 卡时','midtotal':'全程 ≈19,200 卡时','slam-run':'4×GPU · ≈16 卡时',
               'aura4':'4×GPU · 墙钟未知','qrl':'仅 RL：32×A100 ≤768 卡时','gem12':'整机 12,288×TPUv4',
               'legotpu':'TPU Pod · 张数未知','spirit64':'64×A100 · ≈21,504 卡时',
               'w2base':'64×V100 · ≈2,458 卡时','af512':'512×A100 · 墙钟未知',
               'af128':'128×A100 · 墙钟未知','afn128':'128×H100 · 墙钟未知',
               'mel16':'16×H100 · 墙钟未知','qvae32':'32×A100 · 墙钟未知',
               'dash8':'8×A100 · 墙钟未知'}
    raw=special.get(k) or (f'{fmt(count)}×{chip}'+(f' · ≈{fmt(ch)} 卡时' if ch is not None else ' · 墙钟未知'))
    ret={'orig':raw}
    for u in ('H200','910B2'):
        z=rr['targets'].get(u)
        if not z:
            ret[u]='原卡型不明 · 不折算' if chip=='-' and k not in ('gem12','legotpu') else '非同口径 · 不折算'
        elif ch is None:
            ret[u]=f'{u} ≈{z["cards"]} 张 · 墙钟未知'
        else:
            ret[u]=('仅 RL ≤' if rr['status']=='upper' else f'{u} ≈')+f'{fmt(z["card_hours"])} 卡时'
    return ret

def t(x,y,s,size=15,fill='#203c39',weight=400,limit=0,extra=''):
    # Explicit fit for long labels so Latin uppercase / digits never exceed box width.
    w=sum((1.02 if unicodedata.east_asian_width(c) in ('W','F') else .68) for c in s)*size
    if limit and w>limit:
        extra+=f' textLength="{limit}" lengthAdjust="spacingAndGlyphs"'
    return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" {extra}>{E(s)}</text>'

def node_href(r,n):
    return '#six-record-'+r['id']+'-'+n['id']

def chain_label(r):
    nodes={n['id']:n for n in r['stops']}
    middle={(x['fr'],x['to']):x['name'] for x in r['transitions']}
    chains=[]
    for chain in r['chains']:
        parts=[]
        for j,k in enumerate(chain):
            if j and (via:=middle.get((chain[j-1],k))):parts.append('〔中间造塔：'+via+'〕')
            parts.append(CIRC[nodes[k]['col']-1]+nodes[k]['name'])
        chains.append(' → '.join(parts))
    return '；'.join(chains)

def graph(g, resources):
    # All rows are present without JavaScript. Scripted first paint selects the published overview.
    routes=g['routes']; header=[]; defs=[]
    for key,col in [('main','#3f7565'),('side','#9c743e'),('plan','#b44225')]:
        defs.append(f'<marker id="six-arr-{key}" viewBox="0 0 10 8" refX="9" refY="4" markerWidth="5.8" markerHeight="5.8" orient="auto"><path d="M0 0 L10 4 L0 8Z" fill="{col}"/></marker>')
    header.append(t(14,26,'音频编码器与多模态 LLM：六阶段训练路线图（含三条自研路线）',19.5,'#163d35',700))
    # Unified visual legend on its own sub-row so title and swatches never collide.
    swatches=[
        (14,'#e0f1ea','#176452','','训练本步'),
        (106,'#edf3fb','#396589','','继承权重'),
        (198,'#f2f5f5','#657b80','','输入前端'),
        (290,'#f3edf7','#724e78','3 2','紫框＝中间造塔'),
        (416,'#fff1eb','#b44225','4 2','红虚框＝自研规划'),
        (556,'#fcf2df','#966019','4 2','棕虚框＝旁路分支'),
    ]
    for sx,bg,bd,dsh,lab in swatches:
        da=f' stroke-dasharray="{dsh}"' if dsh else ''
        header.append(f'<rect x="{sx}" y="37" width="13" height="13" rx="3" fill="{bg}" stroke="{bd}" stroke-width="1.4"{da}/>')
        header.append(t(sx+18,48,lab,12.2,'#355249',600))
    header.append(t(706,48,'提示：箭头跨过空白列 ≠ 做过该阶段；AND＝多路并行汇入；点击节点查看详情',12,'#4b665d',500))
    header.append(t(14,97,'路线 / 版本（按路线家族排序）',14.5,'#35554a',700))
    for i,c in enumerate(g['columns']):
        x=LEFT+COL*i
        header += [f'<rect x="{x}" y="62" width="{COL-5}" height="57" rx="6" fill="#eaf2ed" stroke="#cfe0d6" stroke-width="1"/>',
                   t(x+8,84,f'{CIRC[i]} '+c['title'],14.8,'#1f483e',700,COL-20),
                   t(x+8,106,c['sub'],12,'#46665b',450,COL-20)]
    groups=[]; y=HEAD
    for idx,r in enumerate(routes):
        nodes={n['id']:n for n in r['stops']}; max_tr=max(n['track'] for n in nodes.values())
        vias_top=any(nodes[tr['fr']]['track']==1 for tr in r['transitions'])
        top_pad = PAD + (12 if vias_top else 0)
        h = top_pad + (max_tr-1)*PITCH + BH + 14
        coords={key:(LEFT+(n['col']-1)*COL+9, top_pad+(n['track']-1)*PITCH) for key,n in nodes.items()}
        row=[f'<rect width="{W}" height="{h}" fill="{("#fffaf7" if r["group"]=="自研路线" else "#fbfcfa" if idx%2==0 else "#f4f7f4")}"/><path d="M0 .5 H{W}" stroke="{("#ecc5b6" if r["group"]=="自研路线" else "#dce5df")}"/>']
        if r['group']=='自研路线':
            row.append(f'<rect x="0" y="0" width="4" height="{h}" fill="#c73e1d"/>')
        for j in range(6): row.append(f'<path d="M{LEFT+j*COL-3} 5 v{h-10}" stroke="#dfe7e1" stroke-dasharray="2 4"/>')
        title_id='six-detail-'+r['id']; row.append(f'<a href="#{title_id}" data-six-rowlink="{r["id"]}" aria-label="{E(r["name"]+"：完整路线",quote=True)}"><title>{E(r["note"])}</title><rect x="5" y="7" width="{LEFT-14}" height="{min(h-12,78)}" rx="5" fill="transparent"/>')
        badge_txt = r['group'] + (' · 双路 AND' if r['join']=='AND' else ' · 分叉支路' if r['join']=='分支' else '')
        row.extend([t(14,25,badge_txt,11.5,'#b44225' if r['group']=='自研路线' else '#4c675d',700 if r['group']=='自研路线' else 650,LEFT-26),
                    t(14,48,r['name'],16,'#8d2810' if r['group']=='自研路线' else '#1b4137',700,LEFT-26),
                    t(14,70,r['sub'],12.2,'#6b3d2e' if r['group']=='自研路线' else '#465e56',450,LEFT-26),'</a>'])
        # Separate incoming horizontal ports when two branches merge into the same node (AND).
        in_h = defaultdict(list)
        for a,b in r['edges']:
            if coords[a][0] != coords[b][0]:
                in_h[b].append(a)
        for b, srcs in in_h.items():
            srcs.sort(key=lambda s: (coords[s][1], coords[s][0]))
        for a,b in r['edges']:
            x,yt=coords[a]; X,Y=coords[b]; mid=yt+BH/2
            ek=nodes[b]['kind']; style='side' if ek=='side' else 'plan' if (ek=='plan' or nodes[a]['kind']=='plan') else 'main'
            color={'side':'#9c743e','plan':'#b44225','main':'#3f7565'}[style]; dash=' stroke-dasharray="5 4"' if style!='main' else ''
            if X==x:
                xx=x+BOX/2; down=Y>yt
                sy = yt+BH+1 if down else yt-1
                ey = Y-3 if down else Y+BH+3
                p=f'M{xx} {sy} V{ey}'
            else:
                siblings = in_h[b]
                if len(siblings) > 1:
                    pos = siblings.index(a)
                    offset = (pos - (len(siblings)-1)/2) * 18
                    M = Y + BH/2 + offset
                else:
                    M = Y + BH/2
                direction=1 if X>x else -1
                start=x+BOX if direction>0 else x
                end=X-3 if direction>0 else X+BOX+3
                bend=end-direction*15
                p=f'M{start} {mid:g} H{end:g}' if abs(mid-M)<0.5 else f'M{start} {mid:g} H{bend:g} V{M:g} H{end:g}'
                # Draw a subtle white halo where an arrow crosses empty columns so pass-through is visually distinct
                if abs(nodes[b]['col'] - nodes[a]['col']) > 1:
                    row.append(f'<path d="{p}" stroke="{("#fbfcfa" if idx%2==0 else "#f4f7f4")}" stroke-width="5.2" fill="none" stroke-linejoin="round"/>')
            row.append(f'<path data-six-from="{a}" data-six-to="{b}" d="{p}" stroke="{color}" stroke-width="2.3" fill="none" stroke-linejoin="round" marker-end="url(#six-arr-{style})"{dash}/>')
        # Add an explicit AND pill for any dual-input merge target (horizontal OR vertical+horizontal)
        in_all = defaultdict(list)
        for a,b in r['edges']:
            in_all[b].append(a)
        for b, srcs in in_all.items():
            if len(srcs) > 1 and r['join']=='AND':
                X,Y=coords[b]
                px = X - 38
                py = Y + BH/2 - 8.5 if len(in_h[b]) > 1 else Y + BH + 4
                if len(in_h[b]) <= 1:
                    px = X + BOX/2 + 6
                row.append(f'<rect x="{px:g}" y="{py:g}" width="26" height="17" rx="4" fill="#e6f2ec" stroke="#4d8574" stroke-width="1"/>')
                row.append(t(px+13,py+12.2,'AND',9.5,'#1d5948',700,0,'text-anchor="middle"'))
        for tr in r['transitions']:
            x1,y1=coords[tr['fr']]; x2,_=coords[tr['to']]; xx=(x1+BOX+x2)/2; box_y=y1-10
            row.append(f'<a href="{node_href(r,tr)}" data-six-via="{tr["id"]}" aria-label="{E(tr["name"],quote=True)}"><title>{E(tr["name"]+"："+tr["method"])}</title><rect x="{xx-102}" y="{box_y}" width="204" height="54" rx="6" fill="#f5eff9" stroke="#8a6399" stroke-width="1.3" stroke-dasharray="4 2"/>')
            row+= [t(xx,box_y+16,'中间造塔：'+tr['name'],11.8,'#583866',700,190,'text-anchor="middle"'),
                   t(xx,box_y+33,tr['data'],11.5,'#3d2947',450,190,'text-anchor="middle"')]
            for u,label in short_cost(tr,resources).items():
                attr=f'text-anchor="middle" data-six-unit="{u}"'+(' display="none"' if u!='orig' else '')
                row.append(t(xx,box_y+48,label,11.2,'#5e4568',550,190,attr))
            row.append('</a>')
        for key,n in nodes.items():
            x,yy=coords[key]; bg,border=COLORS[n['kind']]; dash=' stroke-dasharray="5 3"' if n['kind'] in ('side','plan') else ''
            row.append(f'<a transform="translate({x},{yy})" href="{node_href(r,n)}" data-six-stop="{key}" data-six-col="{n["col"]}" data-six-kind="{n["kind"]}" aria-label="{E(r["name"]+"："+n["name"]+"，"+n["data"],quote=True)}"><title>{E(KINDS[n["kind"]]+" · "+n["method"])}</title><rect width="{BOX}" height="{BH}" rx="7" fill="{bg}" stroke="{border}" stroke-width="1.45"{dash}/>')
            row += [t(9,20,n['name'],14.8,border,700,BOX-17),t(9,40,n['data'],13.3,'#243d37',450,BOX-17)]
            for u, label in short_cost(n,resources).items():
                attr=f'data-six-unit="{u}"'+(' display="none"' if u!='orig' else '')
                row.append(t(9,57,label,11.9,'#445a53',450,BOX-16,attr))
            row.append('</a>')
        groups.append(f'<g data-six-route="{r["id"]}" data-height="{h}" data-featured="{int(r["featured"])}" data-group="{E(r["group"],quote=True)}" transform="translate(0,{y})">'+''.join(row)+'</g>'); y+=h
    height=y+6
    font_css="system-ui,'WenQuanYi Zen Hei','Microsoft YaHei',sans-serif"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" id="six-map" width="{W}" height="{height}" viewBox="0 0 {W} {height}" data-head="{HEAD}" style="font-family:{font_css}" role="group" aria-labelledby="six-svg-title six-svg-desc">'
            '<title id="six-svg-title">六阶段音频编码器训练路线图</title><desc id="six-svg-desc">横轴按六类能力划分而非强制顺序。沿每行箭头查看起点、实训、继承、中间造塔与多塔汇合；点击任意节点查看方法、数据量、硬件与原始文献定位。</desc><defs>'+''.join(defs)+'</defs><rect width="100%" height="100%" fill="#fff"/>'+''.join(header+groups)+'</svg>')

def widget(g, models, resources, refhtml, orig):
    routes=g['routes']; cols=g['columns']; trans=g.get('transitions',[]); cards={f'{m["id"]}-{i}': x for m in models for i,x in enumerate(m['stages'],1)}
    groups=list(dict.fromkeys(r['group'] for r in routes)); featured=sum(r['featured'] for r in routes); public=sum(r['group']!='自研路线' for r in routes); own_cnt=sum(r['group']=='自研路线' for r in routes)
    def opt(value,label):return f'<option value="{E(value,quote=True)}">{E(label)}</option>'
    select=''.join([opt('featured',f'精选路线（含 3 条自研）· {featured} 条'),opt('all',f'全部路线 · {len(routes)} 条'),'<optgroup label="按路线家族筛选">',*(opt('g:'+x,x) for x in groups),'</optgroup><optgroup label="单看某一条模型 / 实验">',*(opt(r['id'],r['name']+' · '+r['sub']) for r in routes),'</optgroup>'])
    def cardlinks(st):
        return ' '.join(f'<a href="#stage-{i}">{E(cards[i]["name"])}</a>' for i in st['cards'])
    def entry(r,n):
        k=n['kind']; title=KINDS[k] if k=='via' else CIRC[n['col']-1]+' '+KINDS[k]; cost=n['cost']
        if cost in ('up','na'):
            cost_text='本步直接加载既有检查点，不把上游造塔卡时重复计入下游增量；上游训练背景见引文。' if cost=='up' else '此处为输入特征变换或切块接口，无独立前端造塔作业（在线特征提取与随主干同训的浅层仍占运行时开销）。'
        elif k=='plan':cost_text='属项目待定方案，尚未提供实训卡数、墙钟或完成状态。'
        else:
            z=resources[cost];cost_text=orig(z)
            if z['card_hours'] is not None:cost_text+=' 原设备折合：'+('≤ ' if z['status']=='upper' else '< ' if z['status']=='strictupper' else '≈ ')+fmt(z['card_hours'])+' 卡时。'
        lab=E(n['name']); extra=f' <a href="#cost-{cost}">查看算力账本与折算</a>' if cost not in ('up','na','nd') else ''
        return (f'<article class="six-record" id="{node_href(r,n)[1:]}"><h4><small>{title}</small> {lab}</h4>'
                f'<dl><dt>数据与范围</dt><dd>{E(n["data"])}</dd><dt>目标与参数</dt><dd>{E(n["method"])}</dd><dt>硬件与耗时</dt><dd>{E(cost_text)}{extra}</dd></dl>'
                +(f'<p class="small">关联阶段卡：{cardlinks(n)}</p>' if n['cards'] else '')
                +(f'<p class="small">一手证据：{refhtml(n["refs"])}</p>' if n['refs'] else '<p class="small">来源性质：项目规划路线，非已发表论文实绩。</p>')+'</article>')
    index=[]; mobile=[]
    for r in routes:
        detail='six-detail-'+r['id']; lookup={x['id']:x for x in r['stops']}
        # A dual-input recipe must introduce both inputs before the operation that joins them.
        pred={k:[] for k in lookup}
        for a,b in r['edges']:pred[b].append(a)
        sequence=[]
        for k in TopologicalSorter(pred).static_order():
            sequence.extend(tr for tr in r['transitions'] if tr['to']==k)
            sequence.append(lookup[k])
        body=[entry(r,n) for n in sequence]
        walk=E(chain_label(r)); badge='' if r['join']=='单线' else f'<span class="six-badge">{E("双路 AND" if r["join"]=="AND" else "分叉支路")}</span>'
        line='<b>'+E(r['name'])+'</b> <small>'+E(r['sub'])+'</small>'
        index.append(f'<details class="six-detail" id="{detail}"><summary>{line}{badge}</summary><p class="six-walk">{walk}</p><p>{E(r["note"])}</p>'+''.join(body)+'<a href="#six-atlas">↑ 返回六阶段路线图</a></details>')
        budgets=[]
        for n in sequence:
            if n['kind'] not in ('train','side','via','plan'):continue
            units=''.join(f'<span data-six-list-unit="{u}"'+(' hidden' if u!='orig' else '')+f'>{E(val)}</span>' for u,val in short_cost(n,resources).items())
            budgets.append(f'<p><a href="{node_href(r,n)}">{E(n["name"])}</a>：{E(n["data"])} · {units}</p>')
        mobile.append(f'<li data-six-list="{r["id"]}"><div class="six-li-head"><a href="#{detail}">{line}</a>{badge}</div><div class="six-li-walk">{walk}</div><div class="six-list-budget">'+''.join(budgets)+'</div></li>')
    guides=[]
    for i,c in enumerate(cols,1):
        cells=[('核心机制与梯度',c['method']),('代表数据规模',c['data']),('代表算力锚点',c['cost']),('验收与防坑要点',c['check'])]
        guides.append(f'<details class="six-guide" id="six-guide-{c["id"]}"><summary><small>{CIRC[i-1]}</small> {E(c["title"])} <span class="six-gsub">{E(c["sub"])}</span></summary><dl>'+''.join(f'<dt>{a}</dt><dd>{E(b)}</dd>' for a,b in cells)+'</dl>'+refhtml(c['refs'])+'</details>')
    jumps=''.join(f'<a href="#six-guide-{c["id"]}">{CIRC[i]} {E(c["title"])}</a>' for i,c in enumerate(cols))
    trans_rows=''.join(
        f'<tr><td><b>{E(tr["path"])}</b><br><span class="small">{E(tr["own"])}</span></td>'
        f'<td>{E(tr["public"])}</td><td>{E(tr["task"])}</td><td>{E(tr["data"])}</td><td>{E(tr["compute"])}</td><td>{E(tr["notes"])}</td></tr>'
        for tr in trans
    )
    trans_block=(
        '<h3 id="six-transitions">跨阶段演进预算总表：从某个左站到右站，需要什么任务、数据量与算力？</h3>'
        '<p class="reading">下表将所有路线按“起点站 → 目标站”的跨段跃迁归类，统一用<strong>音频小时（h / 万 h）</strong>、<strong>样本条数（万对 / 万条）</strong>与<strong>折算卡时（原卡时 / H200 / 910B2 情景卡时）</strong>横向对齐，并标注三条自研路线（港研1、北京·盘古→北京、港研2）的直接对标区间。数据与算力均来自公开披露实绩，代表跑通参考规模而非理论下限。</p>'
        '<div class="tablewrap"><table class="tight trans-table"><thead><tr>'
        '<th>跨段路径与自研映射</th><th>典型公开路线</th><th>核心训练任务与参数更新</th><th>可比数据量范围（统一口径）</th><th>可核算力锚点（原设备 / H200 / 910B2）</th><th>口径边界与防坑</th>'
        '</tr></thead><tbody>'+trans_rows+'</tbody></table></div>'
    ) if trans else ''
    return (f'<div id="six-atlas"><p class="kicker">01 / 六阶段训练路线图（含自研规划）</p><h2>同样是听声音，不同模型与三条自研路线的起点、跳站与终点差在哪？</h2>'
        '<p class="six-lede">把音频输入路线放在六个能力站（①声学表征 → ②掩码自监督 → ③监督识别 → ④LLM 转写 → ⑤LLM 通用理解 → ⑥空间音频）上按路线家族排序对齐：最上方置顶<strong>三条自研规划路线</strong>——<strong>港研1</strong>（继承③ FireRedASR2 编码器直通⑤通用音频 LLM）、<strong>北京·盘古 → 北京</strong>（①表征 → ②盘古 SSL 底座 → ④北京 LLM ASR）与<strong>港研2</strong>（基于①自研 RedAE 连续表征直通⑤的 Encoder-Free 通用音频 LLM）；其下依次排布<strong>自监督路线</strong>、<strong>监督识别路线</strong>、<strong>通用理解路线</strong>、<strong>无深塔与连续 VAE 对照</strong>及<strong>空间音频路线</strong>。<strong>读图时只认每条路线实际画出的起点、有向箭头和停点，切忌把空白列当成必经步骤。</strong></p>'
        f'<div class="six-toolbar" hidden><label>筛选路线<select id="six-select">{select}</select></label><label>算力口径<select id="six-currency">'+''.join(opt(k,v) for k,v in UNITS.items())+'</select></label>'
        '<button type="button" id="six-toggle" aria-pressed="false">切换文字卡片</button><button type="button" id="six-save">导出当前 SVG</button><span id="six-status" role="status" aria-live="polite"></span></div>'
        '<nav id="six-text-key" aria-label="六类能力编号对照" hidden>'+jumps+'</nav>'
        '<figure class="six-figure"><div class="six-scroll" id="six-scroll" role="region" aria-label="六列横向训练路线图，可左右滑动，点击任意节点打开配方与引文" tabindex="0">'+graph(g,resources)+'</div>'
        '<ol id="six-list" hidden>'+''.join(mobile)+'</ol><figcaption>图 1a · 按“自研路线 → 自监督 → 监督识别 → 通用理解 → 无深塔/VAE → 空间音频”六家族排序。统一单位：音频时长以 h / 万 h 计，样本量以万对 / 万条计，多模态以 B / T token 计，算力优先标卡数×卡型与可核卡时（切换上方算力口径可即时查看 H200 / 910B2 折算）。点击任意方框查看详细训练任务、数据、硬件与一手引证。</figcaption></figure>'
        '<p class="six-mobile-note small">窄屏默认展示结构化路线卡片；点击上方“切换六列图”可查看完整横向矩阵并左右滑动。</p><noscript><p>当前未启用脚本：上方完整展示全部路线矩阵，点击任意节点可直接跳至下方折叠档案。</p></noscript>'
        '<p class="small" id="six-unit-note">图内默认显示作者披露的原训练设备；卡数代表并行规模而非总卡时。蓝框继承上游权重时，不把历史造塔账重复加进下游，也不代表上游零成本；橙红虚框为三条自研规划路线，实训预算独立建账。</p>'
        + trans_block +
        '<h3 id="six-guide">六站拆解：每一站到底在训什么、花多少数据与算力、怎么验收？</h3><p class="reading">下列数字均取自具名论文或技术报告的实报值，代表作者跑通那套系统所用的公开规模，而非理论最低门槛。横向对比前，请务必分清唯一录音小时、指令问答对、混合多模态 token、多轮重采样曝光与 GPU 卡时。</p><div class="six-guides">'+''.join(guides)+'</div>'
        '<h3 id="six-evidence">逐条路线完整档案（起点 → 箭头 → 停点）</h3>'+f'<p class="reading">共收录 {public} 条公开实证路线与 {own_cnt} 条自研规划路线（港研1、北京·盘古→北京、港研2）。展开任一条目即可按拓扑顺序核对每一步的数据、损失、更新参数与原文页码。</p><div class="six-index">'+''.join(index)+'</div>'
        '<dialog id="six-dialog" aria-label="路线节点与证据"><div class="six-dhead"><b id="six-dtitle"></b><button type="button" id="six-close" autofocus>关闭 ×</button></div><div id="six-dbody"></div></dialog>'
        '<p class="small">快速跳读：'+jumps+' · <a href="#six-transitions">跨阶段跃迁预算表</a> · <a href="#budget">查看 H200 / 910B2 折算规则</a></p></div>')
