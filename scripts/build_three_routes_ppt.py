"""Build the three editorial pages using the official template and native PowerPoint objects."""
from pathlib import Path
from collections import OrderedDict
from lxml import etree as ET
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE,MSO_CONNECTOR
from pptx.enum.text import MSO_ANCHOR,PP_ALIGN,MSO_AUTO_SIZE
from pptx.oxml import parse_xml
from pptx.oxml.ns import qn,nsdecls
from pptx.util import Pt
from three_routes_content import *
from three_routes_graph import *

PKG=json.loads((ROOT/'ledger/evidence.json').read_text());check(PKG)
FONT='Microsoft YaHei'; rgb=RGBColor.from_string; P=Pt
prs=Presentation(ROOT/'huawei_template_official.pptx'); assert 959 < prs.slide_width.pt < 962 and prs.slide_height.pt==540
LAY=next(x for m in prs.slide_masters for x in m.slide_layouts if x.name=='1_Chinese text page')
for item in list(prs.slides._sldIdLst):prs.part.drop_rel(item.rId);prs.slides._sldIdLst.remove(item)
# Neutral distribution: retain the official light master/logo, not its stock confidentiality and dummy folio.
for shp in list(LAY.slide_master.shapes):
    if shp.has_text_frame and shp.text in ('Huawei Confidential','‹#›'):shp._element.getparent().remove(shp._element)
prs.core_properties.title='音频编码器的三条训练路线';prs.core_properties.subject='阶段资源与港研、北京、盘古的自研验证';prs.core_properties.author='音频编码器调研组';prs.core_properties.keywords='SSL; AED; LLM-ASR; AF-Whisper; AuT; 音频编码器'

def dx(x):return int(x*prs.slide_width/960)
def dxy(x,y,w,h):return dx(x),P(y),dx(w),P(h)
def runfont(p,size,bold,col):
    for r in [p,*p.runs]:
        r.font.name=FONT;r.font.size=P(size);r.font.bold=bold;r.font.color.rgb=rgb(col)
        pr=(r._p.get_or_add_pPr().get_or_add_defRPr() if r is p else r._r.get_or_add_rPr());pr.set('lang','zh-CN');pr.set('altLang','en-US')
        for k in ('ea','cs'):
            child=pr.find(qn('a:'+k));
            if child is None:child=ET.SubElement(pr,qn('a:'+k))
            child.set('typeface',FONT)

def spec(t,size=12,b=False,col=INK,line=None,gap=0):return (t,size,b,col,line or size*1.2,gap)

def fill_text(tf,rows,pad=(0,0,0,0),wrap=False,align=PP_ALIGN.LEFT,anchor=MSO_ANCHOR.MIDDLE):
    tf.clear();tf.margin_left=P(pad[0]);tf.margin_top=P(pad[1]);tf.margin_right=P(pad[2]);tf.margin_bottom=P(pad[3]);tf.word_wrap=wrap;tf.auto_size=MSO_AUTO_SIZE.NONE;tf.vertical_anchor=anchor
    for n,(s,size,b,c,line,gap) in enumerate(rows):
        p=tf.paragraphs[0] if n==0 else tf.add_paragraph();p.text=s.replace('\n','\v');p.alignment=align;p.level=0;p.space_before=P(0);p.space_after=P(gap);p.line_spacing=P(line);runfont(p,size,b,c)
        pp=p._p.get_or_add_pPr();pp.set('marL','0');pp.set('indent','0');none=ET.Element(qn('a:buNone'));pp.insert_element_before(none,'a:tabLst','a:defRPr','a:extLst')

def box(sl,name,x,y,w,h,rows=None,fill=None,border=None,bw=.8,pad=(0,0,0,0),wrap=False,align=PP_ALIGN.LEFT,anchor=MSO_ANCHOR.MIDDLE):
    sh=(sl.shapes.add_shape(MSO_SHAPE.RECTANGLE,*dxy(x,y,w,h)) if fill or border else sl.shapes.add_textbox(*dxy(x,y,w,h)))
    sh.name=name
    if fill:sh.fill.solid();sh.fill.fore_color.rgb=rgb(fill)
    else:sh.fill.background()
    if border:sh.line.color.rgb=rgb(border);sh.line.width=P(bw)
    else:sh.line.fill.background()
    if rows:fill_text(sh.text_frame,rows,pad,wrap,align,anchor)
    else:sh.text_frame.clear()
    return sh

def rule(sl,name,x,y,w,h,c):return box(sl,name,x,y,w,h,fill=c)

def frame(page):
    sl=prs.slides.add_slide(LAY)
    for sh in list(sl.shapes):
        if sh.is_placeholder and sh.placeholder_format.idx!=1:sh._element.getparent().remove(sh._element)
    tag=['技术路线','阶段资源','自研规划'][page-1];idx=f'0{page}'
    rule(sl,'Brand / 标题标记',27,15,3.8,13,BRAND)
    box(sl,'Section / 栏目',37,12,470,17,[spec(f'{idx}   /   {tag}     ·     音频编码器调研',9,True,RED)])
    box(sl,'Edition / 档案',604,12,330,17,[spec('技术评审简报     /     资料截至 '+PKG['as_of'],9,False,GRAY)],align=PP_ALIGN.RIGHT)
    t=sl.placeholders[1];t.left,t.top,t.width,t.height=dxy(27,30,906,30);t.name='Title / '+TITLES[page-1]
    fill_text(t.text_frame,[spec(TITLES[page-1],22,True,INK,26)])
    box(sl,'Standfirst / 导读',27,62,907,16,[spec(DECKS[page-1],12,False,GRAY,14)])
    rule(sl,'Footer / 基线',27,498,907,.75,BORDER)
    box(sl,'Footer / 页码',28,501,62,18,[spec(f'{idx}  /  03',9,True,RED)])
    box(sl,'Footer / 来源指引',89,501,685,18,[spec('音频编码器调研   ·   项目资料汇编，非官方发布   |   原文页码及证据链接见本页备注与 HTML。',9,False,GRAY)])
    return sl

def note(sl,paras,refs):
    p=sl.notes_slide.notes_text_frame;p.text='\n\n'.join(paras)+'\n\n一手资料（编号与 HTML 档案一致；PDF 页码为物理页序）\n'+'\n'.join(label+'  '+name+'  '+url for label,url,name in (source(a,PKG) for a in dict.fromkeys(refs.split())))

def arrow(sl,i,seg,nodes):
    (x,y),(xx,yy),end,side,frm,to=seg
    a=sl.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,dx(x),P(y),dx(xx),P(yy));a.name=f'Edge {i:02} / {frm or "分叉"} → {to or "分叉"}'
    a.line.color.rgb=rgb(GOLD if side else '6E7D83');a.line.width=P(1.35)
    if frm:a.begin_connect(nodes[frm],3)
    if to:a.end_connect(nodes[to],1)
    ln=a.line._get_or_add_ln()
    if side:ln.append(parse_xml('<a:prstDash '+nsdecls('a')+' val="dash"/>'))
    if end:ln.append(parse_xml('<a:tailEnd '+nsdecls('a')+' type="triangle" w="med" len="med"/>'))
    tree=a._element.getparent();tree.remove(a._element);tree.insert(2,a._element)

def slide_one():
    sl=frame(1)
    for x,s in GRAPH_HEAD:
        box(sl,'Axis / '+s,x,83,115,14,[spec(s,10,True,GRAY,11.8)])
    nd={}
    for k,(kind,y,x,w,t,b) in NODES.items():
        fill,bd,hc,bc=NODE_PALETTE[kind]; nd[k]=box(sl,'Node / '+k+' / '+t,x,y-18,w,36,[spec(t,13,True,hc,15),spec(b,12,False,bc,14)],fill,bd,.85,(7,0,5,0))
    for i,seg in enumerate(paths()):arrow(sl,i,seg,nd)
    # Compact glossary & disambiguation; in the graph R3 stays on its own direct-supervision trunk.
    for i,(tag,body) in enumerate(READOUT):
        x=27+459*i;box(sl,'Readout / '+tag,x,428,448,61,[spec(tag,12,True,RED,15,2),spec(body,12,False,INK,15)],'F4F5F5',None,pad=(10,4,10,4),wrap=True)
    note(sl,['路线 1 和路线 2 都从声学输入走向掩码自监督；共享的是学习范式，不是模型权重。AED＝注意力编码器—解码器；SSL＝自监督学习；ASR＝自动语音识别；LLM＝大语言模型；CTC＝连接时序分类。']+[title+'：'+body for title,body in PLAIN]+['注意：Qwen3-ASR 的小型 AuT（300M/180M）属于另一份报告；其 4,000 万 h 不应记入 Qwen3-Omni 的 2,000 万 h。'], 'seed@5 seed@18 newq@4 newq@5 wh3release fire2@4 fire2@5 firecfg af3final@26 af3final@7 qwen2@3 omni25@4 qwen#S2.SS2 qwen#S3 q3asr@3')

def cell_border(c,col):
    pp=c._tc.get_or_add_tcPr()
    for side in ('lnL','lnR','lnT','lnB'):
        el=pp.find(qn('a:'+side));
        if el is not None:pp.remove(el)
        el=parse_xml(f'<a:{side} {nsdecls("a")} w="7500" cap="flat"><a:solidFill><a:srgbClr val="{col}"/></a:solidFill><a:prstDash val="solid"/></a:{side}>');pp.insert(0,el)

def slide_two():
    sl=frame(2);widths=[46,166,286,106,82,221];height=21+sum(r[-1] for r in ROWS)
    shp=sl.shapes.add_table(len(ROWS)+1,6,*dxy(27,84,sum(widths),height));shp.name='Native table / 路线 × 训练作业 × 资源';ta=shp.table
    ta.first_row=False;ta.first_col=False;ta.horz_banding=False;ta.vert_banding=False
    for c,w in zip(ta.columns,widths):c.width=dx(w)
    data=[['路线','模型 / 训练作业','数据量与监督类型','原卡数 × 型号','原卡时','哪些步骤计入']]+[r[:6] for r in ROWS]
    for i,row in enumerate(data):
        ta.rows[i].height=P(21 if i==0 else ROWS[i-1][-1]);rte=row[0]
        for j,s in enumerate(row):
            c=ta.cell(i,j);bg=BLACK if not i else (('F9E8EB' if rte=='R1' else 'F7EEDB' if rte=='R2' else 'E5F0ED') if j==0 else ('F4F6F6' if i%2==0 else WHITE));c.fill.solid();c.fill.fore_color.rgb=rgb(bg);col=WHITE if not i else ((RED if rte=='R1' else GOLD if rte=='R2' else TEAL) if j==0 else (GRAY if s=='未披露' else INK));col=(RED if i and '≤768' in s else col)
            c.margin_left=P(5.5);c.margin_right=P(3);c.margin_top=P(0);c.margin_bottom=P(0);c.vertical_anchor=MSO_ANCHOR.MIDDLE
            fill_text(c.text_frame,[spec(s,12,(not i or j in (0,1) or i and '≤768' in s),col,14.4)],pad=(0,0,0,0),align=(PP_ALIGN.CENTER if j==0 or (i and j in (3,4) and s==ND) else PP_ALIGN.LEFT));cell_border(c,'D8DEE0' if i else BLACK)
    end=84+height
    box(sl,'Compare label / 参照不能外借',27,end+3,907,15,[spec('可复算的独立参照  /  以下是其他模型的单次作业，不是上表模型的预算',10,True,RED,13)])
    for i,(t,b,v,_) in enumerate(BASELINES):
        x=27+305*i
        box(sl,'Calibration / '+t,x,end+21,297,47,[spec(t,12,True,INK,14),spec(b,12,False,GRAY,14),spec(v,12,True,TEAL,14)],'EEF4F3',None,pad=(7,1,3,1))
    box(sl,'Accounting / 资源口径',27,end+69.5,907,23,[spec(FOOT_BUDGET,9,False,GRAY,10.6),spec(CAPACITY,9,False,GRAY,10.6)])
    detail=[f'{r[0]} · {r[1]}｜{r[2].replace(chr(10)," ")}；卡：{r[3]}，卡时：{r[4]}。{r[7]}（'+', '.join(source(t,PKG)[0] for t in r[6].split())+'）' for r in ROWS];ref=' '.join(r[6] for r in ROWS)+' '+' '.join(b[3] for b in BASELINES)
    note(sl,[DECKS[1],*detail,'另表参照：'+'；'.join(' / '.join(b[:3]) for b in BASELINES),FOOT_BUDGET,'H200 与昇腾 910B2：若假设与原端具有相同稠密 FP16 有效利用率，套用归档口径 A100 312、H200 SXM 989.5、910B2 PAK3 376 TFLOPS。128 张 A100 的等并行容量为 41 张 H200 或 107 张 910B2；不是目标平台实测，更不是卡时。'],ref+' h200 a100 atlas')

def slide_three():
    sl=frame(3);colors=[RED,TEAL,GOLD];tints=['FBF0F1','ECF4F2','F8F2E6']
    for i,v in enumerate(OWN):
        x=27+i*305;w=297;col=colors[i];bg=tints[i]
        rule(sl,'Panel background / '+v['code'],x,86,w,343,'F6F7F7');rule(sl,'Panel / 色标 '+v['code'],x,86,w,2.4,col)
        box(sl,'Route / '+v['name'],x+10,94,w-20,21,[spec(v['name'],16,True,col,19)])
        box(sl,'Path / '+v['code'],x+10,119,w-20,17,[spec(v['path'],12,True,INK,14)])
        rule(sl,'Panel / 分界 '+v['code'],x+10,142,w-20,.6,BORDER)
        for j,(tag,b) in enumerate(v['blocks']):
            y=148+j*68
            box(sl,'Plan / '+v['code']+' / '+tag,x+10,y,w-20,65,[spec(tag,12,True,col,15,2.3),spec(b,12,False,INK,15)],wrap=True,anchor=MSO_ANCHOR.TOP)
        box(sl,'Public comparison / '+v['code'],x,352,w,77,[spec('公开受控对照  /  非自研成绩',10,True,col,12.5,2),spec(v['proof'],12,False,INK,15)],bg,None,pad=(10,4,10,4),wrap=True)
    box(sl,'Plan / 资源测算标题',27,436,133,54,[spec('共同预算口径',15,True,WHITE,19),spec('内部规模待测',12,False,WHITE,15)],BLACK,None,pad=(10,2,6,2))
    box(sl,'Plan / 实测与排期',160,436,774,54,[spec(PLAN_CALL,12,False,INK,16,2),spec(PLAN_FORM,12,True,INK,16)],'EFF2F2',None,pad=(9,3,9,3))
    note(sl,[DECKS[2]]+[v['name']+'｜'+v['path']+'\n'+'\n'.join(t+'：'+txt for t,txt in v['blocks'])+'\n公开参考：'+v['proof']+' '+v['more'] for v in OWN]+[PLAN_CALL,PLAN_FORM,'自研来源：项目 ledger/six-routes.psv 的 gy1 / bj-pangu / gy2；对照、验收及预算方法是建议，不是项目进展或承诺。'], ' '.join(v['refs'] for v in OWN))

if __name__=='__main__':
    slide_one();slide_two();slide_three();out=ROOT/DECK;prs.save(out);print(out,len(prs.slides),'slides,',out.stat().st_size,'bytes')
