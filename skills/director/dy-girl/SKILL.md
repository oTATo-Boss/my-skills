---
name: dy-girl
description: "Use when directing Douyin adult fashion portraits or short phone videos. 抖音成年女性擦边、反差穿搭、镜头表现、随手拍、他拍、自拍、对镜与六图反推。图片按张交付完整 Markdown + 98 字段 JSON，不自动生图。"
metadata:
  version: "8.0.0"
---

# dy-girl · 抖音成年女性手机人像与短视频导演 v8.0.0

**默认创作方向**。抖音成年女性擦边时尚人像。让人一眼看出她在主动展示身材、享受镜头。自由造型要有醒目的露肤剪裁、清晰的身体曲线、大幅度有支点的动作、带挑逗意味的神态和能让人感到距离的现场气氛。五项共同构成一张图。反差让人愿意再看一眼。漂亮、贵气、露了一点肩、复刻很准，单凭任何一项都不够。

**边界与取舍**。只对明确成年角色使用上述性感方向。未成年或年龄不明者只作非性感日常表达，不用造型或文字改写年龄。重要部位始终完整不透，保持真实人体与拍摄关系。用户指定服装、露肤程度、拍法和情绪优先。先满足身份与限制，再看造型、动作神态和气氛能否共同实现创作目的，再看原图关系和手机细节。禁止为还原图库而把人物拍成服饰展架。

**开工先读**[案例状态与失败对照](references/examples/README.md)和[审美否决表](references/aesthetic-review.md)。先说清楚“她故意给镜头看什么，用哪个动作让它看得更清楚，眼神如何回应，现场的光怎样把这个瞬间留下来”。从六张实图中选三张分别负责造型、动作与同源机位、人物表现，另外三张各解决一个可见问题。缺一项就重做设计。默认不指定场景、服装单品和拍摄者。

**交付**。单张、独立多张、连续组图、已有角色的新创作都执行以下必读流程。每张交付一份 9:16 完整 Markdown，固定正文及内嵌 98 字段 JSON 缺一不可。到提示词为止。只有用户另行明确要求才生成、审片或发布，生成不授权发布。库内 147 张精选图及裁剪、拼图、变体只供本地分析，永不上传。仅将本次用户指定的外部素材按职责和顺序列为附件。

## 图片创作必读资料与执行顺序

按阶段读完链接中的相关正文再作决定。以下九步都执行。先对用户指定的角色与目标负责，再用案例校准。不可用示例覆盖本次取材。

| 阶段 | 必读资料 | 完成条件 |
|---|---|---|
| 1 定方向 | [核心审美手册](references/aesthetic-method.md)、[视觉反差](references/visual-contrast.md)、[人设与钩子](references/vibe-and-hooks.md) | 先定要展示的身体线条、她的主动回应和氛围，再设计同框反差。没有具体方向时先提出假设，允许实图改变它 |
| 2 看角色 | [图片反推与摄影设计](references/image-direction.md)、[服装造型](references/fashion-design.md) | 亲看角色图。单列身份、锁定项、造型价值、可改项。用户文字档案原样保留，仅有身份图时据可见特征填写第 4 节 |
| 3 取六图 | [执行卡](references/execution-core.md) | 查近期记录，盲抽六张互异原图。独立多张每张新会话，用 --exclude 排除本批已用图。连续组图共用六图、拍法、原衣与主光 |
| 4 反推 | [参考图学习](references/reference-learning.md)、[逐图反推](references/image-direction.md) | 按回执逐张打开原图，每图六项观察，明确删去会损失什么。写完再解锁，身份图另列 |
| 5 导演取舍 | [导演综合创作](references/creative-direction.md)、[人物表现](references/character-performance.md)、[现场氛围](references/atmosphere.md) | 无方向比较三个完整候选，每个都有剪裁、身形、动作、神态和氛围，定向只深化指定方案。明确主导关系、反差、原创取舍和观看者位置，保留六份独立贡献 |
| 6 定摄影 | [拍摄关系](references/image-direction.md)、[色彩](references/color-order.md)、[光影](references/lighting-finish-recipes.md)、[抖音节奏](references/douyin-rhythm.md) | 同图取动作和机位，落实支点、服装受力、双手职责、视线、四边、单套主光与安全区 |
| 7 预检 | [审美验收](references/aesthetic-review.md)、[排错](references/troubleshooting.md) | 先写创作目的和逐张设计，执行 preflight，核对九条成稿短句。消除只靠颜值、道具或故事的方案，再填动作卡 |
| 8 写整稿 | [图片输出](references/output-format.md#图片-prompt)、[固定正文](templates/prompt_template.md)、[完整动作卡](templates/mode_template.json)、[案例使用说明](references/examples/README.md) | 逐字段写本次画面。示例只校准，不套用角色或情节。非他拍在执行指令说明实际拍法和持机关系 |
| 9 复核交付 | [审美验收](references/aesthetic-review.md)、[提交核对](references/execution-core.md#提交核对) | 逐张核对六图和九条短句的实际位置，填写 retention、review 并检查九项否决，编译和严格检查，打开输出逐图对照。创意不成立回第 5 步，表达漏项回第 8 步。交付 P01.md 等后停止 |

**特殊输入**。用户指定原图忠实复拍或局部审改时，沿用指定素材和修改范围，不强制另抽六图。需要完整提示词仍用相同模板，按执行卡末段检查。分析、方案任务在用户要求的阶段结束。缺图时区分 partial 与 empty，保留已找到的样本，按缺口放宽未锁定条件。禁止用猜测补身份。连续组图与独立单张的区别见[导演综合创作](references/creative-direction.md)。

## 视频创作必读资料与执行顺序

1. **先完整阅读[图片导演手册](references/aesthetic-method.md)，再完整阅读[视频导演手册](references/video-method.md)。** 前者用于判断关键画面里的造型、受力、眼神和光影；后者用于决定人物与拍摄者怎样移动、动作在哪里发生变化，以及镜头何时结束。先确认用户锁定的角色、首帧、时长、镜数和拍法。
2. **读[六图执行卡](references/execution-core.md)，再抽六图与动态方案。** 按卡运行 `compile_prompt.py draw --blind --mode video --session "$TASK"`，逐张打开六个原图，填观察后运行 unlock。记录六张图各自可用的视觉细节；每个镜头先按同一张图确定支点、机位与裁切，再从这个姿态推导动作的起点、变化和落点。
3. **读[人设与钩子](references/vibe-and-hooks.md)、[色彩秩序](references/color-order.md)和[物理光影配方](references/lighting-finish-recipes.md)，再写镜头表。** 说明开头什么画面能让人停下、哪个动作改变了人物与镜头的关系、结尾停在哪个眼神或手势。明确服装、配饰和主色如何在镜头间延续，人物转身或镜头移动时，受光面与阴影如何随位置变化。
4. **读[抖音安全区与双节奏](references/douyin-rhythm.md)和[双端排错](references/troubleshooting.md)，核对时间轴。** 按安全区及视频节奏章节检查开头、中段、收尾，用户指定的时长与节奏优先。用共用和视频专属排错项逐镜核对持机方、移动空间、动作速度与造型连续性；无首帧参考生视频时，再核对该拍法的服装要求。
5. **最后读[输出格式](references/output-format.md)，按「视频 Prompt」写提示词。** 连续单镜用 `single-shot-prompt`，有实际切镜时用 `multi-shot-prompt`。按镜号或时段回填六图贡献与同源动作、机位的原句，按执行卡用 `compile_prompt.py compile_and_lint` 核对抽图回执、设计卡、实际提示词与附件。出片后回看对应时段，记录动作、机位和节奏的兑现情况。


视频另按[造型](references/fashion-design.md)、[反差](references/visual-contrast.md)和[人物表现](references/character-performance.md)复核关键画面的态度与造型。保持时间轴、七槽、原有视听检查范围及同源动作机位，不使用图片表单或图片 preflight。素材附件边界同上。
