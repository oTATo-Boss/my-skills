# dy-girl

抖音成年女性反差时尚人像与手机短视频导演，当前版本为 8.0.0。

先读 [SKILL.md](SKILL.md)。[核心手册](references/aesthetic-method.md)讲人物态度和造型，[六图学习](references/reference-learning.md)区分主导与补充，[导演取舍](references/creative-direction.md)把设计落实到同一画框。按[执行卡](references/execution-core.md)操作。图库 147 张，只供本地观察，不上传。

图片在独立目录依次执行 draw、unlock、preflight、compile_and_lint，各步骤之间按[必读顺序](SKILL.md#图片创作必读资料与执行顺序)完成观察、创作、填卡和[逐张审美复核](references/aesthetic-review.md)。交付每张完整 Markdown 内嵌 98 字段 JSON。默认不生成、不发布。对镜、前摄等非他拍保持原模板，在执行指令交代实际拍法。[分级案例](references/examples/README.md)区分用户认可、实际失败和未验证草案。

旧版已交付的 Markdown 继续可用。v8 图片比较三个完整方案，逐一安排服装剪裁、身形、动作、神态和[现场氛围](references/atmosphere.md)。定向只做一项。四条意图与五项可见设计均追溯到动作卡原句。旧设计卡不能直接用作 v8 预检，需保留旧稿并按执行卡另建新会话。视频仍用[时间轴与七槽](references/video-method.md)，无图片预检。历史窗边样例仅作脚本回归数据。

在包根目录离线验证。

```sh
python3 scripts/check_skill.py
python3 -m unittest discover -s scripts -p 'test_*.py'
```

包内脚本不调用生成服务。[来源与版本](SOURCE.md)。
