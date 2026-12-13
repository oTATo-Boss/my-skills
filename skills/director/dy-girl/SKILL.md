---
name: dy-girl
description: "Use when directing Douyin adult glamour portraits or phone videos. 抖音成年女性擦边人像、身材展示、自拍、对镜、他拍、角色换装、妆造与表演、光色与氛围、手机摄影、六图反推、随手拍短视频与 Flow 图片验收。"
metadata:
  version: "10.1.0"
---

# dy-girl · 成年女性手机人像与短视频 v10.1.0

## 开工先定交付

日常每张交一份可直接提交的完整 MD，内嵌原版 8 模块 98 字段 JSON。用户说生图、出片测试或开发验收时，编译后自动按 flow-image 的当前说明提交 Flow、收原生 2K、逐张看图。用户另指定工具时从其指定。仅讨论、审查或要提示词时停在指定阶段。生成不含发布。本地图库及其改格式、裁剪、翻转、拼图与改绘版本只在本地分析。用户发来的图也先核对是否为库图。

**先读[审美标准](references/beauty-standard.md)、[标杆](references/visual-benchmarks.md)、[案例状态](references/examples/README.md)和[创意保留](references/creative-fidelity.md)。** 自由创作只面向明确成年角色。默认把主动展示身材作为第一眼目标，尽量保留角色辨识度，可局部或不露脸。人脸、衣服、动作、灯光为这一眼服务。没有默认的单品、机位、人物表情或故事。年龄不明或未成年仅作非性感日常表达。全程保持关键部位完整不透，禁止裸露和露点。

## 创作指导怎么读

先决定照片为什么值得停下来，身体的哪两三段关系占据整个竖框，人物怎样主动给出这个角度。再选怎样把她拍得更漂亮。自由创作中，身材展示的分量优先于完整露脸、服装全貌和场景交代。用户明确要求保留者优先。漂亮、性感与身份相似分别判断。自然感来自可信的拍摄方式，不得以日常化穿着和退远镜头代替。

先读[三组失误与反推](references/examples/direction-comparison.md)，明确本次绝不能丢的观看关系。下面分阶段列出必读内容，第一次进入该阶段时读完，同一任务复用已读原则。把知识用于本次选择，示范不能变成默认服装、场景、机位或人物动作。每张独立作品都重新构思，同组才共用来源、身份、衣服、主光和拍法。

## 图片创作必读资料与执行顺序

1. **角色与初步创意。** 看用户原图，按[图片导演](references/image-direction.md)区分自由、定向、忠实复拍和仅换角色，保留用户锁定项。读[女性美感与妆造](references/beauty-styling.md)、[审美方法](references/aesthetic-method.md)、[人物气质](references/vibe-and-hooks.md)及[反差](references/visual-contrast.md)。只有角色板仍走自由创作。从角色优势独立构思。先写出取景上下界、形体主线与最近的部位，再选发型、表情和环境。这些决定沿用原设计卡的位置，不加字段。
2. **学会取舍。** 读[执行卡](references/execution-core.md)、[逐图学习](references/reference-learning.md)。指定复拍、局部修订和仅换角色按创意保留与执行卡沿用原依据，不重新抽图。新创作按现行流程查近期、盲抽、逐张看六图、写观察、解锁。选择有价值的主导关系，保留动作、支点、距离、裁切的同源性，每张图有单独贡献。用参考深化或改进初稿，主动决定最终作品的美感。
3. **人物导演。** 读[服装](references/fashion-design.md)、[身形与动态](references/body-direction.md)、[人物表演](references/character-performance.md)。用同一动作推算衣料、可见范围与神态，选一个能读懂的瞬间。
4. **现场与摄影。** 读[氛围](references/atmosphere.md)、[光影](references/lighting-finish-recipes.md)、[色彩](references/color-order.md)、[手机真实感](references/phone-realism.md)和[竖屏节奏](references/douyin-rhythm.md)。由人物和镜头的关系确定空间，让现场光与环境真实影响她。
5. **综合导演。** 读[创意取舍](references/creative-direction.md)。从造型、姿态、交流分别推演，先剔除身材主题不成立的方案，再比较剩余方案的美感。用户锁定具体拍法时仍可在同一拍法内比较。仅真实定向或明确的单变量复测才直接深化一案，开发验收本身不构成定向要求。先按[审美检查](references/aesthetic-review.md)与[排错](references/troubleshooting.md)复核设计。
6. **提示词转译。** 读[提示词写作](references/prompt-writing.md)与[输出格式](references/output-format.md)。按执行卡完成预检，将拍法、主视觉、上下裁切和瞬间一起写入执行指令。把[原始固定正文](templates/prompt_template.md)的拍法版本和[完整动作卡](templates/mode_template.json)一次合成，不省略字段。按[提交核对](references/execution-core.md#提交核对)复核贡献、原句与附件，严格编译后交付。实际生图按[生成与审片](references/generation-review.md)继续，区分文字通过、实图符合与用户认可。

## 视频创作必读资料与执行顺序

1. 先读上面的四份共用资料，再读[图片导演方法](references/aesthetic-method.md)、[视频导演](references/video-method.md)、[服装](references/fashion-design.md)、[表演](references/character-performance.md)和[反差](references/visual-contrast.md)。补读[妆造](references/beauty-styling.md)、[身体动态](references/body-direction.md)、[现场氛围](references/atmosphere.md)与[手机真实感](references/phone-realism.md)。先定身形展示最清晰的一帧，再把动作、衣料和镜头关系推到时间线上。
2. 读[执行卡](references/execution-core.md)和[逐图学习](references/reference-learning.md)。用 video 独立盲抽六图及动态方案，写观察、解锁。以同源动作和机位安排时间轴。
3. 读[人物状态](references/vibe-and-hooks.md)、[色](references/color-order.md)、[光](references/lighting-finish-recipes.md)、[节奏](references/douyin-rhythm.md)。落实起点、重心转移和落点，跟踪遮挡与光向。
4. 读[排错](references/troubleshooting.md)、[审美检查](references/aesthetic-review.md)和[输出](references/output-format.md)。保留视频七槽、单镜或多镜格式、时间轴与逐镜检查。视频不跑图片预检、图片模板或 Flow 图片验收。
