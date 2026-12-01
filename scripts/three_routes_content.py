"""One content model for the three-route research brief (PowerPoint and inline HTML).
Route codes group training objectives; no cross-model checkpoint inheritance is implied.
Physical PDF pages and HTML sections resolve through the project's archived evidence index.
"""
from pathlib import Path
import json


ROOT=Path(__file__).resolve().parents[1]
DECK='audio-encoder-three-routes.pptx'
TITLES=['音频编码器的三条训练路线','各路线的训练数据、卡数与卡时','港研、北京与盘古：三条自研路线怎么验证']
DECKS=['路线 1 从自监督直达语言模型转写（LLM-ASR），路线 2 在两者之间先训练识别器；路线 3 直接从有监督音频起步。',
       '表中是公开作业规模，不是最低需求。固定频谱提取无独立训练作业；未披露不等于零。',
       '项目规划，不是训练结果。港研两案比较有无独立识别塔；北京与盘古按编码器检查点交接。']
# Geometry in a shared 960-point coordinate system. The diagram occupies y=82..417 on slide 1.
# kind, centre y, x, width, heading, body, lookup for the HTML accessible text
NODES={
 'in':('input',244,27,105,'声学输入','波形 → 频谱'),
 'ssl':('shared',143,163,137,'掩码自监督（SSL）','遮帧预测，无需转写'),
 'aed':('shared',310,163,137,'R3 · 直接训练 AED','用配对或伪标音频'),
 'luise':('trunk',120,337,167,'R1 · LUISE 编码器','两轮掩码预测'),
 'q-aed':('trunk',167,337,167,'R2 · 转写 AED','承接 BEST-RQ 编码器'),
 'w':('ckpt',240,337,167,'Whisper large-v3','弱标与伪标训练的 AED'),
 'f':('ckpt',329,337,167,'FireRedASR2-AED','多域转写训练的识别塔'),
 'aut':('ckpt',398,337,167,'AuT（650M）','从零做多任务 AED'),
 'seed-bridge':('train',120,542,177,'帧拼接 + 连接器','冻语言模型，更新塔和桥'),
 'moe':('train',167,542,177,'移除 AED 解码器','接 MoE，预训后微调'),
 'afw':('train',218,542,177,'AF-Whisper','富描述 AED 重训识别塔'),
 'direct':('train',262,542,177,'直接接语言模型','不另训描述解码器'),
 'fir-bridge':('train',307,542,177,'适配器 + 语言 LoRA','转写损失回传至识别塔'),
 'ctc':('side',351,542,177,'单独训练 CTC 头','冻结 AED，以词序列对齐'),
 'align':('train',398,542,177,'多模态预训练','先对齐，再做全参数训练'),
 'seed':('end',120,756,178,'Seed-ASR','专职转写，可用上下文'),
 'q30':('end',167,756,178,'Qwen-Audio-3.0-ASR','指令转写与热词控制'),
 'af3':('end',218,756,178,'Audio Flamingo 3','接 Qwen2.5-7B 做理解'),
 'q25':('end',262,756,178,'Qwen2-Audio','并列路线：Qwen2.5-Omni'),
 'frllm':('end',307,756,178,'FireRedASR2-LLM','接 Qwen2-7B 做转写'),
 'stamp':('side',351,756,178,'词级时间戳','旁路终止，不进入 LLM'),
 'omni':('end',398,756,178,'Qwen3-Omni · Thinker','通用语音及视听理解'),
}
GRAPH_HEAD=[(27,'输入'),(163,'首个训练目标'),(337,'中间模型或编码器'),(542,'下一步怎么训练'),(756,'得到什么能力')]
# Orthogonal splitters are shared across children. Links with a dotted stroke terminate at the timestamp head.
FORKS=[('in',147,['ssl','aed']),('ssl',319,['luise','q-aed']),('aed',319,['w','f','aut']),('w',522,['afw','direct']),('f',522,['fir-bridge','ctc'])]
PAIRS=[('luise','seed-bridge'),('q-aed','moe'),('aut','align'),('seed-bridge','seed'),('moe','q30'),('afw','af3'),('direct','q25'),('fir-bridge','frllm'),('ctc','stamp'),('align','omni')]
SIDE={'ctc','stamp'}
PLAIN=[('路线 1｜SSL 直连 LLM-ASR','声学输入 → LUISE 掩码自监督 → 拼帧连接器 → Seed-ASR。冻结语言模型，转写损失更新声学塔与连接器。'),
       ('路线 2｜SSL 后先训识别器','声学输入 → BEST-RQ 自监督 → 多教师伪标转写 AED → 移除临时解码器 → Qwen-Audio-3.0-ASR。与路线 1 共用的是自监督方法类别，不是 LUISE 权重。'),
       ('路线 3｜Whisper 分支','声学输入 → Whisper large-v3 AED；可独立识别，也可取编码器。有两种通用化做法：先用富描述 AED 得到 AF-Whisper 再接 AF3，或像 Qwen2-Audio、Qwen2.5-Omni 那样分别直接接语言模型。'),
       ('路线 3｜FireRed 分支','声学输入 → FireRedASR2-AED。编码器一支接 Qwen2-7B 做专职转写，另一支冻结 AED、仅训练 CTC 头做时间戳；两支并列。'),
       ('路线 3｜AuT 分支','声学输入 → 从零训练多任务 AuT（650M）→ Qwen3-Omni Thinker。AuT 与 Whisper、FireRed 同属直接监督的 AED，不继承二者权重。')]
READOUT=[('怎么读这张图','AED＝注意力编码器—解码器。共用节点表示方法相同，不表示共享权重；虚线只生成时间戳。'),('容易混淆的版本','Qwen-Audio-3.0-ASR 先 SSL 后 AED；另一个 Qwen3-ASR 用小型 AuT，先做多模态预训再回到转写。')]
# A newline designates a deliberate line break for the slide matrix. Notes are also exposed in HTML.
# route, job, data, cards, accelerator-hours, training/scope, source pointers, explanatory detail, row height in pt
ND='未披露'
ROWS=[
 ('R1','LUISE · SSL','无标音频：中文 770 万 h；多语 1,240 万 h',ND,ND,'两套模型，不合并语料。','seed@18 seed@19','第一轮预测随机投影码，第二轮预测前轮隐藏层的聚类码。有标 CTC 仅用于选层探测，不构成单独的 AED 训练。',20),
 ('R1','Seed-ASR · 转写','配对：中文 56.2 万 h；多语 31.4 万 h',ND,ND,'上下文微调、序列优化另训；\n两段数据量与卡时均未报。','seed@5 seed@6 seed@20','SFT 中冻结文本 LLM，4 帧拼接到 6.25 Hz，更新近 2B 的声学编码器及 converter。中文后续上下文 SFT 与 MWER 的规模未给出。',32),
 ('R2','BEST-RQ → 转写 AED','无标 SSL 与多教师伪标 AED 合计数千万 h',ND,ND,'两段未拆数；不各算一次。','newq@4 newq@5','BEST-RQ 通过固定码本做遮帧预测；AED 用多教师伪标做逐词转写。论文只公布跨两段语料规模，不能假设两段等量。',20),
 ('R2','LLM 预训 → 冷却','预训约 2,000 万 h；高质量冷却约 100 万 h',ND,ND,'两段冻塔，训桥与 MoE。','newq@5','前者以多语 ASR 和交错音文为主；后者重平衡语言和方言，加入说话人归属、理解及 SpeechQA。',20),
 ('R2','SFT / GRPO','SFT 数千万 h；GRPO 样本数未披露','SFT 未披露\nRL：32 × A100','SFT 未披露\nRL：≤768','仅 RL ≤24 h；16 卡生成候选，\n另 16 卡更新策略。','newq@5 newq@6 newq@8','SFT 更新塔、桥与语言 LoRA；RL 冻结塔，候选生成与策略优化各占一半。32 × 24 = 768 A100 卡时是整个 RL 作业上界，不是全流程预算。',32),
 ('R3','Whisper large-v3','100 万 h 弱标 + 400 万 h 伪标；训 2 遍',ND,ND,'large-v2 负责生成伪标。','wh3_card wh3release','v3 保留原解码器即可独立转写；下游只取已训编码器。复用时不再把 500 万小时算为新增数据。',20),
 ('R3','AF-Whisper · 描述 AED','13,246,961 对音频与富描述 × 5 遍','512 × A100',ND,'A100 80 GB；未报墙钟。','af3final@26','NeurIPS 正式版附 A.1 为 512 张；早期 arXiv 的此段写 128 张。32 个来源，名义曝光 66,234,805 对次，并非独立录音数。用完 24 层临时描述解码器后仅保留塔。',20),
 ('R3','AF3 · 语言课程','S1/2/3：1,137 / 1,416 / 1,798 万加权对¹\nS3.5：100 万长音频对、25 万推理对','各段均为\n128 × A100',ND,'可选 S4：约 7.5 万多轮对话；\n128 张不是五段卡数之和。','af3final@7 af3final@41 af3@33 aflong afthink afchat','S1 仅训桥；S2 训塔和桥；S3 全参；S3.5 仅语言 LoRA；S4 可选，全参微调得到 AF3-Chat。前三个数是附表基础行按权重的小计，不是各阶段总量；S3.5 与 S4 列出代表数据，并非完整、去重的训练量。',33),
 ('R3','Qwen2-Audio / 2.5-Omni','2：52 万任务 h；2.5 的 S2：300B 音频\n及 100B 视听 token（两代分别训练）',ND,ND,'2 的 SFT/DPO、2.5 的 S1/S3\n均未给可拆分的数据量。','qwen2@3 qwen2@4 omni25@5 omni25@6','Qwen2-Audio 图 3：语音 37 万、环境声 1 万、音乐 14 万任务小时。2.5-Omni 用 2 秒分块做流式输入，这里只列 S2 中音频和视听两个分项。',33),
 ('R3','FireRedASR2 · 两支','AED 约 20 万 h；LLM 复用同批转写；\n时间戳 CTC 头的数据量未单列。',ND,ND,'塔、桥、语言 LoRA 做转写；\nCTC 分支冻塔，不是前置步骤。','fire2@4 fire2@5 firecfg','AED 和 LLM 不是 40 万小时独立录音。时间戳只用事后新增的线性 CTC 头，不是 CTC+AED 共享梯度联合训练。',33),
 ('R3','Qwen3-Omni · AuT','AuT：2,000 万 h；整机 S2：约 2T token，\n其中音频约 0.77T token。',ND,ND,'AuT 监督：80% 中英伪标、\n10% 他语 ASR、10% 音频理解。','qwen#S2.SS2 qwen#S3','AuT 从零训练。整机 S1 对齐、S3 长上下文与后训的数据量没有逐段拆出；2T 为混合 token，不是音频小时。音频输出端的训练另计。',33)
]
BASELINES=[('SSL｜wav2vec 2.0 BASE','960 h；64 × V100 × 38.4 h','≈2,458 V100 卡时','wav2vec@4'),('SSL 接 LLM｜日语 HuBERT + GPT','1.9 万 h；4 × A100 × 56 h','≈224 A100 卡时','integrate@5'),('监督 AED｜OWSM v3.1 medium','18 万 h；64 × A100','≈24,600 A100 卡时（作者估）','owsm@2')]
FOOT_BUDGET='¹ AF3 的前三个值是基础数据行的加权小计，不是完整总量。卡时＝原卡数 × 墙钟小时；音频 h、样本对、token 不相加。'
CAPACITY='等并行容量示例：128 张 A100 ≈ 41 张 H200 SXM 或 107 张昇腾 910B2（PAK3）；按稠密 FP16、相同有效利用率向上取整，非实测卡时。'
OWN=[
 dict(id='gy1',code='H1',tag='复用识别塔',name='港研 1｜扩展通用理解',path='FireRedASR2-AED → 通用音频 LLM',blocks=[
 ('起点与新增数据','复用识别塔；上游约 20 万 h 转写单列。\n新增三类音频：语音、环境声、音乐；\n分别采集描述和需要听音才能答对的问题。'),
 ('先跑哪两组','固定语言主干、下游数据和解冻安排。\nA：识别塔直接接入语言模型；\nB：先做富描述 AED，再接同一主干。'),
 ('如何决定是否扩训','分别看方言字错率和声音、音乐问答准确率。\n对同一道题互换音轨或静音后再问；\n若仍能答对，排查文本是否泄露答案。')],proof='AF3 表 4｜10% 下游数据，单塔 / 双塔：\nMMAU 声音：66.7% / 63.7%；\nMMAU 音乐：65.9% / 68.3%。',refs='fire2@4 af3final@10 qwen2@4',more='B 是待验证方案，不表示港研沿用 AF-Whisper 权重。比较时分别记录二次造塔增量成本，防止只比较下游卡时。'),
 dict(id='bj-pangu',code='B/P',tag='掩码底座交接',name='北京·盘古｜专职转写',path='声学 → 北京·盘古 SSL → 北京 LLM-ASR',blocks=[
 ('分工与交付','北京·盘古：用无标录音做掩码预测，\n交付编码器权重、层位和帧率。\n北京：用配对转写接桥，主线不经 AED。'),
 ('先跑哪两组','固定初始塔、语言主干与转写语料。\nA：冻结语言模型，更新塔与桥；\nB：先训转写 AED 再接桥，另测独立 AED。'),
 ('如何决定是否扩训','按方言、混说、噪声分报字错率；\n单列热词召回率、静音段误写率，\n再与增加 AED 所耗卡时一起比较。')],proof='SLAM 表 4｜HuBERT Large 先做转写微调。\n同一线性桥，LS-960 微调前后对比：\ntest-other 词错率由 8.74% 降至 4.53%。',refs='seed@5 seed@18 newq@4 slam@6',more='路线 1 的 Seed-ASR 是直接对标；路线 2 的 AED 只用于对照。SLAM 数字来自双冻结、同一线性桥的英语受控实验，不是北京模型的指标。'),
 dict(id='gy2',code='H2',tag='无独立识别塔',name='港研 2｜验证 RedAE 前端',path='RedAE 连续表征 → 通用音频 LLM',blocks=[
 ('起点与新增数据','RedAE 把音频压成连续表征，直连主干；\n不再外挂深层 ASR/SSL 识别塔。\n前端预训练与主干联训分开计费。'),
 ('先跑哪两组','与港研 1 对齐主干、训练数据和帧率，\n比较有塔与 RedAE；另测浅频谱直投，\n单列使用教师蒸馏的实验。'),
 ('如何决定是否扩训','分桶比较噪声转写、声音事件及音乐细节；\n用同一批长录音测有效吞吐和峰值显存，\n同时记录首字延迟。')],proof='Mel-LLM 表 II｜OpenASR 平均词错率：\n预训练塔 5.61%，随机塔 6.97%；\n无塔 7.12%（三组均沿用语音 LoRA）。',refs='melv qvae@14',more='Encoder-Free 在这里特指无独立深层 ASR/SSL 识别塔，不等于没有声学前端。Qwen-Audio-VAE 是前端的独立公开参照，并非 RedAE 权重或预算。')]
PLAN_CALL='三案的内部语料、卡数和卡时均待实测。相同精度和长度分桶下，预热后采 ≥200 个稳定步；教师打标、前端预训练分账。'
PLAN_FORM='若每卡每墙钟小时处理 q 小时有效音频，N 卡完成 W 小时训练曝光：墙钟 T = W/(Nq)，卡时 = N × T。'

def source(ref,pkg):
    token,_,anchor=ref.partition('#');key,_,page=token.partition('@');item=pkg['sources'][key];url=item['url']
    if page: assert 0<int(page)<=item['pages'];url+='#page='+page
    elif anchor:url+='#'+anchor
    return item['id']+('·p'+page if page else ('·§'+anchor.replace('SS','').replace('S','') if anchor else '')),url,item['title']

def check(pkg):
    res=pkg['resources'];a=pkg['af_tables'];assert a['caption_published']==13246961 and a['caption_published']*5==66234805
    assert [round(x/10000) for x in a['core_weighted_subtotals'][:3]]==[1137,1416,1798]
    assert res['qrl']['card_hours']==768 and res['qrl']['status']=='upper'
    assert (res['af512']['count'],res['af128']['count'])==(512,128) and all(res[k]['card_hours'] is None for k in ['af128','af512'])
    assert [round(res[k]['card_hours']) for k in ['w2base','jp-run','owsmm']]==[2458,224,24600]
    assert [v['id'] for v in OWN]==[r['id'] for r in pkg['six_stage']['routes'] if r['group']=='自研路线']
    for r in ROWS:
        for t in r[6].split():source(t,pkg)
    for v in OWN:
        for t in v['refs'].split():source(t,pkg)
