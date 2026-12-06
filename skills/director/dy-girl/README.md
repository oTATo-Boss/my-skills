# dy-girl

抖音高颜值美女手机人像与随手拍视频导演 Skill，当前版本为 3.0.0。

## 定位与职责

- 专注 **抖音 9:16 竖版不露点手机人像与随手拍短视频**，以**「意图驱动（Intent-Driven）＋ 活人感正交生长」**为核心原则：
  - **图片**：看实图拆动机 → 定勾人目的 → 全维度反向对齐 → 统一高密度图片 Prompt；
  - **视频**：显式锚定「随手拍」，以 8 秒正常 1 倍速变速律动（0–1.5s 甩镜／快扫／走动破冰 → 中段利落生活小动作 → 结尾微情绪钩子）结合六维正交基因库（开场、运镜、五大空间光影、姿态小动作、微表情钩子、过审层次穿搭），彻底告别慢动作假感与单一模板化。
- 彻底与中推露点福利姬 `x-girl` 解耦，也不照搬小红书 `xhs-girl` 套路；保持通用性，不绑定单一角色或固定单品。
- **完全自包含独立图库**：自带 `assets/references/`（209 张人工精选竖版实图＋完整八维视觉标注 `manifest.json`），零跨 Skill 依赖。

图片与视频使用统一的[输出格式](references/output-format.md)。先看已有参考。零输入首轮按八维各抽一张候选原图，逐张看完再决定怎么组合，有明确缺口时定向补看，并用[同一份内部记录](references/aesthetic-method.md#七目标设计与验收记录)贯通画面目标、设计决定、Prompt 和成片核对。

## 目录结构

```text
dy-girl/
├── SKILL.md                      # 入口、图片与视频双路径导航及第一原则
├── package.json                  # 包元数据（v3.0.0）
├── README.md                     # 本说明
├── SOURCE.md                     # 来源与版本记录
├── assets/
│   └── references/               # 209 张独立精选图库与 manifest.json（含八维+editorial）
├── references/
│   ├── output-format.md          # 企划、参考分工、设计卡与 Prompt 及成片
│   ├── aesthetic-method.md       # 图片方法论：3 大张力内核、读图拆动机、全维度对齐与 4 项核对
│   ├── video-method.md           # 视频方法论：五大反 AI 铁律、六维正交随手拍基因库与 8 秒变速写法
│   ├── vibe-and-hooks.md         # 抖音垂类人设谱系、20+ 强张力钩子与多钩子接力
│   ├── douyin-rhythm.md          # 抖音 9:16 UI 安全区与图文/视频双节奏
│   ├── lighting-finish-recipes.md # 8 套抖音物理光影与氛围质感配方
│   ├── color-order.md            # 跨维度色盘秩序与防低俗材质雷区
│   └── troubleshooting.md        # 图文+视频双端过审排雷与翻车直修处方
└── scripts/
    ├── pick_refs.py              # 图片用：八维抽图 + vibe/hook/palette 检索与跨会话避重
    ├── pick_video_plan.py        # 视频用：实图候选 ＋ 六维正交随手拍动态基因抽签脚本
    ├── history_memory.py         # 全局跨会话出片记忆（图文+视频统一去重）
    ├── lint_prompt.py            # 图片（默认）与视频（--mode video）提示词机械检查脚本
    └── check_skill.py            # 包一致性、图库完整性与脚本健康检查
```
