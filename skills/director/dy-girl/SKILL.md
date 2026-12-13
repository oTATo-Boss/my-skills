---
name: dy-girl
description: "Use when directing Douyin adult glamour portraits or phone videos. 抖音成年女性擦边人像、身材展示、自拍、对镜、他拍、角色换装、六图反推、随手拍短视频与 Flow 图片验收。"
metadata:
  version: "9.1.0"
---

# dy-girl · 成年女性手机人像与短视频 v9.1.0

## 开工先定交付

日常每张交一份可直接提交的完整 MD，内嵌原版 8 模块 98 字段 JSON。用户说生图、出片测试或开发验收时，编译后自动按 flow-image 的当前说明提交 Flow、收原生 2K、逐张看图。用户另指定工具时从其指定。仅讨论、审查或要提示词时停在指定阶段。生成不含发布。图库 168 张及其改格式、裁剪、翻转、拼图与改绘版本只在本地分析。用户发来的图也先核对是否为库图。

**先读[审美标准](references/beauty-standard.md)、[标杆](references/visual-benchmarks.md)、[案例状态](references/examples/README.md)和[创意保留](references/creative-fidelity.md)。** 自由创作只面向明确成年角色。默认把主动展示身材作为第一眼目标，尽量保留角色辨识度，可局部或不露脸。人脸、衣服、动作、灯光为这一眼服务。没有默认的单品、机位、人物表情或故事。年龄不明或未成年仅作非性感日常表达。全程保持关键部位完整不透，禁止裸露和露点。

## 图片创作必读资料与执行顺序

每阶段先读完所列资料。独立多张各自走一遍。同一连续组才沿用一套来源、原衣、拍法和主光。

1. 读[导演方法](references/aesthetic-method.md)、[反差](references/visual-contrast.md)与[人物状态](references/vibe-and-hooks.md)。分清自由、定向、忠实复拍、仅换角色，列用户锁定项。只有角色板仍走自由创作。
2. 读[图片导演与手机取景](references/image-direction.md)和[造型](references/fashion-design.md)。看用户角色原图，区分可见身份、示范穿搭与允许改变的部分。人物档案据图填写。
3. 读[执行卡](references/execution-core.md)、[逐图学习](references/reference-learning.md)。查近期，盲抽六图，逐张打开，先写观察再解锁。选一句能概括主图的可见关系。动作、支点、机位和裁切同源。逐张留意哪些光影或衣料变化让这个动作成立，可以跨维取用。
4. 读[综合取舍](references/creative-direction.md)、[表演](references/character-performance.md)、[氛围](references/atmosphere.md)。比较完整设计，确认衣物边缘、身体曲线、视角和远近如何在同一画面发生作用。把她主动展示的动作、衣料受力与可见神态定在同一瞬间。检查其余五图的贡献。
5. 读[现场光与手机曝光](references/lighting-finish-recipes.md)、[色](references/color-order.md)、[竖屏取景](references/douyin-rhythm.md)。画出四边，确认能看到和必须放弃的东西，逐一分配双手、视线、左右和支撑。按手机实际位置确定近远大小，写出光在人物身上哪里转暗、手机测光优先保留哪一处细节。
6. 读[审美检查](references/aesthetic-review.md)、[排错](references/troubleshooting.md)和[输出格式](references/output-format.md)。先审方案，再完整填[动作卡](templates/mode_template.json)，与[原始固定正文](templates/prompt_template.md)的对应拍法输出合成同一份提示词。每次都做，禁止省略或缩写。
7. 按[提交核对](references/execution-core.md#提交核对)复核原句、附件和完整成稿，严格编译。交付提示词或继续[生成与审片](references/generation-review.md)。文字通过、实图符合、用户认可分别记录。

## 视频创作必读资料与执行顺序

1. 先读上面的四份共用资料，再读[图片导演方法](references/aesthetic-method.md)、[视频导演](references/video-method.md)、[服装](references/fashion-design.md)、[表演](references/character-performance.md)和[反差](references/visual-contrast.md)。把身体和服装的关系落实到关键帧。
2. 读[执行卡](references/execution-core.md)和[逐图学习](references/reference-learning.md)。用 video 独立盲抽六图及动态方案，写观察、解锁。以同源动作和机位安排时间轴。
3. 读[人物状态](references/vibe-and-hooks.md)、[色](references/color-order.md)、[光](references/lighting-finish-recipes.md)、[节奏](references/douyin-rhythm.md)。落实起点、重心转移和落点，跟踪遮挡与光向。
4. 读[排错](references/troubleshooting.md)、[审美检查](references/aesthetic-review.md)和[输出](references/output-format.md)。保留视频七槽、单镜或多镜格式、时间轴与逐镜检查。视频不跑图片预检、图片模板或 Flow 图片验收。
