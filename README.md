# 音频与语音输入编码器：独立调研档案

**三页决策简报**：`audio-encoder-three-routes.pptx`（华为浅色 16:9 模板；首张为合并路线图，第二张为阶段资源表，第三张为自研方案；均为原生可编辑对象）。同一图、表和方案也在 `audio-encoder-survey.html` 正文最前，可从「三页决策简报」直接进入。早期 `audio-encoder-roadmap.pptx` 是六阶段长版，不是本次三页稿。

重建三页稿：在本文档的 Python 环境额外安装 `python-pptx`，运行 `python scripts/build_three_routes_ppt.py`；`python scripts/build.py` 会将同源简报写入完整 HTML。事实与表文来自 `scripts/three_routes_content.py`，两种格式共用 `scripts/three_routes_graph.py` 定义的分叉；图中同类不等于同权重。`huawei_template_official.pptx` 是两个生成器的输入。另有独立的 `audio-decoder-survey.html`，不参与编码器构建。

**完整调研档案**：`audio-encoder-survey.html`。在普通浏览器直接打开，不需服务器、外部字体、CDN、图片服务或在线绘图。附表依据作者资料，不含自行训练的基准分数。主报告末尾可另存旧 PDF，并导出结构化账本（JSON / CSV）。旧 `../encoder-free` 项目不作修改。

## 归档结构

- `legacy/`：旧项目的 PDF、MD、HTML、README、来源哈希清单；用账本校验全部哈希，同级存在原项目时还比对原报告。
- `sources/manifest.json`：原始来源 URL、最终 URL（新抓取）、日期、字节数、SHA-256。PDF、Data Card、配置、脚本以及两份 MusicQA 数据索引保存于同目录。一个来源文件不等于一篇论文；`ledger/evidence.json` 的 `used` 标记区分正式引证与补查线索。
- `extracted/`：仅保留 PDF / HTML 的提取文本；原本就是文本、JSON 的来源直接搜 `sources/`，不再存逐字相同的副本。表格以原 PDF 或 HTML 单元格为准。保留图 3 柱图核验图 `qa/qwen2-*.png`、简报验收 PDF 和 QA 结果 JSON；其余浏览器 / 幻灯片预览由验收脚本按需生成，不纳入版本库。
- `ledger/routes-*.psv`：逐段事实、标注、训练信号、更新模块、原文定位；`compute.psv` 为硬件/墙钟/上下界，`source-titles.psv` 为引文标题。`af-tables.json` 为 AF 表 5、11 原始单元格与保守小计。`evidence.json` 是和 HTML 完全一致的最终机器可读档案。
- `ledger/six-columns.psv` 与 `ledger/six-routes.psv`：主图六列（声学表征、Masked Prediction SSL、AED＋CTC ASR、LLM ASR、LLM 通用音频理解、空间音频）；按版本登记起点、实际有向路径与中间训练，不用列顺序代替训练顺序。例如 Qwen3-ASR 是③→⑤→④；AF3 的描述式 AED 是途中工作，不是④。在图上点节点查配方与证据；模型筛选、原卡/H200/910B2、移动文字路线及 SVG 导出均可离线使用。`ledger/six-stages.json` 与 HTML 内导出账本的 `six_stage` 一致。
- `ledger/routes-frontier.psv`：补录 Qwen-Audio-VAE、VibeVoice-ASR、AF-Next、Dasheng/MiDashengLM 及三条空间路线（MiDashengLM-Spatial、SpheraAudio、AURA）的分段训练量、监督、梯度和硬件。主图列出代表路线，完整可检索配方还包括音乐、对比学习、codec 等参照。数值是发表的配置/语料，而非最低需求。
- `ledger/milestone-nodes.psv` 与 `ledger/milestone-routes.psv`：保留在“补充图 1b”的原八类路线、共同产物、训练节点及各模型在交汇处实际选用的权重。`milestones.json` 是构图后的有向图，边带可用路线名单；`source=user` 的自研后段独立记账，不写作公开训练结果。`figures/audio-encoder-milestones.png` / `.svg` 是交付用的合并总图，可在离线 HTML 中从同一个 ASR encoder 节点对照 AF3 和自研。
- `ledger/lineage-nodes-*.psv` 保存补充的逐检查点图：`ledger/lineage-paths.psv` 保存真实训练路径。`lineage.json` 的有向边由路径去重生成，并区分资料来源的起点、旁路、教师及无塔架构。完整图、代表分支、按模型查看使用同一份图数据；可在节点内直接切换原卡、H200 SXM、910B2 口径，或另存该视图 SVG。
- `figures/audio-encoder-six-stages.png` / `.svg` 是首页精选路线，`figures/audio-encoder-six-stages-all.svg` 是所有六阶段路线。`figures/audio-encoder-lineage.png` / `.svg` 是旧谱系代表分支；浏览原八类的完整谱系用“补充图 1c → 完整图”。旧谱系的模型范围以 `routes-core/systems/extensions.psv` 三份账本为准，不依赖外置 archive。`representation-*.psv` 保留早期表征分组的手工记录，不参与当前图构建。
- `scripts/`：采集、提取、正文、SVG 绘制、换算、单文件构建和验收。`qa/validation.json` 与 `qa/branch-validation.json` 记录对交付文件和交互图的断网验收。

## 重建

在本目录运行，Python 环境须有 requests、beautifulsoup4、pymupdf、Pillow；浏览器验收另需 playwright、Chromium（`~/.cache/ms-playwright/chromium-*/chrome-linux64/chrome`）和 Node。可用 `uv pip install --python "$(command -v python3)" --target "$TMPDIR/encoder-survey-deps" requests beautifulsoup4 pymupdf pillow playwright` 安装后执行 `export PYTHONPATH="$TMPDIR/encoder-survey-deps"`。读取成品无需以上工具。

1. 已存原件时离线重建：`python3 scripts/af_tables.py && python3 scripts/build.py && python3 scripts/check_six_stages.py && python3 scripts/check_six_ui.py && python3 scripts/check_milestones.py && python3 scripts/validate_graph.py && python3 scripts/validate.py && python3 scripts/verify_lineage_ui.py && python3 scripts/check_milestone_ui.py`。六阶段主图的离线交互、导出与像素验收见 `qa/six-stage-validation.json`；旧图见 `qa/milestone-validation.json`、`qa/branch-validation.json`。图和结构化数据来自同一份分段账本，HTML 不需外部运行库。
2. 首次采集 / 补回原件：在上述步骤前运行 `python3 scripts/collect.py`，原专题已核验的历史来源优先复制，其他 URL 会缓存。避免对仍可用的缓存重复下载；若有意重新研究更新版本，先保留当前快照再建新版本。两个 URL 来源同题时不根据题名合并；特别是 AF-Whisper，NeurIPS 与 arXiv 的硬件描述不同。
3. 查某项数值：按正文「Sxx·p页码」找到来源索引，也可用 JSON 的阶段 `sources` 和 `locator` 反查精确页或表。`sources/` 不含权重、原始大规模音频或私有训练集；在线训练清单未公开的阶段不能重建为逐条音频日志。

## 核心数据边界

- CTC 共享梯度、冻结塔的后置 CTC 时间戳头、以及输出语音 decoder 的 CTC 是三种机制，不能因为论文都有 CTC 方框便合并。
- 不把预训练权重的历史成本、临时教师、标注器算力、联合训练和推理混作一个数字。不累加数据复用；样本、小时、token、混合权重分别统计。
- 算力情景使用 NVIDIA FP16 稠密 tensor 标称值与特定云主机 910B2 的 FP16 供应商规格。公开值不是目标平台整机 benchmark；未知墙钟不做卡时估计。
