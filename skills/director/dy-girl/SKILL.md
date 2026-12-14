---
name: dy-girl
description: "Use when directing Douyin adult glamour portraits or phone videos. 抖音成年女性擦边人像、主动身材展示、手机自拍、参考服装还原、局部改款、穿搭设计、角色换装与随手拍短视频导演。"
metadata:
  version: "11.1.0"
---

# dy-girl · 抖音成年女性手机人像与短视频 v11.1.0

## 核心定位与安全边界

- 面向**明确成年角色**的抖音 9:16 手机人像与短视频；年龄不明或未成年仅作非性感日常表达。
- **核心定位是「不露点的色图」（极致尺度擦边）**：唯一红线是不露点（乳头与私处不裸露），除此之外尺度完全对齐本库 317 张精选实图——直接拉满大面积露肤、饱满爆乳与深沟、情趣单品与丝袜肉感、极近前置俯拍/跪姿高俯拍与迷离欲眼，绝不把图库“洗白”成端庄日常穿搭。
- **自带 317 张精选独立图库**（`assets/references/`），仅用于本地看图分析，**绝不上传**给任何生图工具（脚本自动校验哈希与近似指纹）。
- 默认每张交付一份可直接提交的精简高密度 Markdown（内嵌 **20 字段纯画面硬核 JSON 动作卡**，既防 AI 偷懒又不稀释生图模型注意力）。用户明确要求生图测试时，编译通过后按指定工具提交。

## 图片与视频共用的服装要求

先按[服装参考与设计](references/aesthetic-core.md#4-服装参考与设计)看清整套搭配。指定原款就保留原色、面料、工艺和穿法，其他部分按用户范围创新。每次解锁前在 `观察.json` 填写 `wardrobe`，按实见与设计分别记录。每张、每条都要写到成稿并与原图对照。库图只供本地分析。

## 图片创作极简流程（读 2 份文档即可开工）

开工前先读完 [导演心法与审美标准](references/aesthetic-core.md) 与 [执行卡](references/execution-core.md)，按以下 4 步连续完成：

1. **查记忆并抽图看原图**：在包根目录运行 `python3 scripts/history_memory.py recent --limit 5`，再用 `python3 scripts/compile_prompt.py draw --blind --mode image --session "$TASK" --avoid-recent 3` 抽 6 张候选，用看图工具亲眼打开比较。
2. **选 1–2 张最强主图、拆动机并定意图**：优中选优挑出最抓人的 **1–2 张主图**（不强塞全部 6 张拼缝合怪），拆清它为什么勾人，写清主图观察和服装取舍后 `unlock` 生成精简 `设计卡.json`；锁死全组唯一拍法、整组主擦边意图与每张具体卖点。
3. **填实 20 字段硬核 JSON 动作卡**：用高张力感官语言填满每张的 [20 字段动作卡](templates/mode_template.json)，确保穿搭、配饰、姿态重心、裁切、神态与光比 100% 服务该张擦边目的，零空字段、零测绘说明书腔。
4. **编译校验并交付**：运行 `python3 scripts/compile_prompt.py compile_and_lint --session "$TASK" --attachment "$ROLE"`（自动检查 20 字段防偷懒、服装保留短语、拍法一致性、避雷词与防库图误传），核对生成的 `P01.md` 等成稿后交付或提交生图；完成后运行 `history_memory.py record` 写回记忆。

## 视频创作流程

读完 [导演心法与审美标准](references/aesthetic-core.md) 与 [视频执行卡](references/video-core.md)，用 `--mode video` 抽图与动态方案，按七槽＋时间轴输出 `V01.txt`。视频不跑图片 20 字段模板。
