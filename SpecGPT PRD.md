# 产品定义与目标

## 产品定义

产品名：SpecGPT

定位：面向澳洲（NSW）城市规划/规范资料的证据驱动检索与解释助手

核心承诺（写在 UI tagline 里，欧美工具感很强）：

* “Evidence-first answers with traceable citations.”

* “Every claim links back to the source.”

## 产品目标（作品集 Demo 目标）

做一个“NotebookLM-like 的规范助手”，但更强调：

1. 可控性：检索范围、Top-K、过滤条件、prompt 版本可配置

2. 可解释性：答案必须绑定证据（页码/条款/高亮片段），并可回放流程

3. 可评估性：内置评估集覆盖 *单点事实*、*多点归纳*、*图表多模态* 三类问题

## 使用场景

1. 定位条款（Fact）：快速找到某硬性要求阈值/定义/限制

2. 归纳总结（Synthesis）：把某场景相关条款汇总为清单，并逐条引用证据

3. 图表理解（Multimodal）：规范中的表格/示意图承载关键规则，需要可追溯读取

# 产品形态（NotebookLM 风格）

* 左侧：资料库（Sources）

* 中间：对话（Chat）

* 右侧：证据与控制（Evidence & Controls）

  * 证据高亮查看器

  * 检索设置（Top-K/过滤）

  * Prompt Studio（版本切换）

  * Debug/Trace（回放）

# 功能需求（MVP）

## 1.文档管理（Sources Panel）

FR-1 上传规范文档

* 支持上传 PDF（至少支持可复制文本 PDF）

* 上传后可填写元信息：标题、体系/地区、专业、版本号（可选）

FR-2 文档入库与状态

* 上传后触发 ingestion：解析→chunk→embedding→入向量库

* 显示入库进度/状态：待处理/处理中/成功/失败（失败原因可见）

验收标准

* 上传 1 个 PDF 后，用户能看到“已入库可检索”的状态

* 入库失败时，用户能看到失败原因（至少文本提示）

## 2.检索与对话（Chat）

FR-3 对话式提问

* 支持自然语言提问

* 每次回答必须带“引用证据列表”（至少 doc + page；最好带命中片段）

FR-4 查询范围控制（可控性）

* 用户可选择“仅在选中文档中检索”或“在全部资料中检索”

FR-5 结构化输出（开发者模式）

* UI 默认展示自然语言答案

* 可展开查看 JSON：

  * `final_answer`

  * `citations[]`（doc\_id、page、chunk\_id、snippet）

  * `assumptions[]`、`unknowns[]`、`risk_flags[]`

验收标准

* 任意问题都能输出 citations（无证据时必须明确说明“未检索到证据”并提出澄清/建议）

* JSON 可复制，且字段固定（便于展示“标准化输出设计”）

## 3.证据高亮（Evidence）

FR-6 证据卡片（Citations）

* 每条 citation 可点击：打开右侧证据查看器定位到对应页码

* 显示命中文本片段（snippet），并在页内高亮（文本 PDF 可行）

FR-7 Evidence-first 浏览

* 支持把某条证据“Pin”到证据区（用于总结/评审）

验收标准

* 点击 citation 后能定位到 PDF 对应页（页码一致）

* 支持对文本 PDF 的高亮

## 4.Prompt 工作台（Prompt Studio）

FR-8 Prompt 版本切换

* 内置 3 个 prompt 类型（针对以下三个场景）

  * 单点事实查询：用户寻找具体的数值或单一条款，答案通常在规范的某一段落

  * 多点综合查询：收集散落在不同章节或不同规范中的相关信息，形成一个完整的清单，答案分布在多个（Chunks）中

  * 图表多模态查询：规范中包含大量图示、节点详图和复杂表格，必须具备多模态检索能力（如ColPali）

* 每次对话记录使用的 prompt 版本，可回放

FR-9 Prompt 可视化

* 右侧显示当前系统提示词/输出约束（只读即可）

验收标准

* 同一问题可用不同 prompt 生成两次结果，且 UI 能显示“本次使用的版本”

## 5.Debug / Trace（工作流回放）

FR-10 Trace 面板

* 展示本次请求关键链路：

  * 检索参数（top-k、选中文档）

  * Top-K 命中列表（chunk 摘要 + 相似度）

  * 最终使用了哪些 chunks 作为证据

验收标准

* 任意对话都能打开 Trace，看到检索到的 Top-K 列表

## 6. 评估集（Evaluation Suite）

FR-11 评估集管理

* 内置一组评估题（例如 10–15 条）并按类型标注：

  * Fact（单点）

  * Synthesis（多点归纳）

  * Multimodal（图/表）

* 一键运行评估，输出报告：

  * 每题：是否通过、失败原因、引用是否命中（每题检索到的TopK 的 chunks 对问题的覆盖度）

  * 汇总：通过率（按类型）

FR-12 评分规则（MVP 可用规则评分）

* Fact：答案包含正确数值/关键词 + citation 页码命中

* Synthesis：至少 N 个要点 + 每个要点至少 1 条 citation

* Multimodal：必须引用到包含图表的页码 + 答案包含表格关键值

验收标准

* 评估能跑完并产出报告（JSON/页面均可）

# 前端信息架构（React/MUI，M3 风格）

## 1.顶层路由

* 顶部 AppBar（高度 64）：

  * 左：SpecGPT logo + Workspace 名称（NSW Planning）

  * 中：全局搜索提示（可不做输入，只显示 scope）

  * 右：Help（打开快捷键/说明）

* 主体：三栏 Split View（可拖拽分割线，建议做，质感提升明显）

## 2.NotebookLM 风格三栏布局

### 默认宽度（Desktop ≥ 1280）

* Left / Sources：304px（min 280 / max 360）

* Center / Chat：flex（min 560）

* Right / Inspector：400px（min 360 / max 480）

### 响应式（1024–1279）

* 右栏变为可滑出的 Drawer（点击 citation 自动打开）

* 左栏可折叠为 icon rail（List 图标）

## 3.Workspace 页面（核心）

### 3.1 左栏：Sources（NSW / 城市规划维度）

> 你决定默认分类是 “澳洲/NSW/城市规划”，所以左栏建议主打“文档集（Corpus）”与“资料来源分组”。

1. Corpus Header

   * 标题：`NSW Planning Corpus`

   * 按钮：`Upload PDF`（Filled）

   * 次按钮：`Load sample corpus`（Tonal，作品集演示利器）

2. Scope Selector（检索范围）

   * Segmented control：

     * `Selected sources`（默认）

     * `All sources`

3. Source List 每条 source item（MUI ListItem + secondary text）：

   * Checkbox：是否纳入 scope

   * 文档标题（单行省略）

   * meta：`NSW · Planning · v2024`（你可以后续用表单填写）

   * 状态 chip：

     * `Indexing`（info）

     * `Ready`（success）

     * `Failed`（error，可点开详情/重试）

### 3.2 中栏：Chat（Answer + Key points + Unknowns 模板）

Message 卡片结构（AI 消息）

* Answer（短段落）

* Key points（3–6 bullet）

* Unknowns（如有，2–4 条，以问句形式）

* 下方工具条（很重要）：

  * Citations chips（点击打开右侧并定位）

  * `View trace`（打开右侧 Trace tab）

  * `Regenerate`（icon）

  * `Copy JSON`（可选，作品集加分）

输入框（Composer）

* TextField（多行自动增长）

* 左侧：快捷提示（可选）：

  * “Ask”

  * “Summarize”

  * “Generate checklist” （即使你模板定为 Answer+Key points+Unknowns，也可以作为提示词快捷入口）

* 右侧：Send

生成过程的“欧美工具感”细节

* 在 AI 消息顶部显示小状态行：

  * `Retrieving evidence…`

  * `Drafting answer…`

* 支持 streaming（逐字或分段），视觉上更现代

### 3.3 右栏：Inspector（Evidence / Controls / Prompt / Trace）

用 Tabs（MUI Tabs，M3）：

#### Tab 1：Evidence（MVP 核心）

上半：PDF Viewer

* 顶部工具条：

  * 文档下拉选择（默认当前 citation 的 doc）

  * Page 输入框（p. xx）

  * Prev/Next page

  * Zoom（可选）

* PDF 渲染：pdf.js（推荐）

* 文本高亮（你指定 MVP 要做）

  * 基础实现路径（建议）：

    1. pdf.js textLayer 获取文本 spans

    2. 用 citation 返回的 `snippet` 做匹配（或更稳：后端返回 text-range / char offsets）

    3. 给匹配 span 加 highlight class

  * 更稳的设计（建议你在后端接口里要求提供）：

    * `page`

    * `text` snippet

    * `start_char` / `end_char`（页内字符偏移）

    * 或 `bbox[]`（未来 OCR/多模态可用）

下半：Citations 列表（Evidence Cards）

* 卡片包含：

  * doc name + page

  * snippet（2–3 行）

  * `Pin` 按钮

* Pinned Evidence 区域（折叠面板）：

  * 允许导出 Markdown（MVP 可只做 Copy）

#### Tab 2：Controls（可控性）

* Top-K Slider（5–20，默认 10）

* Retrieval mode（MVP 可先只显示 “Hybrid” 并置灰；或放 Advanced 折叠）

* Filters（MVP 最小化）

  * 仅做“文档选择”已足够体现范围控制

#### Tab 3：Prompt（Prompt Studio 精简版）

* Segmented：`v1` / `v2`

* Prompt 摘要（可折叠）

* “Regenerate with v2”（button）

#### Tab 4：Trace（回放与可解释性）

* 显示本次 run：

  * query

  * scope（哪些 sources 勾选）

  * top-k

  * top chunks 列表（score + snippet）

  * final citations 映射

* Copy trace JSON（按钮）

## 4. Material Design 3（M3）视觉与风格落地建议（简洁大气）

### 4.1 色彩

* 主色建议：Blue/Indigo（沉稳、工具感）

* 成功/错误/信息 chip 用标准语义色

* 背景用 M3 surface container 分层，减少分割线依赖：

  * 左栏/右栏用 `surfaceContainerLow`

  * 中栏用 `surface`

  * 通过阴影/elevation 分层，不用粗边框

### 4.2 排版

* 正文 16px，行高 1.5+

* “Answer” 用稍大字号（16–18）+ medium weight

* Key points 用 bullet spacing（8px/条），让信息一眼扫完

### 4.3 组件选择（MUI 对应）

* AppBar + Toolbar

* NavigationDrawer（左栏折叠时）

* List / ListItem / Checkbox / Chip

* Tabs / Tab

* Card（Outlined）

* TextField + IconButton + Button

* Accordion（Advanced controls、Pinned evidence）

* Snackbar（入库成功/失败提示）

* Skeleton（加载态）
