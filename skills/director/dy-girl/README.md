# dy-girl

抖音成年女性手机人像与短视频独立导演 Skill。当前版本为 14.0.0。

## 核心特点

- [图片执行卡](references/execution-core.md)先逐图赏析，再按美感和兼容性取材。允许同类贡献，保留相容图局部补抽，每张成稿都保留六图可见贡献。动作与机位同源。支持一份设计卡内多姿态、不同自拍视点和神态。
- [服装参考与设计](references/aesthetic-core.md#4-服装参考与设计)覆盖十二个观察角度。图片默认原款，改动按用户原话逐项记录，解锁时直接填入 20 栏中的 13 栏。旧图片会话按执行卡保留抽图重新解锁。
- 编译检查与成图对照分开。实际生成后按图对照六个来源，记录机位、姿态、神态、穿搭与光线，运行 `review` 核对记录。实际审美由看图者判断。
- 内置 317 张参考，保留跨会话防重、附件哈希和近似指纹检查。视频沿用七槽和时间轴。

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
    ├── compile_prompt.py         # 抽图、赏析、取舍、解锁、防误传、编译与校验统一入口
    ├── six_sources.py           # 六图分工与正文落点
    ├── test_six_sources.py      # 同组变化与逐图贡献回归
    ├── reference_lock.py         # 原图观察与动作卡字段绑定
    ├── image_prompt.py           # 20 字段 JSON 校验与模板渲染
    ├── lint_prompt.py            # 成稿避雷与防偷懒检查
    ├── pick_refs.py              # 317 张图库检索与抽样
    ├── pick_video_plan.py        # 视频动态方案检索
    ├── history_memory.py         # 跨会话防重记忆
    ├── test_reference.py         # 机位、原款与成图验收回归
    ├── test_wardrobe.py          # 服装来源与跨镜头一致性回归
    └── check_skill.py            # 包一致性与端到端冒烟自检
```

## 快速校验

```sh
python3 -B scripts/check_skill.py
python3 -B -m unittest discover -s scripts -p 'test_*.py'
```
