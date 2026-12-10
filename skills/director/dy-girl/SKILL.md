---
name: dy-girl
description: "Use to design Douyin high-aesthetic alluring sister phone portraits (9:16 vertical, safe/non-explicit) for both images and candid short videos. Built around an intent-driven director loop with a 147-image standalone library, a 6-axis orthogonal candid-video engine (fast whip/sweep openings, varied spaces/moods, 8s 1x pacing, zero slow-mo), and prompt linting."
metadata:
  version: "3.0.1"
---

# 抖音高颜值美女手机人像与随手拍视频导演（v3.0.1）

**生成工具的图片附件**：内置图库原图只供本地看图分析，严禁上传给生图或生视频工具。把实际采用的光线、机位、造型、姿态等细节写进提示词。提交前逐项核对附件来源，仅传入本次任务指定作为生成输入的素材（如用户给的角色设定图）；使用 Flow 时，同样逐项核对 `--ref`。

专为**抖音 9:16 竖版不露点擦边美女图片与随手拍短视频**打造的意图驱动型导演 Skill。

擦边的核心不是“随机拼凑好看的元素”或“站军姿慢动作演戏”，而是**以「破墙拿捏与“差一点”POV × 真实织物肉感与体温 × 私密领地微失控」三大张力内核为灵魂，有明确目的地制造性张力、真实活人感与 0.5 秒停滑钩子**。拥有独立精选自有图库（`assets/references/`，共 147 张人工精选竖版实图，含完整八维视觉标注＋垂类人设/钩子/色盘 `editorial` 统筹层），零跨 Skill 依赖。中文为默认语言。

---

## 按产物与输入选择路径

指定拍法、设备、机位和镜头数优先。单镜与多镜按[对应视频模板](references/output-format.md#视频-prompt)编写。

取材返回 `reference_status=partial` 时保留已找到的图，按 `missing_roles` 补缺；`empty` 表示当前筛选无结果。保留用户锁定项，调整未锁定的筛选或标记参考缺口；依赖该参考的复拍或身份任务须先解决缺口。

先识别本次是图片、视频，还是对现有结果做审阅或局部修改。确认人物、服装、地点、拍法、首帧等已有锁定项，再用一句话暂定每张图或视频关键一刻的画面目标。缺少具体方向时，先用候选探索，打开实图后确定目标。有明确方向时按锁定项和目标找参考。

| 产物 | 有明确方向或参考 | 只有「出片」一类简短要求 |
|---|---|---|
| 图片（单张／组图） | 打开用户参考。待补维度用 `python3 scripts/pick_refs.py --vibe 人设 --hook 钩子 --query 关键词` 定向筛选（跨会话避重加 `--avoid-recent 3`）。 | 用 `python3 scripts/pick_refs.py`（可加 `--vibe` / `--palette` / `--avoid-recent 3`）首轮通常抽 8 张原图，场景、背景、妆造、表情、动作、构图、光影、质感各一张。 |
| 随手拍短视频 | 先读[视频手册](references/video-method.md)，从已定画面或首帧设计动态。参考缺口按 `--vibe` / `--hook` / `--query` 补查，动态缺口可从 `pick_video_plan.py` 候选选择。 | 用 `python3 scripts/pick_video_plan.py`（支持 `--vibe` / `--hook` / `--avoid-recent 3`）取同样一组原图与动态候选。逐张看完后结合画面选动态方案。参考已足时用 `--refs 0` 单取动态候选。 |

锁定的参考足够时直接用它。**零输入先逐张打开全部候选，看完再定画面目标、取舍和组合。**按实际看见的强项决定借哪些细节，可以跨维度、一图多用、同一维度组合多张，或淘汰不合拍的图。最终留用张数取决于画面需要。缺口用 `pick_refs.py --role 职责`、`--query 关键词` 或 `--pool` 定向补查，重复传入 `--exclude 图号` 跳过已看图。**把留用参考当作灵感与信息源**，提炼它最抓人的机制后，允许结合角色与本片目标主动延伸、放大亮点，不机械照搬原图。显式 `--limit` 与 `--refs` 按池计数，带 `--role` 的 `--limit` 按指定职责计数。无匹配时调整筛选或明记缺口。只审阅或只改一处时从现有画面与对应的目标入手，设计和核对限于本次任务。两条取材路径都接到[同一份内部设计记录](references/aesthetic-method.md#七目标设计与验收记录)，记下逐张或关键时段的目标、可见证据与拍法。写 Prompt 时定位原句，有成片时回填证据。需要提示词时，图片运行 `lint_prompt.py prompt.txt`，视频运行 `lint_prompt.py --mode video prompt.txt`。

## 第一原则：先美到绝、再擦边、再动起来（拒绝稀释美学）

1. **读参考图先拆「为什么这么拍」**：打开实图后先拆解它**靠什么让人一眼惊艳并起反应**——剪裁、多层材质对比、反差配饰、肢体重心、机位高低、画框裁切与现场光影是如何合谋把高级感与诱惑点同时推到极致的。
2. **图片路径。** 锁定本组与逐张勾人目的，按[统一图片 Prompt](references/output-format.md#图片-prompt)写高密度自然语言提示词，把取用的空间结构与现场光放进同一个自洽场景，并按实际阶段回填对应的设计记录。
3. **视频路径（「95 分图片美学地基 × 8 秒随手拍动态」叠加，绝不二选一）**：
   - **底层严禁缩水**：动笔前必须完整走完 [aesthetic-method.md](references/aesthetic-method.md) 的造型、多层材质碰撞、1–2 件高记忆点配饰符号（随实图与方案自由变化，禁止连续复用同一配饰）、微醺妆发细节、高级现场光比与拿捏气场——**绝不因为拍视频就把人物美感和氛围稀释成两句干瘪标签**；
   - **上层克制加动态**：在 95 分画面密度 100% 保留的前提下，再按 [video-method.md](references/video-method.md) 与 `scripts/pick_video_plan.py` 组织 **「随手拍」** 默认 8 秒的自然运镜（快甩／快扫或状态流行进／俯拍），动作描写服务画面目标。单镜用 `single-shot-prompt`，多镜用 `multi-shot-prompt`，按用户已定的拍法、镜数、时长和节奏执行。
4. **抖音公开过审与性感分寸（「两侧包稳有层次，中间留沟有张力」）**：乳头、乳晕、阴唇、穴口绝不出现也不透色；避开毫无设计感、大半个胸球快掉出来像只穿内衣的“胸快露光”廉价背心，但**绝不矫枉过正封死领口**——大方允许并鼓励用开衫半扣叠穿、方领／心形领／微 V 领／挂脖罩衫等有层次的设计自然秀出饱满事业线（乳沟）与锁骨，与修身紧裹款、露腰美腿款自由轮换；前置自拍持机手必留画外。
5. **三大张力内核 × 0.5 秒强视觉钩子（让人一眼来感觉，拒绝规矩模特照）**：大方向立住后必须同时兑现——① **破墙拿捏与“差一点”POV**：微抬下巴垂眸俯视、斜睨或似笑非笑掌控眼神，配合指尖轻搭拉链头／衣摆／袜口边沿或手机半遮脸，停在公开过审的最后 1 厘米；② **真实肉感与织物受力**：写出紧身织物在胸腰臀处的自然紧绷微褶、丝袜袜口极轻微的贴合弧度、锁骨／肩头／水润唇面在暗调微光下的自然皮脂高光与微红体温感，拒绝塑料磨皮；③ **私密领地微失控 ＋ 高辨识反差符号**：优先暗调玄关镜、床沿、电竞椅、床头暖灯等私密空间，保留散落发丝与房间烟火气，并带 1 个高辨识度反差符号（发箍、猫耳、金丝眼镜、袜口边界、长美甲、choker 等，不连续复用）；④ **9:16 抖音安全区 ＋ 反测绘写法**：核心卖点避开右侧 15% 按钮区与底部 22–25% 文案区（见[抖音安全区与双节奏](references/douyin-rhythm.md)），禁写厘米／度数测绘词。
6. **色彩秩序、单一物理光影配方与跨会话去重**：每组锁死 1 套[跨维度色盘](references/color-order.md)与 1 套[物理光影配方](references/lighting-finish-recipes.md)（不写假滤镜 App 名）；同组多图或连发多条视频按[人设与钩子库](references/vibe-and-hooks.md)轮换主钩子；出片后用 `python3 scripts/history_memory.py record ...` 记入全局记忆（`~/.agents/state/dy-girl/history.json`，不污染仓库），审片翻车按[双端直修处方](references/troubleshooting.md)精准修改。

---

## 参考文档与工具

| 文件 | 用途 |
|---|---|
| [references/aesthetic-method.md](references/aesthetic-method.md) | 图片导演手册：3 大张力内核、读图拆动机、卖点组合、全维度反向对齐与 4 项核对 |
| [references/video-method.md](references/video-method.md) | 视频导演手册：五大反 AI 铁律、六维正交随手拍基因库、8 秒变速时间轴写法与 4 项视频核对 |
| [references/vibe-and-hooks.md](references/vibe-and-hooks.md) | 抖音垂类人设风格谱系（大众+小众开放词表）、20+ 强张力钩子与同组/连发多钩子接力 |
| [references/douyin-rhythm.md](references/douyin-rhythm.md) | 抖音 9:16 全屏 UI 安全区、图文 3–6 图加压节奏与 8 秒随手拍三段式循环节奏 |
| [references/lighting-finish-recipes.md](references/lighting-finish-recipes.md) | 8 套抖音高转化物理光影与氛围质感配方（暗调门廊、床头暖灯、镜前直出、直闪、CCD、百叶窗、夜景对撞、自然光反差） |
| [references/color-order.md](references/color-order.md) | 跨维度四层色盘秩序、6 大高转化色盘力学与 4 类防低俗显假雷区 |
| [references/troubleshooting.md](references/troubleshooting.md) | 图文 + 视频双端过审排雷与高频翻车直修处方 |
| [references/output-format.md](references/output-format.md) | 拍摄企划、参考分工、分张与分镜设计卡、Prompt 与成片的交付格式 |
| [scripts/pick_refs.py](scripts/pick_refs.py) | 默认按八维各抽一张，支持 `--vibe`、`--hook`、`--palette`、`--vocabulary` 与 `--avoid-recent` |
| [scripts/pick_video_plan.py](scripts/pick_video_plan.py) | 视频用：同时抽取实图候选与 6 维正交「随手拍」动态基因组合卡（支持 `--vibe`/`--hook`/`--avoid-recent`） |
| [scripts/history_memory.py](scripts/history_memory.py) | 全局跨会话出片记忆（图文 + 视频统一去重，存于 `~/.agents/state/dy-girl/history.json`） |
| [scripts/lint_prompt.py](scripts/lint_prompt.py) | 图片（默认）与视频（`--mode video`）提示词机械检查脚本 |
| [scripts/check_skill.py](scripts/check_skill.py) | 本 Skill 包版本一致性、文档链接、图库 `editorial` 完整性与脚本健康检查 |

## 交付

按用户请求从同一份记录提取拍摄企划、参考分工、分张与分镜设计卡、Prompt 与成片。只看方案时给前三部分。图片用 P 编号，视频用镜号或时间段关联参考、实际提交文本与成片验收。交付前读[输出格式](references/output-format.md)。
