# 结构化剧本规范 v1.1

这是本 Skill 自定义的机器交换标准（JSON Schema Draft 2020-12），不是国际强制剧本标准。Schema 负责类型和结构；校验脚本补充 ID、跨对象引用和场号等检查。使用 UTF-8 JSON；不使用注释、尾逗号、NaN 等非标准 JSON。

## 层级与字段

| 层级 | 主要字段 | 含义 |
|---|---|---|
| Root | schema_version, project, characters, episodes | 数据包版本与作品内容 |
| Project | id, title, format, language, dialogue_languages, status | 项目基本信息与完成状态 |
| Character | id, name, color, aliases, profile | 统一角色登记与可选小传 |
| Episode | id, number, status, scenes | 集数、内容状态、场次 |
| Scene | id, number, setting, location, time_of_day, character_ids, cast_status, elements | 规范场头、参与角色和有序元素 |
| Element | id, type, text 或 texts + source_language 及类型专属字段 | 一个独立动作段或一句连续对白等 |

Project 可选 `author`、`version`、`genres`、`total_episodes`、`target_duration_seconds`（项目整体目标时长）、`logline`、`synopsis`、`outline`、`open_questions`。Episode 可选 `title`、`outline`、`target_duration_seconds`（单集目标）、`open_questions`。Scene 可选 `time_detail`、`context`、`outline`、`estimated_duration_seconds`、`open_questions`。不凭空填写可选字段。`status` 取 complete/draft/partial；仅明确已完整的内容使用 complete。剧集项目的 complete 表示项目整体完成；电影以单集 number=1 表达容器。剧集片段可从任意真实集号开始，场次片段可从原始场号开始。非连续编号不自动重排。

所有 `id` 是同一数据包内唯一的稳定 ASCII 字符串，可用 `P001`、`C001`、`EP001`、`SC001`、`EL001` 或 UUID；后续修改保持 ID，移动场次仅调整数组顺序和显示编号，不随意重建 ID。`number` 对场次为如 `1`、`3A` 的字符串，同一集不可重复；集号为正整数且项目内不可重复。场次和元素的数组顺序是叙事顺序，不能根据 ID 字典排序。角色登记可包含尚未登场的角色。

`setting`：INT、EXT、INT_EXT、UNSPECIFIED。`time_of_day`：DAY、NIGHT、DAWN、DUSK、MORNING、AFTERNOON、EVENING、UNSPECIFIED。`time_detail` 记录额外明确的钟点、季节等；`context` 记录已明确的闪回、梦境、连续等限定。`location` 未知时写 null。`cast_status` 为 known 或 incomplete；`character_ids` 保存已知参与角色，包含画外说话者，不代表每个人都在画面中。无参与角色且确定时为 known + 空数组；信息缺失时为 incomplete + 已知角色（可为空）。每个对白的角色必须已登记且在所属场的 character_ids 中；无法确认姓名的明确说话者可登记为“未确认说话者1”等中立占位，不杜撰姓名、关系或身份，并记录问题。

## 元素类型

| type | 附加字段 | 说明 |
|---|---|---|
| action | 无 | 一个连续的可视听动作或环境段 |
| dialogue | character_id, voice, texts, source_language, parenthetical（可选）, voice_source（可选） | 一段连续对白，语气括注不承担独立动作 |
| sfx | 无 | 必要声音 |
| on_screen_text | presentation, texts, source_language | diegetic（物体/屏幕内）、overlay（后期叠加）、unspecified（未知） |
| transition | 无 | 有叙事必要的转场 |

`voice` 为 on_screen / off_screen / voice_over / unspecified。若原始台词明确但是否在画面内不明，用 unspecified，输出待确认括注；不能因为角色身份未知就自动将其设为 V.O.。独立旁白可登记角色“旁白”。不根据角色出场清单擅自推断画面可见性。

`text` 用于 action、sfx、transition；dialogue、on_screen_text 改用 `texts` 与 `source_language`，不再混用旧 `text`。每种语言文本可保留有意义的换行（不含空白段），其他单行字段保持单行，跨段表演动作以新元素表达。作品大纲等长文本可以多行。禁止以空字符串冒充真实内容；未提供的可选字段省略，允许 null 的 location 使用 null。待确认信息在相应层级 `open_questions` 记录。`elements` 在 draft/partial 下可为空，complete 场次正文不能为空（按所属集完成状态判断）。

## 编写与集成

- 内容编辑器只编辑主 JSON；派生 TXT/Fountain/FDX/DOCX/HTML 为交付副本，不能默认为可无损反向导入。
- 用户指定旧格式或原文含本 schema 未表达的样式（例如同时对白、复杂分支、修订颜色、复杂歌词排版），保留原件并记录映射限制，按需扩展独立 schema 版本；不能静默丢弃。
- 分镜与资产生成应引用 episode_id、scene_id、element_id，维护独立数据结构。不要把生成提示词和镜头参数塞进 element.text。

## 多语言及角色展示字段

`project.dialogue_languages` 为必填、非空且互异的语言标签列表；每个 `dialogue.texts` 的键必须已登记，缺少某个登记语言时产生 WARNING。`source_language` 必须是 `texts` 的现有键。`on_screen_text.texts` 可包含其他语言及不需要翻译的 `und`。`character.color` 是必填且全项目唯一的六位 HEX 背景色，颜色重复（忽略大小写）为 ERROR。完整示例、缺失译文、颜色分配和 v1.0 迁移见 [多语言及人物色块](multilingual-colors.md)。
