---
name: dy-girl
description: "Use to design Douyin high-aesthetic alluring sister phone portraits (9:16 vertical, safe/non-explicit) for both images and candid short videos. Built around an intent-driven director loop with a 209-image standalone library, a 6-axis orthogonal candid-video engine (fast whip/sweep openings, varied spaces/moods, 8s 1x pacing, zero slow-mo), and prompt linting."
metadata:
  version: "2.6.0"
---

# 抖音高颜值美女手机人像与随手拍视频导演（v2.6.0）

专为**抖音 9:16 竖版不露点美女图片与随手拍短视频**打造的意图驱动型导演 Skill。

擦边的核心不是“随机拼凑好看的元素”或“站军姿慢动作演戏”，而是**有明确目的地制造性张力、真实活人感与情绪钩子**。拥有独立精选自有图库（`assets/references/`，共 209 张人工精选竖版实图，含完整八维视觉标注），零跨 Skill 依赖。中文为默认语言。

---

## 按产物与输入选择路径

指定拍法、设备、机位和镜头数优先。单镜与多镜按[对应视频模板](references/output-format.md#视频-prompt)编写。

取材返回 `reference_status=partial` 时保留已找到的图，按 `missing_roles` 补缺；`empty` 表示当前筛选无结果。保留用户锁定项，调整未锁定的筛选或标记参考缺口；依赖该参考的复拍或身份任务须先解决缺口。

先识别本次是图片、视频，还是对现有结果做审阅或局部修改。确认人物、服装、地点、拍法、首帧等已有锁定项，再用一句话暂定每张图或视频关键一刻的画面目标。缺少具体方向时，先用候选探索，打开实图后确定目标。有明确方向时按锁定项和目标找参考。

| 产物 | 有明确方向或参考 | 只有「出片」一类简短要求 |
|---|---|---|
| 图片（单张／组图） | 打开用户参考。待补维度用 `python3 scripts/pick_refs.py --query 关键词` 定向筛选。 | 用 `python3 scripts/pick_refs.py` 一次取环境、造型、姿态表情、光影质感四类候选，看完整组再定方向。 |
| 随手拍短视频 | 先读[视频手册](references/video-method.md)，从已定画面或首帧设计动态。参考缺口按关键词补查，动态缺口可从 `pick_video_plan.py` 的候选中选择。 | 用 `python3 scripts/pick_video_plan.py` 取同样四类实图与动态候选。看完整组，再结合画面选定可实现的动态方案。参考已足时用 `--refs 0` 单取动态候选。 |

锁定的参考足够时直接用它。**脚本只负责随机挑选候选，不做最终参考分工决定**：零输入抽出的 4 个栏位只是把候选带进来的入口，必须先逐张打开整组原图，由 AI 按每张图**最出彩的强项**自主重新分工——允许换维度（绝不为了迁就抽样标签去借一张图最平庸的维度）、允许一图担多维或同一维度用多张、弱图直接淘汰，缺口再用 `pick_refs.py --role 职责`、`--query 关键词` 或 `--pool` 定向补查，用 `--exclude 图号` 跳过已看图。**把留用参考当作灵感与信息源**：提炼它最抓人的机制后，允许结合角色与本片目标主动延伸、放大亮点，不机械照搬原图。显式 `--limit` 与 `--refs` 按池计数，带 `--role` 的 `--limit` 按指定职责计数。无匹配时调整筛选或明记缺口。只审阅或只改一处时从现有画面与对应的目标入手，设计和核对限于本次任务。两条取材路径都接到[同一份内部设计记录](references/aesthetic-method.md#七目标设计与验收记录)，记下逐张或关键时段的目标、可见证据与拍法。写 Prompt 时定位原句，有成片时回填证据。需要提示词时，图片运行 `lint_prompt.py prompt.txt`，视频运行 `lint_prompt.py --mode video prompt.txt`。

## 第一原则：先美到绝、再擦边、再动起来（拒绝稀释美学）

1. **读参考图先拆「为什么这么拍」**：打开实图后先拆解它**靠什么让人一眼惊艳并起反应**——剪裁、多层材质对比、反差配饰、肢体重心、机位高低、画框裁切与现场光影是如何合谋把高级感与诱惑点同时推到极致的。
2. **图片路径。** 锁定本组与逐张勾人目的，按[统一图片 Prompt](references/output-format.md#图片-prompt)写高密度自然语言提示词，把取用的空间结构与现场光放进同一个自洽场景，并按实际阶段回填对应的设计记录。
3. **视频路径（「95 分图片美学地基 × 8 秒随手拍动态」叠加，绝不二选一）**：
   - **底层严禁缩水**：动笔前必须完整走完 [aesthetic-method.md](references/aesthetic-method.md) 的造型、多层材质碰撞、1–2 件高记忆点配饰符号（随实图与方案自由变化，禁止连续复用同一配饰）、微醺妆发细节、高级现场光比与拿捏气场——**绝不因为拍视频就把人物美感和氛围稀释成两句干瘪标签**；
   - **上层克制加动态**：在 95 分画面密度 100% 保留的前提下，再按 [video-method.md](references/video-method.md) 与 `scripts/pick_video_plan.py` 组织 **「随手拍」** 默认 8 秒的自然运镜（快甩／快扫或状态流行进／俯拍），动作描写服务画面目标。单镜用 `single-shot-prompt`，多镜用 `multi-shot-prompt`，按用户已定的拍法、镜数、时长和节奏执行。
4. **抖音公开过审与性感分寸（「两侧包稳有层次，中间留沟有张力」）**：乳头、乳晕、阴唇、穴口绝不出现也不透色；避开毫无设计感、大半个胸球快掉出来像只穿内衣的“胸快露光”廉价背心，但**绝不矫枉过正封死领口**——大方允许并鼓励用开衫半扣叠穿、方领／心形领／微 V 领／挂脖罩衫等有层次的设计自然秀出饱满事业线（乳沟）与锁骨，与修身紧裹款、露腰美腿款自由轮换；前置自拍持机手必留画外。
5. **0.5 秒强视觉钩子与活人微失控感（拒绝规矩模特照）**：大方向立住后必须补足信息流第一眼刹车点——① **必带 1 个高辨识度反差符号**（发箍、眼镜、立体玩偶手机壳、丝袜袜口勒肉边界、长美甲、夸张耳饰、choker 或反差撞色，禁止退回“纯白衬衫＋黑百褶”安全牌且不连续复用）；② **打破正面端坐平拍**，优先用极高俯拍、极低仰拍、对镜手机半遮脸、膝盖／手臂压近前景或手指轻勾衣摆／袜口的进行时微动作，保留“刚举起手机咔嚓一下”的松弛微失控感；③ **保留真实房间烟火气**（散落抱枕、床尾褶皱、镜边反光、椅角／衣架一角），不把室内抹成精装酒店样板房；④ **反测绘说明书写法**：禁写“约半米、左倾几度、一米处”等厘米／度数测绘词，把字数全砸在年轻清透妆发、时髦单品材质碰撞、冷暖光色反差和有钩子的眼神神态上。

---

## 参考文档与工具

| 文件 | 用途 |
|---|---|
| [references/aesthetic-method.md](references/aesthetic-method.md) | 图片导演手册：读图拆动机、卖点组合、全维度反向对齐、统一图片 Prompt 与 4 项核对 |
| [references/video-method.md](references/video-method.md) | 视频导演手册：三大反 AI 铁律、六维正交随手拍基因库、8 秒变速时间轴写法与 4 项视频核对 |
| [references/output-format.md](references/output-format.md) | 拍摄企划、参考分工、分张与分镜设计卡、Prompt 与成片的交付格式 |
| [scripts/pick_refs.py](scripts/pick_refs.py) | 默认四类实图成组取样，可按缺口定向筛选 |
| [scripts/pick_video_plan.py](scripts/pick_video_plan.py) | 视频用：同时抽取实图候选与 6 维正交「随手拍」动态基因组合卡 |
| [scripts/lint_prompt.py](scripts/lint_prompt.py) | 图片（默认）与视频（`--mode video`）提示词机械检查脚本 |
| [scripts/check_skill.py](scripts/check_skill.py) | 本 Skill 包版本一致性、文档链接、图库完整性与双脚本健康检查 |

## 交付

按用户请求从同一份记录提取拍摄企划、参考分工、分张与分镜设计卡、Prompt 与成片。只看方案时给前三部分。图片用 P 编号，视频用镜号或时间段关联参考、实际提交文本与成片验收。交付前读[输出格式](references/output-format.md)。
