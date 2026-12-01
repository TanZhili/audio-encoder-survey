import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN
from pptx.dml.color import RGBColor

C_RED = RGBColor(199, 0, 10)
C_BLACK = RGBColor(29, 29, 26)
C_GRAY = RGBColor(102, 102, 102)
C_ORANGE = RGBColor(244, 161, 0)
C_WHITE = RGBColor(255, 255, 255)

prs = Presentation('huawei_template_official.pptx')

layout_map = {}
for slide in prs.slides:
    layout_name = slide.slide_layout.name
    if layout_name not in layout_map:
        layout_map[layout_name] = slide.slide_layout

while len(prs.slides) > 0:
    rId = prs.slides._sldIdLst[0].rId
    prs.part.drop_rel(rId)
    del prs.slides._sldIdLst[0]

LAYOUT_TITLE = layout_map.get("探索")
LAYOUT_TEXT = layout_map.get("1_Chinese text page")
LAYOUT_END = layout_map.get("End page")

def add_text_box(slide, left, top, width, height, text, font_size=12, bold=False, color=C_BLACK, align=PP_ALIGN.LEFT):
    if top + height > 5.625:
        height = 5.625 - top - 0.1
    txBox = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = txBox.text_frame
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_right = 0
    
    p = tf.paragraphs[0]
    p.text = text
    p.font.name = "Microsoft YaHei"
    p.font.size = Pt(font_size)
    p.font.bold = bold
    p.font.color.rgb = color
    p.alignment = align
    p.line_spacing = 1.15
    return txBox

# Page 1: Cover
slide1 = prs.slides.add_slide(LAYOUT_TITLE)
title = slide1.placeholders[0]
title.text = "音频编码器与通用大模型训练路线"
title.text_frame.paragraphs[0].font.name = "Microsoft YaHei"
title.text_frame.paragraphs[0].font.bold = True
title.text_frame.paragraphs[0].font.size = Pt(28)
title.text_frame.paragraphs[0].font.color.rgb = C_RED

subtitle = slide1.placeholders[10]
subtitle.text = "六阶段技术演进与自研路径规划
2026年12月"
subtitle.text_frame.paragraphs[0].font.name = "Microsoft YaHei"
subtitle.text_frame.paragraphs[0].font.size = Pt(16)

# Page 2: 六阶段路线总结 (Left to Right)
slide2 = prs.slides.add_slide(LAYOUT_TEXT)
slide2.placeholders[1].text = "一、六阶段能力演进：数据与算力总结"
slide2.placeholders[1].text_frame.paragraphs[0].font.name = "Microsoft YaHei"
slide2.placeholders[1].text_frame.paragraphs[0].font.bold = True
for sp in slide2.shapes:
    if sp.is_placeholder and sp.placeholder_format.idx == 10:
        sp.element.getparent().remove(sp.element)
        break

# Dual column layout
add_text_box(slide2, 0.4, 1.1, 4.5, 0.3, "【①声学表征 → ②掩码SSL】", 12, True, C_RED)
add_text_box(slide2, 0.4, 1.45, 4.5, 1.2, "• 目标：提取连续波形或离散簇
• 数据：无需标注（如WavLM 9.4万h，Dasheng 27.2万h）
• 算力：基线约 2,000–15,000 V100卡时", 12, False, C_BLACK)

add_text_box(slide2, 0.4, 2.7, 4.5, 0.3, "【③监督识别(AED/CTC)】", 12, True, C_RED)
add_text_box(slide2, 0.4, 3.05, 4.5, 1.2, "• 目标：配对转写，打通声文对齐
• 数据：几十万至千万级有标（Whisper-v3 500万h）
• 算力：如 OWSM(18万h) 约 24,600 A100卡时", 12, False, C_BLACK)

add_text_box(slide2, 5.0, 1.1, 4.5, 0.3, "【④LLM转写 → ⑤通用理解】", 12, True, C_RED)
add_text_box(slide2, 5.0, 1.45, 4.5, 1.2, "• 目标：接入语言主干，增加事件/音乐/多轮问答
• 数据：混合指令集（如 AF3 1325万对，Qwen2 52万h）
• 算力：轻量桥接16卡时，全参预训 2–3 万 A100卡时", 12, False, C_BLACK)

add_text_box(slide2, 5.0, 2.7, 4.5, 0.3, "【⑥空间音频】", 12, True, C_RED)
add_text_box(slide2, 5.0, 3.05, 4.5, 1.2, "• 目标：双耳/多声道几何定位与空间QA
• 数据：合成场景（1.3万h）与衍生QA
• 算力：算力消耗较小，核心在多路同步融合", 12, False, C_BLACK)

add_text_box(slide2, 0.4, 4.5, 9.1, 0.3, "【核心结论】 从左至右非严格递进，算力消耗两头小、中间大（预训练基座与大规模多模态联调），需警惕数据单位（时、对、token）不可混算。", 12, True, C_ORANGE)

# Page 3: 自研路径规划
slide3 = prs.slides.add_slide(LAYOUT_TEXT)
slide3.placeholders[1].text = "二、自研演进路径规划"
slide3.placeholders[1].text_frame.paragraphs[0].font.name = "Microsoft YaHei"
slide3.placeholders[1].text_frame.paragraphs[0].font.bold = True
for sp in slide3.shapes:
    if sp.is_placeholder and sp.placeholder_format.idx == 10:
        sp.element.getparent().remove(sp.element)
        break

add_text_box(slide3, 0.4, 1.1, 2.8, 0.3, "【港研1：平滑扩能】", 12, True, C_RED)
add_text_box(slide3, 0.4, 1.45, 2.8, 2.5, "• 起点：复用FireRed ASR2
• 路径：③监督识别 → ⑤通用LLM
• 方案：继承20万h已训编码器，通过适配桥接入目标LLM
• 优势：免去重造塔成本，聚焦下游事件与音乐任务扩展", 12, False, C_BLACK)

add_text_box(slide3, 3.4, 1.1, 2.8, 0.3, "【北京：稳扎稳打】", 12, True, C_RED)
add_text_box(slide3, 3.4, 1.45, 2.8, 2.5, "• 起点：波形或声学表征
• 路径：① → ②SSL(盘古) → ④LLM ASR(北京)
• 方案：先自研大规模无标掩码自监督底座，再冻结LLM直连转写
• 优势：底座自主可控，定制化方言与领域优化潜力高", 12, False, C_BLACK)

add_text_box(slide3, 6.4, 1.1, 2.8, 0.3, "【港研2：去深塔探索】", 12, True, C_RED)
add_text_box(slide3, 6.4, 1.45, 2.8, 2.5, "• 起点：自研RedAE表征
• 路径：①连续表征 → ⑤通用LLM
• 方案：Encoder-free设计，语言主干直接消费连续声学潜变量
• 优势：突破离散表征上限，简化架构，极大地降低延迟", 12, False, C_BLACK)

# Page 4: End
slide4 = prs.slides.add_slide(LAYOUT_END)
for shape in slide4.shapes:
    if hasattr(shape, "text") and "Thank you" in shape.text:
        shape.text = "Q & A
Thank you!"
        shape.text_frame.paragraphs[0].font.size = Pt(36)
        shape.text_frame.paragraphs[0].font.color.rgb = C_RED
        shape.text_frame.paragraphs[0].font.name = "Microsoft YaHei"
        shape.text_frame.paragraphs[0].font.bold = True

prs.save('audio_encoder_roadmap.pptx')
