# dy-girl

抖音成年女性手机人像与短视频独立导演 Skill。当前版本为 11.1.0。

## 核心特点

- [服装参考与设计](references/aesthetic-core.md#4-服装参考与设计)覆盖十二个观察角度。原款、局部调整、自主设计分开处理。图片与视频都在解锁前填写 [wardrobe](references/execution-core.md#服装记录)，逐张核对稳定特征，观察记录不会拼进成稿。已解锁的 v11.0 会话可以沿用，新解锁需要服装记录。

- **极简高执行力结构**：仅 3 份核心文档（[导演心法与审美标准](references/aesthetic-core.md)、[执行卡](references/execution-core.md)、[视频执行卡](references/video-core.md)），让 Agent 把 90% 的注意力放在画面张力与审美，而不是应付繁琐表单。
- **20 字段纯画面硬核 JSON 动作卡**：用 20 个零废话必填画面字段防止 AI 偷懒，同时砍掉冗余模板头与 98 字段噪声，单张成稿精简至约 2KB，把生图模型注意力 100% 锁在材质对比、配饰反差、曲线受力、拿捏眼神与暗调光比上。
- **完全自包含 317 张精选图库**：自带 `assets/references/` 与 `manifest.json`（全库均匀抽样，已移除旧 S 池亮房偏置），内置 SHA256 + `luma16` 近似指纹拦截，严防库图误传给生图工具。
- **跨会话防重与拍法轮换**：`scripts/history_memory.py` 自动记录近期用过的图库编号、主题与 `shooting_mode`，避免连续撞图或连续撞对镜自拍。
- **图片与视频双模式解耦**：图片走 20 字段硬核 JSON，视频走独立七槽与时间轴流程。

## 目录结构

```text
dy-girl/
├── SKILL.md                      # 唯一入口
├── package.json                  # 版本元数据
├── README.md                     # 包说明
├── SOURCE.md                     # 来源与版本变更记录
├── assets/
│   └── references/               # 317 张独立精选图库与 manifest.json
├── references/
│   ├── aesthetic-core.md         # 导演心法与审美标准
│   ├── execution-core.md         # 图片执行卡与 CLI 用法
│   └── video-core.md             # 视频执行卡
├── templates/
│   ├── prompt_template.md        # 精简无毒成稿模板
│   └── mode_template.json        # 20 字段纯画面硬核 JSON 动作卡
└── scripts/
    ├── compile_prompt.py         # 抽图、解锁、防误传、编译与校验统一入口
    ├── image_prompt.py           # 20 字段 JSON 校验与模板渲染
    ├── lint_prompt.py            # 成稿避雷与防偷懒检查
    ├── pick_refs.py              # 317 张图库检索与抽样
    ├── pick_video_plan.py        # 视频动态方案检索
    ├── history_memory.py         # 跨会话防重记忆
    ├── test_wardrobe.py          # 服装来源与跨镜头一致性回归
    └── check_skill.py            # 包一致性与端到端冒烟自检
```

## 快速校验

```sh
python3 -B scripts/check_skill.py
python3 -B scripts/test_wardrobe.py
```
