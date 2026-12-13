# dy-girl

当前版本为 10.1.0。面向明确成年角色的抖音手机人像与随手拍视频。先读 [SKILL.md](SKILL.md) 和[执行卡](references/execution-core.md)。本地参考只供看图分析。用户的角色和实际生成结果保留在本地任务目录。

图片先从角色、展示意图和观看距离独立构思，按原流程学习六图，再由[综合导演](references/creative-direction.md)协调造型、表演、环境、摄影与手机真实感。用[提示词表达](references/prompt-writing.md)完整编排一次 MD 和 98 字段 JSON。固定正文和动作卡原件保持不变，五种拍法在输出时处理冲突。默认交提示词，图片开发验收或指定生图时由执行者按 flow-image 提交和[审片](references/generation-review.md)。包内脚本本身不联网。视频沿用[独立流程](references/video-method.md)。

Python 3.10+ 和 Pillow。运行以下检查。程序不能给出审美认可，也不能保证每次生成命中标杆。

```sh
python3 scripts/check_skill.py
python3 -m unittest discover -s scripts
```

[来源与版本记录](SOURCE.md) · [标准与案例](references/visual-benchmarks.md)
