---
name: screenplay-format
description: 统一电影、电视剧、微短剧、网络短剧、AI影视、动画及互动影视的线性剧本编写、分集分场、格式整理、剧本规范审核、多语言对白、人物色块标注和结构化交付。Use when asked to write, format, normalize, review, adapt or export a screenplay, Chinese scene script, multilingual dialogue, character-colored DOCX/HTML, Fountain or Final Draft FDX; also when converting outlines, transcripts or existing scripts into scene-based screenplay data. 支持工作台整批收稿、规范化和基础分类分析。不用于独立分镜、拍摄技术参数或视频生成提示词的编写。
metadata:
  version: "1.2.0"
  language: "zh-CN"
---

# 影视剧本格式规范

## 1. 目标与任务边界

以影视文学剧本（Screenplay）的分场结构为基础，以中文分场剧本作为中文默认交付格式，以本 Skill 的版本化 JSON Schema 作为机器交换格式。适用于电影、长短剧、微短剧、动画及 AI 影视。互动影视的每条线性剧情路径可按本规范编写，分支图需由独立规范表达。

先遵循用户明确指定的平台、制片方、征稿方或项目格式；本 Skill 的规范用于未指定部分。国际格式、国内惯例和本 Skill 自定义规则应明确区分。

工作台收稿（导入或粘贴剧本并入库）按 [收稿与基础分析](references/workbench-intake.md) 合并全部材料，返回 v1.1 规范化正文与独立的 [基础分析对象](assets/basic-analysis.schema.json)。制作类型、目标市场、受众与题材的每个标签应附依据；无证据时保留待确认。

区分工作模式：
- **创作**：根据要求创作故事、场次、人物动作和对白；缺少非关键设定时采用合理假设。
- **格式标准化**：只重组现有内容，不擅自改剧情、对白、情节顺序、角色关系或结局。未明确的信息标为待确认；保留无法归类的原文并说明。
- **改编/扩写**：在用户授权的范围内修改内容；将新增内容和格式调整分开判断。
- **审核**：默认检查结构、格式、字段、可视听性、人物一致性及内容缺失；只有明确要求时评价商业潜力、叙事质量或进行改写。
- **导出**：以已确认的结构化内容为依据；禁止因排版而改变故事。

区分剧本、分镜、制作任务三个数据层：剧本描述场内发生什么；分镜描述如何拍摄；制作任务记录资产、模型、生成和剪辑操作。机位、焦段、运镜、视频提示词、模型参数默认不进入文学剧本。源文中有叙事必要的视角或技术要求时保留其意义，不擅自删除。

## 2. 项目结构

完整项目开发资料按需要组织：基本信息、故事梗概、人物小传、故事大纲、分集大纲、分场大纲、剧本正文。它们是不同层级，不能把所有开发资料强制写入正文。

正文层级为 Project → Episode → Scene → Element（按发生顺序）。电影在 JSON 内使用一个 episode 容器，中文正文不显示集标题；剧集按真实集数组织。未完成的单集或片段不虚构其他集。编号是显示标识，内部 ID 是稳定引用；已锁定场次插入时可采用 3A、3B 等后缀，已有 ID 保持稳定。

## 3. 中文正文格式（默认）

```text
《剧本名称》

第01集

1-1 内 林晚公寓·客厅 夜
人物：林晚、陈默

△ 窗外暴雨倾盆。林晚坐在沙发上，手中攥着离婚协议书。
△ 陈默推门而入。

林晚：你终于回来了。
陈默：（疑惑）怎么了？

△ 林晚把离婚协议书推到陈默面前。

林晚：签字吧。

【音效】手机铃声。
【字幕】来电人：陈默。

（本集完）
```

格式要求：
- 集标题：`第01集`，可附真实集名。电影省略此行；完整电影以 `（全剧完）` 结束，未完片段省略结束标记。
- 场头：`集号-场号 内/外/内外 地点 日/夜/具体时间`；电影使用场号。时间或场景性质未知时写 `待确认`，已知具体时间、闪回、梦境、连续等信息作为括注或时段补充。
- 人物：本场已知参与角色（包含明确的画外说话者、旁白等），统一采用角色登记名；无人物写 `无`，信息不充分写 `待确认`，不得把仅被提及的角色列入。
- 动作：以 `△ ` 开头，每个叙事动作段单独一行。描述可见、可听的环境、动作、神态、事件和重要道具；采用现在时，按剧情发生顺序书写。
- 对白：`角色名：（简短表演括注）对白。`；括注可省略。动作与对白分开。对白原文和有意的停顿保持不变。
- 画外音：`角色名（V.O.）：对白。`；如旁白、可听见的内心独白、来自当前场景之外的叙述声音。画外对白：`角色名（O.S.）：对白。`；角色在当前场景空间内但不在画面中。电话、广播等声音保留来源信息，视剧情语境选择标记，不机械套用。
- 独立音效 `【音效】内容`，叠加字幕或可读画面文字 `【字幕】内容`，确有叙事意义的转场 `【转场】内容`。普通声音和画面细节可直接写入动作。屏幕内文字和后期叠加文字在 JSON 中区分。
- `（本集完）` 只用于已完成的集；不得为源文没有提供的剧情编造结束或悬念。

## 4. 多语言对白和人物色块

- `project.language` 为正文叙事语言；`project.dialogue_languages` 为按交付需要登记的对白语言列表，例如 `["zh-CN", "en"]`。同一连续对白只建立一个 element ID，`character_id`、`voice` 与 `parenthetical` 共享，原文及各译文分别写入 `texts` 的语言键，`source_language` 指向保留的基准文本；不同语言不是不同次发言。语言标签采用 BCP 47 风格。画面文字也使用 `texts`，人名等明确无需翻译的文字可标 `und`。
- 格式整理任务保留每种语言的原文和顺序；根据输入上下文明确配对，无法确认对应关系时记录问题，不凭语言猜测拆分、不补译。项目登记但源文未提供的对白语言保留缺失状态（键省略），导出时显示 `【en 原文未提供】` 等标记；严格校验不通过。只有明确授权翻译才补充该语言文本。正文动作、括注仍保留项目叙事语言；单语言导出只筛选对白和画面文字，不宣称是完整翻译。
- 全项目建立一份角色登记表，每个角色固定 `id`、`name` 和唯一 `color`（#RRGGBB）。在首次整理时分配不同的柔和背景色并保存；之后按 ID 复用，新增角色补充未使用颜色，不按集或场重新分配。同一角色的确认别名使用同色；同名异人、双胞胎、伪装身份按真实角色 ID 区分，未知身份不擅自归并。颜色只用于展示，不改变对白或角色数据。
- DOCX/HTML 默认在人物清单、对白角色名、动作与括注中可明确匹配的人名上使用浅色色块（保留文字），仅标姓名、不染整行，不用颜色代替名字。`speaker` 模式仅标图例、人物清单、对白角色名；`none` 关闭所有色块。色块文字根据背景自动采用黑或白以保持可读性；共同别名/歧义名称保持普通文本。对白内容中的称呼不标其他人物颜色，避免误判说话者。TXT/Fountain/FDX 保留纯文本/标准段落，不写颜色控制码。PDF 可由带色块的 DOCX/HTML 实际渲染，需验证。
- 完整规则、例子和边界见 [多语言及人物色块](references/multilingual-colors.md)。

## 5. 编写工作流

1. 识别任务模式、作品类型、语言、交付范围及明确要求的格式。优先直接完成可处理的内容。
2. 读取完整输入；如果只拿到节选，标注范围，不推测缺失剧情。保留来源顺序、原文对白、叙事细节与必要标记。
3. 建立项目级角色名称映射、固定色值、语言清单与故事时空；同名异人需要分开，别名映射只有在有依据时合并。地点变化或叙事时间明显跳跃时划分新场；同场的普通动作、景别切换不拆成新场。电话交叉剪辑可采用场次切换或明确的交叉剪辑说明。
4. 逐场组织场头、人物与有序元素；对应的多语对白使用同一元素的独立语言字段；动作、对白、音效等保持原有时间顺序；台词之间的独立动作不得被移到段末。
5. 按需构建 JSON 并对照 [数据规范](references/data-model.md) 和 [Schema](assets/screenplay.schema.json)。整理纯文本时不强制要求用户额外获取 JSON；自动制片集成、跨格式导出时优先使用 JSON 作为主数据。
6. 进行 [审核](references/quality-check.md)。格式整理任务重点逐段核对内容是否被删改；发现来源缺失、角色歧义、时间不明时记录待确认项。
7. 按用户指定格式直接交付；默认中文分场正文。需要跨格式时读取 [格式映射](references/formats.md)，使用可用工具或下述脚本导出；检查实际生成结果。用户仅要求正文时，不附加创作分析和多余开发资料。

## 6. 工具与验证

目录内的脚本仅负责确定性结构校验和已有 JSON 的导出，不自动推断剧情，也不负责读取任意文档或从自由文本无损反向解析。没有运行环境时仍可使用本 Skill 的文字规则和模板。

安装可选运行依赖（Python 3.9+）：

```bash
python3 -m pip install -r scripts/requirements.txt
```

在 Skill 根目录执行：

```bash
python3 scripts/screenplay.py validate-analysis assets/example-basic-analysis.json
python3 scripts/screenplay.py validate script.json
python3 scripts/screenplay.py export script.json --format chinese --output script.txt
python3 scripts/screenplay.py export script.json --format fountain --episode 1 --output episode-01.fountain
python3 scripts/screenplay.py export script.json --format fdx --episode 1 --output episode-01.fdx
python3 scripts/screenplay.py export script.json --format docx --episode 1 --output episode-01.docx
python3 scripts/screenplay.py export script.json --format html --language en --output script-en.html
python3 scripts/screenplay.py colors script-with-new-characters.json --output script-colored.json
python3 scripts/screenplay.py migrate old-monolingual.json --output script-v11.json
```

`validate --strict` 将待确认等警告视为失败，适合交付门禁。正常导出拒绝结构错误，保留可用内容并提示警告；`export --strict` 可阻止警告状态导出。Fountain 和 FDX 每次导出单集/单部电影。FDX 仅提供基础正文 XML 互操作，不承诺完整 Final Draft 私有格式、修订标记和原版式。DOCX/HTML 由脚本直接生成；支持 `--color-mode names|speaker|none`。所有导出支持 `--language all`（默认）或已登记语言标签；输出单语言对白时，缺失版本显示标记。旧版单语言数据使用 migrate 升级，多语旧稿必须提供 `--dialogue-languages` 和必要的 `--mapping` 显式配对；保留原 ID。PDF 使用宿主渲染工具，不直接生成。DOCX/PDF 实际渲染检查分页；HTML 检查文本与样式。未经软件实际打开或渲染验证，不声称已经验证兼容性或分页。

## 7. 随附资料

- [中文模板](assets/chinese-template.txt)：可复制填写的剧本正文。
- [Fountain 模板](assets/fountain-template.fountain)：标准纯文本交换示例。
- [完整示例数据](assets/example.json)：原始短剧示例，可通过脚本验证和导出。
- [数据模型](references/data-model.md)：字段、ID、元素与缺失信息约定。
- [跨格式规范](references/formats.md)：Screenplay、中文、Fountain、FDX、DOCX、PDF。
- [审核规范](references/quality-check.md)：结构、内容保真和交付门禁。
- [多语言及人物色块](references/multilingual-colors.md)：语言版本、人物颜色、迁移及多格式输出。
- [多语言示例](assets/example-bilingual.json)：独立中英字段和固定角色配色。
