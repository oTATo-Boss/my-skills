# screenplay-format · 影视剧本格式 Skill

版本 1.3.0（剧本正文 JSON Schema 1.1、基础分析 JSON Schema v2）。统一影视剧本的写作、整理、审核、多语言、人物色块和交付。

## 安装与运行

将完整 `screenplay-format` 目录放到 Codex 的 `~/.agents/skills/`（全局）或 `.agents/skills/`（项目级）。保留目录名及全部文件。已有 v1.0.0 时备份后替换旧目录。新会话可调用 `$screenplay-format`，也可自然语言提出剧本格式整理任务。

文字规范无需额外依赖。自动校验及导出需 Python 3.9+：

```bash
cd screenplay-format
python3 -m pip install -r scripts/requirements.txt
python3 scripts/screenplay.py validate assets/example-bilingual.json
python3 scripts/screenplay.py export assets/example-bilingual.json --format docx --output /tmp/screenplay-example.docx
python3 scripts/screenplay.py export assets/example-bilingual.json --format html --language en --output /tmp/screenplay-en.html
python3 -m unittest discover -s scripts -p 'test_*.py'
```

示例项目为完整第一集、未完整全剧，因此 partial 警告属于预期。`--strict` 阻止带警告的导出。所有格式支持 `--language all`（默认，保留已有语言）或目标语言标签，DOCX/HTML 支持 `--color-mode names|speaker|none`。单语言筛选仅作用于对白及画面文字，不翻译其他内容。

## 工作台收稿

读取 [收稿与基础分析](references/workbench-intake.md)，按提交顺序整理多份材料，并校验独立的分析对象：

```bash
python3 scripts/screenplay.py validate-analysis assets/example-basic-analysis.json
```

## 剧本正文 v1.1 功能

- 同一对白的独立 `texts` 语言字典、`source_language` 和项目对白语言清单；缺失语言校验。
- 角色 ID 对应固定 HEX 色值；全项目统一色块，新增角色保留原配色，歧义名称跳过。
- 直接 DOCX、HTML 彩色导出，原有 TXT、Fountain、基础 FDX 导出保留。
- v1.0 到 v1.1 的数据迁移命令、追加角色配色命令和回归测试。

## 文件与兼容性

`SKILL.md` 是 Agent 入口；`references/` 含格式、数据、审核和多语言/颜色说明；`assets/` 含 Schema、模板和虚构示例；`scripts/` 含校验、迁移、配色、导出和测试。旧 JSON 需运行 `migrate` 升级，参见 references/multilingual-colors.md。已有单语言数据按 project.language 迁移；多语混排旧稿需要显式提供语言映射，不能无依据自动拆分。

测试覆盖工作台分类依据匹配、来源不明与正文隔离，以及旧版核心功能、新增多语校验、颜色持久化、120+ 人物颜色唯一性、名称识别、迁移、DOCX/XML 色块、HTML 转义等。FDX 已验证 XML 结构，未在 Final Draft 客户端实际打开；Fountain 未验证第三方渲染器排版。DOCX/HTML 可直接生成，PDF 需宿主渲染工具。色块不是通用行业强制标准，也不承诺 TXT/Fountain/FDX 携带颜色。JSON 是完整主数据；派生格式不能无损反向恢复全部信息。语义识别、同名角色、缺失翻译和剧情质量须人工核查。

标准来源：https://agentskills.io/specification 、https://fountain.io/syntax/ 。其他来源见 references/formats.md。
