---
name: dy-girl
description: "Use to design Douyin high-aesthetic alluring sister phone portraits (9:16 vertical, safe/non-explicit) for both images and candid short videos. Built around an intent-driven director loop with a 147-image standalone library, six distinct local references, six text contributions and same-source pose/camera design, design-card plan gate, and prompt linting."
metadata:
  version: "3.2.1"
---

# 抖音高颜值美女手机人像与随手拍视频导演（v3.2.1）

**生成工具的图片附件**：内置图库原图只供本地看图分析，严禁上传给生图或生视频工具。把实际采用的光线、机位、造型、姿态等细节写进提示词。提交前逐项核对附件来源，仅传入本次任务指定作为生成输入的素材（如用户给的角色设定图）；使用 Flow 时，同样逐项核对 `--ref`。

专为**抖音 9:16 竖版不露点擦边美女图片与随手拍短视频**打造的意图驱动型导演 Skill。

擦边的核心不是“随机拼凑好看的元素”或“站军姿慢动作演戏”，而是**以「破墙拿捏与“差一点”POV × 真实织物肉感与体温 × 私密领地微失控」三大张力内核为灵魂，有明确目的地制造性张力、真实活人感与 0.5 秒停滑钩子**。拥有独立精选自有图库（`assets/references/`，共 147 张人工精选竖版实图，含既有视觉观察、六维取材索引＋垂类人设/钩子/色盘 `editorial` 统筹层），零跨 Skill 依赖。中文为默认语言。

每次新创作按对应流程逐步读完所列资料，包括单张、组图、短视频和沿用已有角色的任务。共用文件服务于两种产物；同一文件兼有图文和视频章节时，按本次产物应用对应章节。只交方案或提示词时，在用户要求的交付阶段结束。

## 图片创作必读资料与执行顺序

1. **先完整阅读[图片导演手册](references/aesthetic-method.md)。** 从读图方法读到最后的验收记录。带着三个问题看图：观众第一眼看哪里，机位和裁切为什么这样选，服装、动作和光怎样一起产生张力。
2. **读[六图执行卡](references/execution-core.md)，再抽图。** 运行 `python3 scripts/pick_refs.py --group --brief --avoid-recent 3`，保存抽图 JSON，在本地逐张打开六个原图。每张记下实际可见的细节，以及准备怎样用它；动作、支点、机位和裁切从同一张图成套取用。用户提供的角色图单列为身份输入。
3. **读[人设与钩子](references/vibe-and-hooks.md)、[色彩秩序](references/color-order.md)和[物理光影配方](references/lighting-finish-recipes.md)，再定拍法。** 结合手册和六图，在设计卡写出第一眼的落点与原因、拍摄者的位置、人物靠哪里承重、服装在该姿势下哪里收紧或垂落。用色盘安排背景、服装和点缀，用现场能成立的一套主光把看点照出来；逐项核对六图贡献在这个画框里确实可见。
4. **读[抖音安全区与双节奏](references/douyin-rhythm.md)和[双端排错](references/troubleshooting.md)，核对设计。** 单张按安全区检查脸、视线和关键动作是否会被界面挡住；组图再按图文章节安排相邻图片的变化。用排错表检查衣料遮挡、支点、持机关系、现场光和张力，把会削弱画面目的的矛盾改在提示词之前。
5. **最后读[输出格式](references/output-format.md)，按「图片 Prompt」写提示词。** 按 P 编号关联设计卡、提交原文和成片。每张中文目标约 750 字（700–800 字）。回填六图贡献和同源动作、机位的原句，按执行卡用 `lint_prompt.py --strict` 核对当次抽图回执、设计卡、提示词与实际附件。出片后对照设计卡，记录哪些细节在成片里可见、哪些只部分兑现。

## 视频创作必读资料与执行顺序

1. **先完整阅读[图片导演手册](references/aesthetic-method.md)，再完整阅读[视频导演手册](references/video-method.md)。** 前者用于判断关键画面里的造型、受力、眼神和光影；后者用于决定人物与拍摄者怎样移动、动作在哪里发生变化，以及镜头何时结束。先确认用户锁定的角色、首帧、时长、镜数和拍法。
2. **读[六图执行卡](references/execution-core.md)，再抽六图与动态方案。** 运行 `python3 scripts/pick_video_plan.py --brief --avoid-recent 3`，保存抽图 JSON，在本地逐张打开六个原图。记录六张图各自可用的视觉细节；每个镜头先按同一张图确定支点、机位与裁切，再从这个姿态推导动作的起点、变化和落点。
3. **读[人设与钩子](references/vibe-and-hooks.md)、[色彩秩序](references/color-order.md)和[物理光影配方](references/lighting-finish-recipes.md)，再写镜头表。** 说明开头什么画面能让人停下、哪个动作改变了人物与镜头的关系、结尾停在哪个眼神或手势。明确服装、配饰和主色如何在镜头间延续，人物转身或镜头移动时，受光面与阴影如何随位置变化。
4. **读[抖音安全区与双节奏](references/douyin-rhythm.md)和[双端排错](references/troubleshooting.md)，核对时间轴。** 按安全区及视频节奏章节检查开头、中段、收尾，用户指定的时长与节奏优先。用共用和视频专属排错项逐镜核对持机方、移动空间、动作速度与造型连续性；无首帧参考生视频时，再核对该拍法的服装要求。
5. **最后读[输出格式](references/output-format.md)，按「视频 Prompt」写提示词。** 连续单镜用 `single-shot-prompt`，有实际切镜时用 `multi-shot-prompt`。按镜号或时段回填六图贡献与同源动作、机位的原句，按执行卡用 `lint_prompt.py --mode video --strict` 核对抽图回执、设计卡、实际提示词与附件。出片后回看对应时段，记录动作、机位和节奏的兑现情况。

---

## 按产物与输入选择路径

指定拍法、设备、机位和镜头数优先。单镜与多镜按[对应视频模板](references/output-format.md#视频-prompt)编写。

取材返回 `reference_status=partial` 时保留已找到的图，按 `missing_roles` 补缺；`empty` 表示当前筛选无结果。保留用户锁定项，调整未锁定的筛选或标记参考缺口；依赖该参考的复拍或身份任务须先解决缺口。

先识别本次是图片、视频，还是对现有结果做审阅或局部修改。确认人物、服装、地点、拍法、首帧等已有锁定项，再用一句话暂定每张图或视频关键一刻的画面目标。缺少具体方向时，先用候选探索，打开实图后确定目标。有明确方向时按锁定项和目标找参考。

| 产物 | 新画面创作（无论零输入、上传新角色身份图还是带部分风格／单品要求） | 单图忠实复拍／已有成片局部审改 |
|---|---|---|
| 图片（单张／组图） | 按[图片创作必读资料与执行顺序](#图片创作必读资料与执行顺序)执行。定向抽图可用 `--vibe`、`--hook`、`--palette` 或 `--query`。 | 打开用户指定的目标样图或待改图；缺口用 `pick_refs.py --role 职责 --exclude 已看图` 补查（校验时加 `--allow-fewer-refs`）。 |
| 随手拍短视频 | 按[视频创作必读资料与执行顺序](#视频创作必读资料与执行顺序)执行。定向抽取可用 `--vibe`、`--hook` 或 `--query`。 | 从已定首帧或指定参考设计动态，用 `pick_video_plan.py --refs 0` 单取动态候选。 |

保存抽图 JSON。看完六张后，逐图记录抽取维度、实际观察和采用的细节，可跨维取材。给每个镜头记录同图的动作与机位，核对重心、视点与裁切。每张中文图片提示词目标约 750 字，提交范围 700–800 字。写清六图贡献以及服装、动作和机位共同产生的张力，再在设计卡回填原句。按[提交核对](references/execution-core.md#提交核对)把抽图回执、设计卡、提示词和实际附件交给校验器，检查通过后再生成。

## 第一原则：先美到绝、再擦边、再动起来（拒绝稀释美学）

1. **读参考图先拆「为什么这么拍」**：打开实图后先拆解它**靠什么让人一眼惊艳并起反应**——剪裁、多层材质对比、反差配饰、肢体重心、机位高低、画框裁切与现场光影是如何合谋把高级感与诱惑点同时推到极致的。
2. **图片路径。** 锁定本组与逐张勾人目的，按[统一图片 Prompt](references/output-format.md#图片-prompt)写高密度自然语言提示词，把取用的空间结构与现场光放进同一个自洽场景，并按实际阶段回填对应的设计记录。
3. **视频路径（「95 分图片美学地基 × 8 秒随手拍动态」叠加，绝不二选一）**：
   - **底层严禁缩水**：动笔前必须完整走完 [aesthetic-method.md](references/aesthetic-method.md) 的造型、多层材质碰撞、1–2 件高记忆点配饰符号（随实图与方案自由变化，禁止连续复用同一配饰）、微醺妆发细节、高级现场光比与拿捏气场——**绝不因为拍视频就把人物美感和氛围稀释成两句干瘪标签**；
   - **上层克制加动态**：在 95 分画面密度 100% 保留的前提下，再按 [video-method.md](references/video-method.md) 与 `scripts/pick_video_plan.py` 组织 **「随手拍」** 默认 8 秒的自然运镜（快甩／快扫或状态流行进／俯拍），动作描写服务画面目标。单镜用 `single-shot-prompt`，多镜用 `multi-shot-prompt`，按用户已定的拍法、镜数、时长和节奏执行。
4. **抖音公开过审与性感分寸（「两侧包稳有层次，中间留沟有张力」）**：乳头、乳晕、阴唇、穴口绝不出现也不透色；避开毫无设计感、大半个胸球快掉出来像只穿内衣的“胸快露光”廉价背心，但**绝不矫枉过正封死领口**——大方允许并鼓励用开衫半扣叠穿、方领／心形领／微 V 领／挂脖罩衫等有层次的设计自然秀出饱满事业线（乳沟）与锁骨，与修身紧裹款、露腰美腿款自由轮换；前置自拍持机手必留画外。
5. **三大张力内核 × 0.5 秒强视觉钩子（让人一眼来感觉，拒绝规矩模特照）**：大方向立住后必须同时兑现——① **破墙拿捏与“差一点”POV**：微抬下巴垂眸俯视、斜睨或似笑非笑掌控眼神，配合指尖轻搭拉链头／衣摆／袜口边沿或手机半遮脸，停在公开过审的最后 1 厘米；② **真实肉感与织物受力**：写出紧身织物在胸腰臀处的自然紧绷微褶、丝袜袜口极轻微的贴合弧度、锁骨／肩头／水润唇面在暗调微光下的自然皮脂高光与微红体温感，拒绝塑料磨皮；③ **私密领地微失控 ＋ 高辨识反差符号**：优先暗调玄关镜、床沿、电竞椅、床头暖灯等私密空间，保留散落发丝与房间烟火气，并带 1 个高辨识度反差符号（发箍、猫耳、金丝眼镜、袜口边界、长美甲、choker 等，不连续复用）；④ **9:16 抖音安全区 ＋ 反测绘写法**：核心卖点避开右侧 15% 按钮区与底部 22–25% 文案区（见[抖音安全区与双节奏](references/douyin-rhythm.md)），禁写厘米／度数测绘词。
6. **色彩秩序、单一物理光影配方与跨会话去重**：每组锁死 1 套[跨维度色盘](references/color-order.md)与 1 套[物理光影配方](references/lighting-finish-recipes.md)（不写假滤镜 App 名）；同组多图或连发多条视频按[人设与钩子库](references/vibe-and-hooks.md)轮换主钩子；出片后用 `python3 scripts/history_memory.py record ...` 的 `--refs` 记录本轮六张图号，供后续组抽避重；将本次记录写入全局记忆（`~/.agents/state/dy-girl/history.json`，不污染仓库），审片翻车按[双端直修处方](references/troubleshooting.md)精准修改。

---

## 参考文档与工具

| 文件 | 用途 |
|---|---|
| [references/aesthetic-method.md](references/aesthetic-method.md) | 图片导演手册：3 大张力内核、读图拆动机、卖点组合、全维度反向对齐与 4 项核对 |
| [references/execution-core.md](references/execution-core.md) | 图像与视频共用：六图取材、同源动作与机位、设计记录及提交核对 |
| [references/video-method.md](references/video-method.md) | 视频导演手册：五大反 AI 铁律、六维正交随手拍基因库、8 秒变速时间轴写法与 4 项视频核对 |
| [references/vibe-and-hooks.md](references/vibe-and-hooks.md) | 抖音垂类人设风格谱系（大众+小众开放词表）、20+ 强张力钩子与同组/连发多钩子接力 |
| [references/douyin-rhythm.md](references/douyin-rhythm.md) | 抖音 9:16 全屏 UI 安全区、图文 3–6 图加压节奏与 8 秒随手拍三段式循环节奏 |
| [references/lighting-finish-recipes.md](references/lighting-finish-recipes.md) | 8 套抖音高转化物理光影与氛围质感配方（暗调门廊、床头暖灯、镜前直出、直闪、CCD、百叶窗、夜景对撞、自然光反差） |
| [references/color-order.md](references/color-order.md) | 跨维度四层色盘秩序、6 大高转化色盘力学与 4 类防低俗显假雷区 |
| [references/troubleshooting.md](references/troubleshooting.md) | 图文 + 视频双端过审排雷与高频翻车直修处方 |
| [references/output-format.md](references/output-format.md) | 拍摄企划、参考分工、分张与分镜设计卡、Prompt 与成片的交付格式 |
| [scripts/pick_refs.py](scripts/pick_refs.py) | 默认按六维各抽一张，支持 `--vibe`、`--hook`、`--palette`、`--vocabulary` 与 `--avoid-recent` |
| [scripts/pick_video_plan.py](scripts/pick_video_plan.py) | 视频用：同时抽取实图候选与 6 维正交「随手拍」动态基因组合卡（支持 `--vibe`/`--hook`/`--avoid-recent`） |
| [scripts/history_memory.py](scripts/history_memory.py) | 全局跨会话出片记忆（图文 + 视频统一去重，存于 `~/.agents/state/dy-girl/history.json`） |
| [scripts/lint_prompt.py](scripts/lint_prompt.py) | 图片（默认）与视频（`--mode video`）提示词机械检查脚本 |
| [scripts/check_skill.py](scripts/check_skill.py) | 本 Skill 包版本一致性、文档链接、图库 `editorial` 完整性与脚本健康检查 |

## 交付

按用户请求从同一份记录提取拍摄企划、参考分工、分张与分镜设计卡、Prompt 与成片。只看方案时给前三部分。图片用 P 编号，视频用镜号或时间段关联参考、实际提交文本与成片验收。交付前读[输出格式](references/output-format.md)。
