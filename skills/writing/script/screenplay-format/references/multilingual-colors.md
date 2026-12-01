# 多语言对白与人物颜色 · v1.1

## 1. 单一对白，多语言版本

项目登记叙事语言及预期对白语言：

```json
{"language":"zh-CN","dialogue_languages":["zh-CN","en"]}
```

人物登记：

```json
{"id":"C001","name":"林晚","aliases":["Lin"],"color":"#F8D7E2"}
```

对白元素（一个事件、一次发言）：

```json
{
  "id":"EL003",
  "type":"dialogue",
  "character_id":"C001",
  "voice":"on_screen",
  "parenthetical":"平静",
  "source_language":"zh-CN",
  "texts":{"zh-CN":"你终于回来了。","en":"You're finally home."}
}
```

`source_language` 表示保留的基准语言版本，不据此推定作品最初创作语言。各语言键使用 BCP 47 风格标签（例如 zh-CN、en、en-US、ja、ko），按实际数据登记，不混用重复大小写标签。`parenthetical` 和 `voice_source` 为表演及声音来源说明，独立于台词文本。双语阅读版按基准文本优先、项目语言列表次序展示各版本，单语言导出只选择目标语言文本；同一语言内部的换行不拆成多次发言。若源文某句未提供英语，保留 `texts: {"zh-CN":"..."}`，不添加空字符串或占位译文到主数据。校验报告缺失，阅读稿以 `【en 原文未提供】` 明示。授权翻译后才填入真实译文。配音接口依据 element ID 和 `texts[language]` 获取内容；缺失键停止该句配音，不把阅读稿标记当作台词。

`on_screen_text` 也使用 `source_language` 和 `texts`，例如手机短信中英版本。人名、专有标识等明确保持不变时可登记 `{"source_language":"und","texts":{"und":"Ethan Cooper"}}`。该值在单语言视图原样展示。动作、场头、括注保留项目叙事语言，单语言导出不是整部剧本翻译。角色昵称/翻译名属于角色映射，不随对白语言任意变更。

## 2. 人物色块设计

每位已登记角色具有固定、互异的 `#RRGGBB` 背景色。默认色板示例：粉 `#F8D7E2`、蓝 `#D8E9FF`、绿 `#D9F1DE`、米黄 `#F5E4B9`、浅紫 `#E7DBF8`。脚本 `colors` 只为未有色值的角色分配颜色，保留原色；扩展色板可为大规模角色表产生不同 HEX 值。不能保证无限多角色在视觉上完全可分辨，因此始终显示名称。用户显式指定颜色优先，重复色值仍需解决。黑白字色依据背景相对亮度自动选择。角色图例用于快速识别；正式投稿按目标格式关闭颜色。

- `names`（默认）：图例、场内人物列表、对白角色名、动作和表演括注中明确、无歧义匹配的人名。对白中的称呼、画面文字默认维持普通正文，避免误读说话者。
- `speaker`：图例、人物列表、对白角色名；动作和括注为普通文本。
- `none`：无图例色块及姓名色块，用于无色审阅或正式交付。

颜色和角色身份以 JSON 的 character ID 为准；角色扮演另一人时仍用实际说话者的 ID。别名匹配只用于文字标色，采用较长名称优先、ASCII 名称边界及歧义别名跳过；不尝试猜测代词、称谓或语义。名字嵌在普通中文词语或昵称中可能出现误匹配，交付前审查；可改用 speaker 模式。色块不代替角色身份字段或文字。已登记但暂未登场的角色不出现在当前导出图例，配色仍全局保留。颜色只由 DOCX/HTML 实际渲染；TXT/Fountain/基础 FDX 不含色块。PDF 可由具备打印颜色能力的宿主文档工具生成并检查。

## 3. 迁移与新增角色

新数据 `schema_version` 为 `1.1`。旧版单语言数据可按其 project.language 升级；对旧版多语混排内容，Agent 必须先核对语言段落，再显式提供映射 JSON，键为旧元素 ID，值为 `{source_language, texts}`。迁移检查依映射键的原始出现次序以换行拼接后与旧 `text` 一致；不自动猜测文本切分。无法无损配对的记录保留原件并交人工核对。对旧稿中无需翻译的人名可明确映射为 `und`。

```bash
python3 scripts/screenplay.py migrate old.json --dialogue-languages zh-CN,en --mapping language-map.json --output v11.json
python3 scripts/screenplay.py colors script-with-new-characters.json --output script-colored.json
python3 scripts/screenplay.py validate v11.json
python3 scripts/screenplay.py export v11.json --format docx --color-mode names --output script.docx
python3 scripts/screenplay.py export v11.json --format html --language en --color-mode speaker --output script-en.html
```

`colors` 仅分配尚未指定的颜色；用户应保存输出为新的主数据，而不是每次导出重新分配。两个独立项目合并时先做角色映射及颜色冲突检查。原 ID、场次及元素顺序保持不变。导出不会修改输入 JSON。严格模式将缺失译文及其他警告视为失败。
