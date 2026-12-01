# 视觉与音频 encoder-free：哪些业界模型去掉了独立编码器？

核验截至 **2026-11-26**。**新增的业界模型清单和视觉对照在第 6 节**；第 1–5 节保留语音识别、翻译、说话人归属、声音理解和音频描述的证据。这里的 encoder-free 指推理时没有独立的深层模态编码器，不指整个网络不做编码。数字来自原作者或明确标注的独立评测，不是本次重跑所得。

**视觉看 Adept Fuyu-8B、字节 Seed SAIL、Meta AI Tuna-2、商汤 SenseNova-U 和 NVIDIA PixelUMM；语音看 IBM DOTA、NTT 的 decoder-only Conformer。** Gemma 4 12B Unified 和第一代 Inkling-Small 是视觉、音频两端都去掉独立编码器的例子；微软 MAI-Base-2 的公开声明只覆盖视觉。要评估去塔的效果，看同主干或同预算的实验，而不是厂商榜单：视觉可读 SAIL、Tuna-2 和纽约大学／Meta FAIR 的对照；音频可读微软 Mel-LLM、MSP 和 NTT。

## 1　先区分四种不同的证据

- **架构披露**回答“输入怎么进去”。本材料将 encoder-free 定义为：推理时，输入不先经一个独立的深层音频网络，而由共享主干完成上下文建模。波形切帧、固定 Mel 滤波与量化、浅卷积下采样、可学习的投影都要说明，但不自动构成一个深编码器。反过来，从零训练的独立声学塔仍然是编码器。
- **整机横评**回答“买来或下载后，哪个模型在某个任务上更好”。同一家族、同一个数据集，甚至同一条提示词，都不意味着训练时只改变了编码器。
- **受控前端对照**尽量固定语言主干、训练音频和目标，替换有／无深编码器的前端；还要区分随机初始化的编码器与已经学过大量语音的编码器。只有这种实验较接近“去塔本身值不值”。
- **冻结表征评测**把主干前几层当特征提取器，训练下游头。它回答“声音信息学到了哪里”，不是整机转写成绩，也不是重新训练一台带编码器的同款模型。

## 2　点名模型与容易混淆的版本

| 模型 | 音频输入路径 | 有无编码器的公开对比？ |
|---|---|---|
| **Microsoft MAI-Base-2**（10 月 15 日预训练披露） | [微软原文，Scaling Data](https://microsoft.ai/news/frontier-pre-training-at-microsoft-ai/) 写的是用 **encoder-free VLM** 原生预训练视觉，举例为图文对、交错图文和读乐谱。读乐谱是读图，不是听音乐。 | **不列为音频案例。** 原文没有音频前端、ASR 或听觉 A/B；其 4.2–12.3× 是在文本留出集上匹配 BPB 的预训练 FLOPs 估算，不是去掉音频编码器的收益。另有 [MAI-Transcribe-2](https://microsoft.ai/models/mai-transcribe-2/)，但那是另一款模型。 |
| **Google Gemma 4 12B Unified**（6 月 3 日发布） | 16 kHz 原始波形 → 每 40 ms 一块、640 个采样点 → 线性投影到 3,840 维 → 48 层共享解码器；25 个音频位置/秒，输出文本。E2B/E4B 则使用 **305M USM 系 Conformer**，输入是 Mel 特征。 | **有同家族横评；未见同 12B 主干的有塔／无塔训练消融。** 26B-A4B、31B 不支持音频输入，不是音频零分。见[技术报告 §2.2–2.3](https://arxiv.org/html/2607.02770v2#S2.SS2)与[12B-IT 模型卡](https://huggingface.co/google/gemma-4-12B-it)。 |
| **Thinking Machines Lab Inkling-Small**（7 月 30 日正式版） | 16 kHz 波形 → **80 通道 dMel**，每通道 16 档强度 → 轻量嵌入 → 42 层 MoE 解码器；276B 总量、12B 激活。100 ms 分析窗，50 ms 帧移，即 20 个音频位置/秒。不是 Gemma 式原始波形直投，也不是 Whisper 或神经 codec 预编码；发布权重输出文本。 | **有跨模型横评；未见同一 Inkling-Small 添／删音频塔的受控实验。** [正式发布表](https://thinkingmachines.ai/news/inkling-small/#multimodality)；[音频配置](https://huggingface.co/thinkingmachines/Inkling-Small/raw/main/config.json)；[窗长、帧移](https://huggingface.co/thinkingmachines/Inkling-Small/raw/main/processor_config.json)。 |
| **同系列的其他系统** | [Thinking Machines 交互原型](https://thinkingmachines.ai/blog/interaction-models/) 以 dMel 输入、flow head 生成语音，采用 200 ms 输入/输出微轮次。第一代大版 [Inkling](https://thinkingmachines.ai/news/introducing-inkling/) 也使用 dMel；[Inkling 2 Small](https://thinkingmachines.ai/news/inkling-2-small/) 明确说不支持音频，[2 Mini 模型卡](https://huggingface.co/thinkingmachines/Inkling-2-Mini/raw/main/README.md)只列文本和图像输入。 | **不要跨版本借分。** 全双工原型的输出能力不属于开源 Small，200 ms 切块也不是实测端到端延迟。初版 Small Preview 和正式版的成绩不同；大版与 Small 均无独立音频塔，两者互比不是有／无对照。 |

### Google：同一语言也能看到胜负互换

下表优先采用[Gemma 4 技术报告 v2，表 7](https://arxiv.org/html/2607.02770v2#S4.T7)和[表 8](https://arxiv.org/html/2607.02770v2#S5.T8)中**同语种、同任务**的列。错误率统一写为百分数；日语按原表为字符错误率（CER），不是词错误率（WER）。

| 任务 | 12B，无塔 | E4B，有塔 | E2B，有塔 |
|---|---:|---:|---:|
| FLEURS 英语转写，WER ↓ | 6.3% | 6.5% | 8.0% |
| FLEURS 日语转写，CER ↓ | 8.0% | 7.8% | 10.7% |
| CoVoST 日→英，CorpusBLEU ↑ | 26.4 | 25.5 | 21.4 |
| CoVoST 德→英，CorpusBLEU ↑ | 41.9 | 42.0 | 39.2 |

[模型卡](https://huggingface.co/google/gemma-4-12B-it)另列 12B / E4B / E2B 的 FLEURS 为 **0.069* / 0.08 / 0.09**、CoVoST 为 **38.5* / 35.54 / 33.47**；星号仅标在 12B 上，注明**排除中文**。不要把这组均分当作同语言集合下的受控收益，也不要把它和技术报告的分项重新拼成平均。

换到更难的转写，结果会变。[James Ding 独立实测](https://twango.dev/writing/gemma4-asr-benchmark)以同一 text-first 提示词在 vLLM 上跑三个版本：GigaSpeech 的 WER 为 **23.91% / 11.11% / 11.81%**（12B / E4B / E2B）；LibriSpeech test-clean 为 **3.85% / 3.05% / 3.70%**。这是第三方针对发布模型的评测，不是 Google 消融。报告提到 12B 的拒答及非转写输出会抬高 WER；不能把差值全部归因于声学表征。

### Inkling-Small：语音指令和综合听觉不是同一任务

[正式版发布表](https://thinkingmachines.ai/news/inkling-small/#multimodality)，Inkling-Small 的 reasoning effort 为 0.99。以下是**同张表**的分数，不拼其他榜单；三列均为百分数，越高越好。

| 模型及输入前端 | Audio MC | MMAU | VoiceBench |
|---|---:|---:|---:|
| Inkling-Small，dMel、无深塔 | **54.9** | 77.0 | **90.1** |
| 阿里 [Qwen3-Omni](https://arxiv.org/html/2509.17765)，AuT 音频编码器 | 24.3 | **77.5** | 88.8 |
| 小米 [MiMo-V2.5](https://huggingface.co/XiaomiMiMo/MiMo-V2.5)，261M 音频 Transformer | 30.4 | 73.6 | 86.4 |
| NVIDIA [Nemotron-3 Nano-Omni](https://huggingface.co/nvidia/Nemotron-3-Nano-Omni-30B-A3B-Reasoning-BF16)，Parakeet 语音编码器 | 23.2 | 76.7 | 89.4 |

与 Qwen3-Omni 相比，Small 在 Audio MC 上较高，在 MMAU 上略低。这是**系统能力**对比，主干、训练数据、计算预算均不相同。发布方还注明：Audio MC 的其他模型由团队内部评测；VoiceBench 依赖格式匹配，加入了要求按格式回答的系统提示。[7 月 15 日预览表](https://thinkingmachines.ai/news/introducing-inkling/#inkling-small)中的 Small 为 **49.6 / 77.5 / 90.0**，不是上面正式版的成绩。

## 3　真正替换了音频前端的实验

### 微软 Mel-LLM：同样说“有编码器”，参照物不同，结论就不同

[论文 v4，表 I–IV](https://arxiv.org/html/2606.10231v4#S4.T1)。Phi-4-MM 主干和语音 LoRA 框架；约 **6.4 万小时公开英文语音**，OpenASR 八个测试集。无塔并非零参数：主配置保留 8× 卷积下采样和两层投影，各 12.6M，共 **25.2M**；进入主干的帧率为 12.5 Hz。

| 系统（表 II，相同公开训练集） | OpenASR 平均 WER ↓ |
|---|---:|
| 保留预训练语音编码器，预训练 LoRA，继续微调 | **5.61%** |
| 保留语音编码器但随机初始化，预训练 LoRA | **6.97%** |
| 去掉深编码器，保留预训练 LoRA（Mel-LLM） | **7.12%** |
| 去掉深编码器，LoRA 也随机初始化 | **7.44%** |

所以，同样是 7.12%，相对**随机塔**只差 **0.15 个 WER 百分点**，相对**预训练塔**却差 **1.51 个百分点**。表 IV 的 **1.57× 是相对 12.5 Hz 编码器基线的训练速度**，不是推理实时率或首字延迟。表 III 的另一组内部测试里，有塔基准为 12.52%；无塔用有限数据是 13.93%，扩至约 10× 内部训练数据后为 12.99%。差距缩小，但后一项不是等数据／等算力比较。

**非语音声音也要单测。** [表 VI](https://arxiv.org/html/2606.10231v4#S5.T6)按 `Phi-4-MM / Mel-LLM（无额外 ASR 初始化）` 排列：环境声 ESC-50 准确率 **35.95% / 67.85%**，音乐类型 GTZAN **40.54% / 46.85%**，而知识型 MMLU-speech **53.12% / 41.30%**。这里是不同训练配方的检查点，不能把全部差异归于去塔。

### 微软 MSP：同数据下，“听出谁在说”可以不靠深塔

[Teaching LLMs to Hear Who Spoke What，表 1](https://arxiv.org/html/2610.01695v1#S3.T1)。两边基于 Phi-4-MM，同样使用说话人等元数据监督（MSP）；取作者 **Controlled comparison** 段内双方带 MSP 的基础行，不给无塔一方额外叠加 mask、100 万小时 ASR 或 Emilia 数据。区别是随机初始化的深语音编码器 vs 80 维 log-Mel、轻量卷积与投影。

| 测试集与指标（%，越低越好） | 随机深塔 + MSP | 无深塔 + MSP |
|---|---:|---:|
| AMI：WDER / cpWER | 5.79 / 21.79 | **5.38 / 21.27** |
| CH109：WDER / cpWER | 2.85 / 19.86 | **2.77 / 19.08** |

WDER 衡量词归错说话人的比例；cpWER 对说话人进行最优排列后计算拼接词错率，同时受转写和归属影响。两套测试的两项指标都偏向无塔；但对已预训练的 JEDIS-LLM，作者复现的 CH109 cpWER 是 **16.73%**，反而更低；它还使用额外的说话人损失。这不能推出“无塔胜过预训练语音编码器”。

### 两个有用的补充：换 tokenizer，与推理时去掉老师

- **Apple RichASR / dMel** 是 Inkling 输入表征的研究前身。[表 7](https://arxiv.org/html/2407.15835v3#S3.T7)：同为 258M 的 RichASR、同用 LibriSpeech 960 h，`test-clean / test-other` WER：无学习型 tokenizer 的 dMel **4.2±0.2% / 10.4±0.1%**；HuBERT+KM **5.8±0.1% / 13.8±0.1%**；SpeechTokenizer **6.9±0.4% / 17.5±0.5%**。这是**输入表示**对照，改变了量化和编码方式；不是在 Inkling 上移除模块的结果。[附表 12](https://arxiv.org/html/2407.15835v3#A6.T12)也显示，在相同 dMel-25ms 下，dev-other 上 Seq2Seq 为 6.2% WER、LM-style 为 9.5%。
- **Essex 大学 CARD** 属于**训练用塔、部署无塔**，不是工业基础模型。[表 II](https://arxiv.org/html/2607.04619v2#S4.T2)：AudioCaps / Clotho 的 CIDEr-D（论文的百分制，越高越好），保留 CLAP 的 SLAM-AAC + LoRA 为 **66.4 / 39.0**；去塔且无蒸馏为 **43.2 / 22.3**；训练时跨组件蒸馏、部署去塔的 CARD 为 **55.4 / 27.5**。蒸馏挽回部分声音描述质量，但未追平保留塔的基线。

## 4　Gemma 和 Inkling 本身：独立研究有没有直接和语音编码器比？

**有，但比的是冻结表征。** [Harwath 等，§3.3、表 1](https://arxiv.org/html/2610.24239v1#S3.T1)将两款模型前 12 层的输出加权，按 SUPERB 协议用下游头评测，和专用自监督语音编码器的已报告成绩比较。并没有训练一个“Gemma + HuBERT”或“Inkling + HuBERT”版本。

| 冻结表征来源 | 情绪识别准确率 ↑ | 音素识别 PER ↓ | 语音识别 WER ↓ |
|---|---:|---:|---:|
| Gemma 4 12B 前 12 层 | 66.79% | 11.11% | 9.57% |
| Inkling-Small 前 12 层 | **69.61%** | 15.44% | 19.12% |
| HuBERT Base | 64.92% | **5.41%** | **6.42%** |

句级情绪可比，逐帧的音素／转写则是专用编码器更好。无独立塔，不代表共享网络不做编码。[另一篇 TIMIT 逐层探测](https://arxiv.org/html/2611.20954v1)也在 Gemma 的前中层读出了音素与说话人信息；后者只研究同一模型的不同层，不能当作有塔／无塔对照。

## 5　如何用于选型

**要高精度转写**，保留一个预训练深塔基线，不要用随机塔作唯一参照。**要识别谁在讲话或环境中发生了什么**，值得测 dMel 或轻量 log-Mel 前端，但把说话人、声音事件、音乐、语音指令分别打分。**要在端侧流式交互**，不能用训练快了多少或每帧多长代替延迟测量。

可复现的最小对照是：同一主干、训练清单、元数据目标和解码提示；固定音频位置/秒，分别训练“预训练塔”“同结构随机塔”“浅前端无塔”。另报包含编码器预训练在内的总算力、部署峰值显存、首字延迟及持续吞吐；若用于 240 ms 打断决策，再按同一误停率比较漏停率和停声延迟。**这是一项实验建议，不是上述发布模型已报告的结果。**

## 6　业界模型清单：从图片、视频到语音

判断方法很具体：**沿推理路径，看像素或声音进入共享主干前，最后经过了什么。** 线性投影、卷积下采样可以保留；共享主干内部也可以有视觉或语音专用参数。这和先把输入送进一个独立的 ViT、Whisper、USM 或学习型 codec，再把结果交给主干，是两种架构。本节区分公开模型、研究原型与单模态前身，不把某个版本的结论推广到整条产品线。

### 6.1　视觉：有些直接投影像素，有些把专用计算移进主干

| 机构与模型 | 推理时怎样看图或视频 | 哪种证据最有用 |
|---|---|---|
| **Adept · Fuyu-8B**（2023，图文理解） | 把 30×30 的 RGB 图块线性投影到解码器第一层；图块按行排列，用换行标记区分。没有独立图像编码器。 | [官方模型卡](https://huggingface.co/adept/fuyu-8b)、[patch 配置](https://huggingface.co/adept/fuyu-8b/raw/main/config.json)。最简单的架构参照；卡中与 LLaVA、Qwen-VL 的成绩是整机横评。 |
| **字节跳动 Seed · SAIL**（2025，图文理解） | 图块只做线性投影，和文本进入同一 Transformer；同幅图内部可双向注意，文本保持因果注意。 | [架构 §3.1](https://arxiv.org/html/2504.10462v1#S3.SS1)。作者用相同语言模型架构和初始化、相同输入 token 数，用有 SigLIP 的模块化模型作对照；见下文数据规模实验。不能据此推断豆包线上模型的结构。 |
| **Meta AI 等 · Tuna-2**（2026，图像理解、生成与编辑） | 16×16 像素块经轻量嵌入送入主干。没有独立视觉表征编码器，也不依赖图像 VAE；同论文的 **Tuna-R** 已去掉 VAE，却仍保留 SigLIP 2。 | [作者项目](https://tuna-ai.org/tuna-2/)、[论文 §2.1](https://arxiv.org/html/2604.24763v2#S2.SS1)。Tuna-R 是可直接对照的有塔版本，不能把原始 Tuna、Tuna-R、Tuna-2 混成一个模型。 |
| **商汤等 · NEO → SenseNova-U1 / U1.5 / U1.6**（图文理解、生成与编辑） | [NEO](https://arxiv.org/html/2510.14979v2#S3.SS1) 用两层卷积把像素变成图块，早期主干层同时服务视觉和文本。[U1](https://arxiv.org/html/2605.12500) 将这一思路扩展到生成；[U1.5](https://arxiv.org/html/2609.11929v1#S3.F3) 每 32×32 像素对应一个位置，去掉外部视觉编码器和 VAE，但输出端仍有轻量空间解码头。 | **U1.6-8B-MoT 于 2026-11-24 发布**。[正式版本记录](https://github.com/OpenSenseNova/SenseNova-U1)、[模型卡](https://huggingface.co/sensenova/SenseNova-U1.6-8B-MoT)和[输入模块代码](https://raw.githubusercontent.com/OpenSenseNova/SenseNova-U1/main/src/sensenova_u1/models/neo_unify/modeling_neo_vit.py)相互印证：类名虽叫 `NEOVisionModel`，实际前向走两层卷积嵌入，不是深层 ViT。U1.6 对 U1.5 的美学／自纠错比较不是去塔消融。 |
| **NVIDIA 与滑铁卢大学 · PixelUMM**（2026，图像和视频） | 图片按空间切块；视频模式可把连续 4 帧切成 **4×16×16** 的时空块，每块经单层线性投影进入共享注意力主干。没有独立视觉编码器或 VAE，可做理解和生成。 | [官方项目](https://nv-tlabs.github.io/PixelUMM/)、[论文](https://arxiv.org/html/2609.38597v1)。它把去塔扩展到时间维；同检查点的稠密／稀疏取帧对比测的是视频接口，不是有塔／无塔。 |
| **北京智源等 · EVE / EVEv2；OpenGVLab · Mono-InternVL / 1.5** | [EVE](https://arxiv.org/html/2406.11832v2) 的轻量图块模块包含卷积、池化和注意力；其对齐训练使用视觉教师，但部署不串联教师。[EVEv2](https://arxiv.org/html/2502.06788v2) 在统一主干里区分部分模态参数。[Mono-InternVL-1.5](https://arxiv.org/html/2507.12566v1) 则用轻量 patch 嵌入，并在主干中设置视觉专家。 | 两类容易漏掉的做法：**训练借用教师、推理无外塔**；**推理无外塔、主干有视觉专用容量**。不能把 Mono 系列结论套到所有 InternVL 型号。 |

此前材料中的两个双模态例子也可对照阅读：[Gemma 4 12B](https://arxiv.org/html/2607.02770v2#S2.SS3) 视觉端用 48×48 像素块、音频端用 40 ms 波形块；[第一代 Inkling-Small](https://thinkingmachines.ai/news/inkling-small/#multimodality) 视觉端用 40×40 图块和四层层级 MLP、音频端用 dMel。**不能按品牌打标签**：[Inkling 2 Small](https://thinkingmachines.ai/news/inkling-2-small/) 反而使用 **292M 视觉编码器**，并且不支持音频。

### 6.2　三个视觉对照：去塔不是固定收益

- **相同语言主干，改变训练数据规模。** [SAIL 图 1／附表 9](https://arxiv.org/html/2504.10462v1#S5.T9) 的归一化综合分（越高越好）：用 32M 图文对时，**无塔 51.93 / 有塔 61.41**；用 512M 时为 **60.51 / 61.86**。差距从 **9.48** 缩至 **1.35** 分，但无塔并未反超。两边共享语言初始化和图文输入长度；有塔方的 SigLIP 已接受过额外预训练，并非全生命周期等算力。
- **同一 Qwen2.5-7B-Instruct，换视觉前端。** [Tuna-2 表 1](https://arxiv.org/html/2604.24763v2#S3.T1)、[表 2](https://arxiv.org/html/2604.24763v2#S3.T2)：按 **Tuna-2 无塔 / Tuna-R 有塔**，CountBench（计数）为 **81.7 / 77.8**，OCRBench 为 **79.7 / 78.3**，但 MMMU 为 **50.7 / 51.1**，GenEval 生成为 **0.87 / 0.88**。几项细粒度理解受益，生成近似持平；Tuna-R 另用预训练的 SigLIP 2，并多做 3k 步连接层对齐，不能说总算力完全相同。
- **同数据来源，把视觉预训练也算进总预算。** [纽约大学与 Meta FAIR，表 26](https://arxiv.org/html/2611.17334v1#A5.T26)：1.7B 主干、约 1.30×10²² FLOPs 时，平均 VQA 为 **纯无塔 44.8%、从头训练的独立塔 48.9%、把视觉专用模块放进主干早层 49.2%**。这说明“是否需要独立前端”和“是否值得分配视觉专用参数”是两个问题，也解释了为什么前两组局部结果不应推广成通则。

### 6.3　音频：另外两家做过无独立语音塔的识别模型

| 机构与模型 | 输入、用途 | 有没有可解释的对比？ |
|---|---|---|
| **IBM Research · DOTA**（2024，英语 ASR） | 80 维 log-Mel；按型号堆叠 4、8 或 12 帧，线性投影后与文本放进单一解码器。没有独立深声学塔。 | [表 2](https://arxiv.org/html/2402.00235v1#S2.T2)：634M、8 帧、双向语音前缀版在 LibriSpeech test-clean / test-other 的 WER 为 **1.7% / 4.6%**；Whisper large-v3 为 **1.8% / 3.6%**。这是不同系统、不同训练语料的横评；论文内部的单向／双向比较测的是注意力掩码。 |
| **NTT · Decoder-only Conformer + modality-aware MoE**（2026，ASR） | 4× 卷积下采样和线性投影，不用外部语音塔或预训练 LLM；同一 Conformer 主干处理声学与文本位置，分配不同的前馈专家。 | [表 1](https://arxiv.org/html/2602.12546v1#S3.T1)：LibriSpeech test-clean / test-other，传统有塔 AED 为 **3.2% / 6.0%**；普通无塔 Conformer 为 **3.4% / 6.4%**；无塔加模态专家后为 **2.8% / 5.6%**。前者 139M、后两者 113M **激活参数**。同论文、同任务且有中间行；改善不能只归因于取消编码器。 |

两者是**语音识别系统**，不能因为没有独立语音塔，就当作已经验证过环境声问答、音乐理解或全双工对话的通用音频大模型。

### 6.4　历史前身与排除项

- **定义更宽时才并列的视觉前身。** [Kakao 的 ViLT](https://arxiv.org/html/2102.03334)（2021）让线性投影的图块和文字进入共享 Transformer，无独立重型图像提取器，但它本身是多模态**编码**模型，并非 decoder-only LLM。[DeepMind Gato](https://arxiv.org/pdf/2205.06175)（2022）把每个 16×16 图块送进单个 ResNet 块再交给通用序列模型；这里有浅前端，不是整图先跑 ResNet。[OpenAI iGPT](https://openai.com/index/image-gpt/)（2020）直接在像素序列上训练 Transformer，是**图像单模态**前身，不是证明 GPT-4o 架构的材料。
- **声音生成与听觉理解分栏。** [Google DeepMind WaveNet](https://deepmind.google/blog/wavenet-a-generative-model-for-raw-audio/) 直接逐采样点建模原始波形；[Meta Voicebox 的声学模型](https://arxiv.org/html/2306.15687v2#S3.SS3) 把上下文 Mel 帧等输入按帧拼接、投影，用流匹配生成 Mel，再用声码器还原波形。二者说明生成端可以不用独立的语义语音塔，**不是**音频理解或有／无编码器的 ASR 消融。
- **不应算作已证实的正例。** [OpenAI GPT-4o](https://openai.com/index/hello-gpt-4o/) 披露端到端多模态，但该发布材料未披露足以判定无独立前端的细节。[Kimi K3](https://arxiv.org/html/2607.24653) 从零训练的 MoonViT-V2 **仍是视觉编码器**；[Meta Chameleon](https://arxiv.org/html/2405.09818) 使用单独训练的离散图像 tokenizer；[Sony Walrus](https://arxiv.org/html/2611.13689) 沿用 Gemma 4 **E4B** 的 USM 语音编码器，而不是 12B 的波形直投。原生、早融合、decoder-only 都不能单独证明去塔。
