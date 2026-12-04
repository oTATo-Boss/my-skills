# 来源记录

- skill: `dy-girl`
- kind: `local`
- status: `confirmed`
- source: 2026-12-02 本地原创建立，开发目录为 `skills/director/dy-girl`。
- version: 2.3.0
- author: 用户确定创作方向并提供参考，Codex 辅助编写。
- license: unknown；随包参考未附统一许可。
- collected_at: unknown；参考图来自本机提供的样本和两套同级参考库。
- recorded_at: `2026-12-04`
- evidence: [包版本](package.json)及 [209 张图库来源清单](assets/references/manifest.json)。清单保留每张图的来源标识和哈希。

## 版本记录

  - v2.3.0（2026-12-04）接入统一的企划、参考分工、分张与分镜设计卡、Prompt 与成片格式。沿同一编号记录逐张或逐镜的目标与兑现。
  - v2.2.1（2026-12-04）改为按缺口逐张取图。显式批量参数沿用每池数量，视频可仅返回动态方案。

  - v2.2.0（2026-12-04）按产物和输入条件接入定向取材或抽样，图片与视频共用设计记录，逐张或逐时段核对参考、最终 Prompt 和成片证据。
  - v2.1.0（2026-12-03）：拓展抖音「随手拍」短视频导演体系——新增 `references/video-method.md`（三大反 AI 底层铁律、六维正交随手拍基因库、抖音过审层次穿搭标准与 8 秒变速时间轴组织法）、新增 `scripts/pick_video_plan.py` 正交动态方案抽签器，并升级 `scripts/lint_prompt.py --mode video` 支持「随手拍」关键词、慢动作禁词与变速时间轴检查。
  - v2.0.0（2026-12-02）：系统升级为「意图驱动的擦边导演体系（Intent-Driven Alluring Direction）」——新增读图拆动机、动笔前锁定本组与逐张勾人目的（单点／多点组合）、全维度反向对齐表与 4 项硬核对；去除所有具体单品与默认光色模板。
  - v1.0.0（2026-12-02）：初版建立，完成独立 160 张精选图库、自包含脚本与基础 7 槽位公式。
