# 剧本格式与互操作

## 标准定位

国际 Master Scene Format 常用场景标题、动作、角色名、对白、表演括注、转场等独立段落。英文剧本常用 US Letter、12 pt Courier/Courier 系列等宽字体、约 1.5 英寸左边距及约 1 英寸上下边距；对白缩进和角色名位置由专业模板控制。每页约一分钟仅为传统粗估，中文对白密度、动作及短剧节奏均可能改变关系。具体平台、制片方和征稿要求优先。中文剧本不存在本 Skill 所规定的唯一强制场头顺序或 △ 标记。

中文默认项目格式：集号-场号 + 内/外/内外 + 地点 + 日夜/时段；单列人物；△ 动作；角色名：对白；画外音/音效/字幕/转场按需独立标记。英文剧本场头通常用 INT./EXT.、地点、DAY/NIGHT。场号属于制作或项目要求，投稿版按要求可省略。电影只需一个剧本正文，不强制包含开发材料。

## 导出映射

| 主数据 | 中文 TXT | Fountain | 基础 FDX |
|---|---|---|---|
| Scene | `1-1 内 地点 日` | `INT. 地点 - DAY #1-1#` | Scene Heading，Number 属性 |
| action | `△ 动作` | `!动作`（强制 Action） | Action |
| dialogue | `人物：对白` | `@人物` 后紧接对白 | Character + Dialogue |
| parenthetical | 对白前（提示） | Character 下一行 `(提示)` | Parenthetical |
| voice | 角色名扩展 V.O./O.S. | 角色名后扩展 | Character 扩展 |
| sfx | 【音效】 | Action 加可读标签 | Action 加可读标签 |
| on_screen_text | 【字幕】+可选来源 | Action 加可读标签 | Action 加可读标签 |
| transition | 【转场】 | `>转场` | Transition |

Fountain 使用 `@` 强制角色行以适配中文、混合大小写；`!` 强制动作行；段落用空行分隔；场号以 # 包裹。英文角色名和英文场头通常大写。输出脚本只支持常见线性元素，不实现 Fountain 的全部语法（并行对白、歌词、嵌套标记等）。Fountain 中可能被解析器吞掉的注释、废稿界符或歧义行将触发拒绝导出；先保留原始 JSON 并按目标软件测试，不静默改字。普通强调字符使用转义。场头或角色名的元语法歧义也应人工检查。

每次 Fountain/FDX 导出单集或单部电影：Fountain 标题页包含作品名（剧集附集号）与可用编剧、版本，FDX 基础 XML 仅含正文。中文 TXT、DOCX、HTML 导出可一次覆盖输入中的全部集。Fountain 和 FDX 不携带完整项目大纲、人物小传、开放问题、角色 ID 等生产元数据，因此 JSON 为唯一完整主数据。FDX 使用 FinalDraft 根节点和 Content/Paragraph/Text 的常见基本结构，不是完整私有规范的实现；生成文件的 XML 格式可以校验，最终软件打开、分页、字体、场号显示必须另行验证。

## DOCX / PDF 交付

用户要求时，按指定语言和目标标准交付成真实文件。中文可用 A4，正文使用支持中文的字体、约 12 pt、合理段间距，场头清晰加粗并与下一段保持同页，对白和括注易区分，封面、作者、版本、页码按要求设置。不要把场头孤立在页尾。英文按目标标准使用专业剧本模板（常见 US Letter/Courier 12）。

使用宿主可用的文档/PDF生成能力或导入 Fountain/FDX 的专业软件，按已确认的主数据制作，检查页码、分页、中文字体、角色名、场次和长对白是否被截断。不能实际生成文件时明确限制，不以改扩展名冒充文件。本包可直接生成可编辑 DOCX 和独立 HTML，支持人物色块与多语言版本；不能直接渲染 PDF。

## 官方参考资料

- Agent Skills Specification: https://agentskills.io/specification
- Fountain Syntax: https://fountain.io/syntax/
- Final Draft 基础剧本元素：https://kb.finaldraft.com/hc/en-us/articles/44713357935764-I-am-brand-new-to-Final-Draft-What-are-the-basics-of-writing-a-script-in-Final-Draft-Writer
- JSON Schema Draft 2020-12: https://json-schema.org/draft/2020-12

上述参考说明行业惯例及公开交换格式；中文模板、数据字段、审核门禁和 FDX 基础映射为本 Skill 的实现约定。

## 多语言和人物标色的映射

全部导出默认保留各语言（多语言时使用语言标签）；`--language en` 等筛选对白及画面文字，未提供的版本显示缺失标记，`und` 画面文字可原样保留。动作、场头与括注不自动翻译。DOCX/HTML 默认输出人物名单、对白角色名及动作中明确人物名的背景色块。Fountain/TXT/基础 FDX 保留文本和标准结构，不写入私有色块控制符；颜色由 JSON 复用。PDF 由 DOCX/HTML 渲染时保留色块，并人工验证。参见 [详细规则](multilingual-colors.md)。
