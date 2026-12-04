---
name: dy-girl
description: "Use to design Douyin high-aesthetic alluring sister phone self-shots (9:16 vertical, safe/non-explicit) for both images and candid short videos. Built around an intent-driven director loop with a 209-image standalone library, a 6-axis orthogonal candid-video engine (fast whip/sweep openings, varied spaces/moods, 8s 1x pacing, zero slow-mo), and prompt linting."
metadata:
  version: "2.1.0"
---

# 抖音高颜值美女手机自拍与随手拍视频导演（v2.1.0）

专为**抖音 9:16 竖版不露点美女图片与随手拍短视频**打造的意图驱动型导演 Skill。

擦边的核心不是“随机拼凑好看的元素”或“站军姿慢动作演戏”，而是**有明确目的地制造性张力、真实活人感与情绪钩子**。拥有独立精选自有图库（`assets/references/`，共 209 张人工精选竖版实图，含完整八维视觉标注），零跨 Skill 依赖。中文为默认语言。

---

## 按任务类型直达对应导演路径

| 目标产物 | 核心参考手册 | 取材／抽签脚本 | 提交前机械检查 |
|---|---|---|---|
| **抖音 9:16 图片（单张／组图）** | [references/aesthetic-method.md](references/aesthetic-method.md) | `python3 scripts/pick_refs.py` | `python3 scripts/lint_prompt.py prompt.txt` |
| **抖音 9:16 随手拍短视频（默认 8 秒）** | **先读 [aesthetic-method.md](references/aesthetic-method.md) 打满 95 分造型与氛围地基，再叠加 [video-method.md](references/video-method.md) 动态层** | `python3 scripts/pick_video_plan.py` | `python3 scripts/lint_prompt.py --mode video prompt.txt` |

---

## 第一原则：先美到绝、再擦边、再动起来（拒绝稀释美学）

1. **读参考图先拆「为什么这么拍」**：打开实图后先拆解它**靠什么让人一眼惊艳并起反应**——剪裁、多层材质对比、反差配饰、肢体重心、机位高低、画框裁切与现场光影是如何合谋把高级感与诱惑点同时推到极致的。
2. **图片路径（静态极值）**：锁定本组与逐张勾人目的，按 [aesthetic-method.md](references/aesthetic-method.md) 七槽位写 220–480 字高密度自然语言提示词，顺着选中实图原本的真实房间与现场光无损放大。
3. **视频路径（「95 分图片美学地基 × 8 秒随手拍动态」叠加，绝不二选一）**：
   - **底层严禁缩水**：动笔前必须完整走完 [aesthetic-method.md](references/aesthetic-method.md) 的造型、多层材质碰撞、1–2 件高记忆点配饰符号（随实图与方案自由变化，禁止连续复用同一配饰）、微醺妆发细节、高级现场光比与拿捏气场——**绝不因为拍视频就把人物美感和氛围稀释成两句干瘪标签**；
   - **上层克制加动态**：在 95 分画面密度 100% 保留的前提下，再按 [video-method.md](references/video-method.md) 与 `scripts/pick_video_plan.py` 叠加 **「随手拍」** 8 秒正常 1 倍速自然运镜（快甩／快扫或状态流行进／俯拍），动作描写精炼不喧宾夺主，严禁慢动作与滑轨匀速平推。
4. **抖音公开过审与性感分寸（「两侧包稳有层次，中间留沟有张力」）**：乳头、乳晕、阴唇、穴口绝不出现也不透色；避开毫无设计感、大半个胸球快掉出来像只穿内衣的“胸快露光”廉价背心，但**绝不矫枉过正封死领口**——大方允许并鼓励用开衫半扣叠穿、方领／心形领／微 V 领／挂脖罩衫等有层次的设计自然秀出饱满事业线（乳沟）与锁骨，与修身紧裹款、露腰美腿款自由轮换；前置自拍持机手必留画外。

---

## 参考文档与工具

| 文件 | 用途 |
|---|---|
| [references/aesthetic-method.md](references/aesthetic-method.md) | 图片导演手册：读图拆动机、卖点组合、全维度反向对齐、7 槽位公式与 4 项硬核对 |
| [references/video-method.md](references/video-method.md) | 视频导演手册：三大反 AI 铁律、六维正交随手拍基因库、8 秒变速时间轴写法与 4 项视频核对 |
| [scripts/pick_refs.py](scripts/pick_refs.py) | 图片用：自有 209 张图库均匀多候选检索脚本 |
| [scripts/pick_video_plan.py](scripts/pick_video_plan.py) | 视频用：同时抽取实图候选与 6 维正交「随手拍」动态基因组合卡 |
| [scripts/lint_prompt.py](scripts/lint_prompt.py) | 图片（默认）与视频（`--mode video`）提示词机械检查脚本 |
| [scripts/check_skill.py](scripts/check_skill.py) | 本 Skill 包版本一致性、文档链接、图库完整性与双脚本健康检查 |
