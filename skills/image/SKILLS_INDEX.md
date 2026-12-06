# image 项目技能索引

技能数量：11

[返回项目总索引](../../SKILLS_INDEX.md)

## 什么时候查本分类

视觉创意指导、图片生成、角色与多视角场景资产、服装妆造及 JSON 提示词。

## 技能入口

- [json-prompt-system](json-prompt-system/SKILL.md) — 生成对镜自拍、前置自拍、他拍与时尚大片的完整生图提示词，支持仅输出动作 JSON，参考图规则按任务编写；v3.1.0（已撤回显式摄影设计分支）。
- [portrait-art-direction](portrait-art-direction/SKILL.md) — 为手机、复古 CCD 与直闪人像设计妆造、光学质感和连贯三张组图，并编写自然语言提示词。
- [Character Design（character-design）](character-design/SKILL.md) — 完成角色参考板、服装造型与状态裂变；v1.7.1，五模式各五模板；可扩充的文字预设模块含“正常人体比例3D动画预设”1.0.1，已修正偏写实倾向；宫格3:4、独立全身9:16横向三视。
- [codex-imagegen](codex-imagegen/SKILL.md) — 供其他 Agent 通过本机已登录的 Codex CLI 调用生图与图片编辑能力。
- [h3-image-local](h3-image-local/SKILL.md) — 通过本机 MiniMax H3 Image MLX 原版六步生成 PNG 和参考图编辑。v1.0.1，默认运行目录为 `~/Desktop/AI/model/minimax h3 image`。
- [qwen-image-local](qwen-image-local/SKILL.md) — 本机 Qwen Image 2.1 Turbo 8-bit 多图参考编辑，默认以 W8A8 micro-fast 生成 PNG。

## Midjourney 执行

- [midjourney-generate](midjourney-generate/SKILL.md) — 判断 MJ 任务并通过 Apilio 执行生成、变体、放大、编辑、状态恢复及下载交付。

## RunningHub 图片编辑

- [RH Krea2（rh-krea2）](rh-krea2/SKILL.md) — 直连RunningHub单参考图编辑，固定截图底模与双LoRA 0.4，默认约1K/1张、可选比例，支持参考强度、共享并发与任务恢复；v1.0.0。

- [RH-Qwen Image 2.1（rh-qwen-image-2-1）](rh-qwen-image-2-1/SKILL.md) — 直接调用 RunningHub Qwen 全能无限版 V2，固定底模与双 LoRA、默认 Plus，支持文生图、多图编辑与任务恢复；v3.0.1。

## Google Flow 执行

- [flow-image](flow-image/SKILL.md) — 通过现有 Chrome 使用 Flow Nano Banana 2.1 生图、多参考图与重叠生成，将 2K 成品直存指定路径。v1.2.8。

## 场景资产设计

- [场景资产设计（scene-asset-design）](scene-asset-design/SKILL.md) — 从参考拆解、空间规划到四向场景原图、连续性验收与标注拼板，支持设计、提示词和完整资产制作。
