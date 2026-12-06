# 来源记录

- skill: `dy-girl`
- kind: `local`
- status: `confirmed`
- source: 2026-12-02 本地原创建立，开发目录为 `skills/director/dy-girl`。
- version: 3.0.0
- author: 用户确定创作方向并提供参考，Codex 辅助编写。
- license: unknown；随包参考未附统一许可。
- collected_at: unknown；参考图来自本机提供的样本和两套同级参考库。
- recorded_at: `2026-12-06`
- evidence: [包版本](package.json)及 [209 张图库来源清单](assets/references/manifest.json)。清单保留每张图的来源标识和哈希。

## 版本记录

- 2026-12-06，v3.0.0 **抖音擦边女主播核心体系大升级（3 大张力内核 ＋ 7 项工程升级）**：
  - 融入 **3 大张力内核**（破墙拿捏与“差一点”POV、真实织物受力肉感与体温、私密领地窥视微失控）；
  - 为 209 张图补全 `visual.editorial`（开放广谱抖音人设 `vibe`、20+ 强张力 `hook`、`palette_family`），新增 `references/vibe-and-hooks.md`；`pick_refs.py` 与 `pick_video_plan.py` 支持 `--vibe`、`--hook`、`--palette`、`--vocabulary` 与 `--avoid-recent`；
  - 新增 `references/douyin-rhythm.md`（9:16 抖音 UI 安全区与图文/视频双节奏）、`references/lighting-finish-recipes.md`（8 套抖音物理光影与氛围配方）、`references/color-order.md`（跨维度色盘与防低俗雷区）、`references/troubleshooting.md`（双端过审排雷与翻车直修处方）；
  - 新增 `scripts/history_memory.py`（全局跨会话记忆 `~/.agents/state/dy-girl/history.json`，不污染仓库，图文与视频统一去重）；
  - 图片 Prompt 建议篇幅放宽至中文 `220–750` 字／英文 `120–420` 词，视频同步扩容，`lint_prompt.py` 增加色彩秩序与真实肉感提醒，`check_skill.py` 强制校验 209 张图全量 `editorial` 与新文档，并新增行为单元测试 `scripts/test_dy_girl_v3.py`。本版完成脚本、包校验与自动化行为单测，未执行实际生图/生视频审美测试。

- 2026-12-05，v2.7.0 八维扩展抽图。首轮按八个视觉维度各抽一张，通常共 8 张且组内去重。逐张看完候选原图后再定画面目标，并按实际强项跨维度组合或淘汰；定向补图可指定单个维度。

- 2026-12-04，v2.6.0 **上游取材去标签锚定＋下游信息密度升级**：明确 `scripts/pick_refs.py` 只做随机挑选候选、不做最终参考分工，AI 开图后按每张图最出彩的强项自主重分工（允许换维度、一图担多维、淘汰弱图、缺口补查并作为灵感源延伸）；同步在 `SKILL.md` 新增「0.5 秒强视觉钩子与活人微失控感」及画面信息密度四件套，并升级 `scripts/lint_prompt.py` 图片模式加入材质对比、强钩子符号、手部微动作与机位压迫提醒。

- 2026-12-04，v2.5.0 已指定的拍法优先，单镜和多镜使用各自提示词模板。图片 Prompt 采用统一篇幅及字段顺序。抽图按状态标记缺口，提示词检查支持他拍高机位及无附件的有效视频模板。

  - v2.4.0（2026-12-04）图片与视频在零输入时按环境、造型、姿态表情和光影质感一次抽取不同参考。看整组后确定拍法与画面目标。图库可按职责、关键词或原池定向取样，视频同时保留动态候选。

  - v2.3.0（2026-12-04）接入统一的企划、参考分工、分张与分镜设计卡、Prompt 与成片格式。沿同一编号记录逐张或逐镜的目标与兑现。
  - v2.2.1（2026-12-04）改为按缺口逐张取图。显式批量参数沿用每池数量，视频可仅返回动态方案。

  - v2.2.0（2026-12-04）按产物和输入条件接入定向取材或抽样，图片与视频共用设计记录，逐张或逐时段核对参考、最终 Prompt 和成片证据。
  - v2.1.0（2026-12-03）：拓展抖音「随手拍」短视频导演体系——新增 `references/video-method.md`（三大反 AI 底层铁律、六维正交随手拍基因库、抖音过审层次穿搭标准与 8 秒变速时间轴组织法）、新增 `scripts/pick_video_plan.py` 正交动态方案抽签器，并升级 `scripts/lint_prompt.py --mode video` 支持「随手拍」关键词、慢动作禁词与变速时间轴检查。
  - v2.0.0（2026-12-02）：系统升级为「意图驱动的擦边导演体系（Intent-Driven Alluring Direction）」——新增读图拆动机、动笔前锁定本组与逐张勾人目的（单点／多点组合）、全维度反向对齐表与 4 项硬核对；去除所有具体单品与默认光色模板。
  - v1.0.0（2026-12-02）：初版建立，完成独立 160 张精选图库、自包含脚本与基础 7 槽位公式。
