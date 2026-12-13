# 执行卡

图片的自由方案先完成真实的三案比较。定向保留具体限定，单变量开发复测在测试方向写明原方案、保持项与唯一研究问题。沿用原卡，不得把「摄影质量」当作省略方案比较的理由。生成方案的脚本不得自动填“通过”、清空否决或把选择理由复制成审美依据。先独立读完设计和实际成稿，明确看到的风险与舍弃的关系，再手动记录真实结论。执行指令须同时出现拍法、主视觉和上下边界，核对最终提交文件中的实际文字。

在本包根目录执行，Python 3.10+，附件近似比对需要 Pillow。TASK 为新的绝对工作目录。图片默认 image，视频以 video 替换。保持已交付成稿和原始回执。

## 选图与解锁

```sh
python3 scripts/history_memory.py recent --limit 5
python3 scripts/compile_prompt.py draw --blind --mode image --session "$TASK" --avoid-recent 3
```

独立多张用 --exclude 后接本批已用编号。明确校准或指定本地主导图时才用 --anchor D054 等固定动作机位槽，仍只取六张。默认不设主图编号。不能用 --anchor 绕开排除项。场景从 S 池取，其他维度按真实可见性取。--query、--vibe、--hook、--palette 只作偏好。

依抽图.json 的 file 顺序打开六张实图，按[逐图学习](reference-learning.md)填写观察.json 的 observations。图片每图六项，视频每图一条观察。每条可见事实至少十二个汉字，避免重复，然后解锁。

```sh
python3 scripts/compile_prompt.py unlock --session "$TASK"
```

保留设计卡.json 的会话、顺序与 observations 副本。写 vibe、alluring_intent、palette_4layer、lighting_recipe。每张 P01 或每条 V01 顺序编号。shots 每项写不同 hook、framing_angle、至少八字的 quote_in_prompt，以及同源 pose_camera 的 ref、pose_quote 和 camera_quote。六行 contributions 保留 id、role、observed。每图 quote_in_prompt 至少六个有效字，摘自实际内容，不能相同或互为子串。不同张用不同摘句时以成片编号为键。每份成稿用齐六图。

## 图片

1. 写 shooting_mode、profile_prompt、reference_rules 和 identity_refs。角色附件从 1 编号，只有非身份素材填 []，无图不编造图号。每条职责对应一份实际用户附件。一张多视图板只附一次。
2. brief 默认探索，三个候选逐项填写。定向只保留一案，侧重改定向。用户限定仅写真实要求，包括“不露脸”等短句。开发定向测试没有用户限定时，另填 brief.测试方向。候选第一项主次关系逐字写入 P01 的 frame.主视觉。候选第一项为胜者。比较展示范围、主次关系、覆盖方式与五项可见设计，写角色取舍、选择理由及实际命中的否决项，未命中填空数组。按[导演取舍](creative-direction.md)复核。
3. direction 写造型图、表现图、主导图、预期、反差、表达、保留关系与四处落点。frame 按实际范围选露脸、局部、不露脸。主视觉写可见轮廓关系，上界与下界写切到哪里，持机关系写拍摄者和设备，同源保留写姿态核心，身份线索写保留下来的特征。执行草案预检。
4. 保留[完整动作卡](../templates/mode_template.json)的八模块与全部 98 个末级字段。剪裁、身形、动作、神态、氛围原句分别进入衣物、版型或受力、骨架、人物表现和光影。画外时神态可以写肩手状态与不可见原因。vibe、alluring_intent、反差、hook 分别进气质与表情基调、直观视觉情绪、故事悬念与张力、关键词。后续组图用画面变化调整身形、动作、神态和氛围。
5. 执行指令写实际拍法。frame 主视觉同时进入执行指令、整体视觉与视觉重心分布。上下界写入人物相对裁切，持机关系写进拍摄方式。同源保留和姿态落点写进 pose_quote，机位落点进 camera_quote。造型、姿态、表现原句在各自对应字段落地。主图承担多项时分开检查各项原句。
6. 写每图 retention、review 的造型、轮廓、表现、构图原句、去掉后损失、否决项与判定。逐条做[审美检查](aesthetic-review.md)，未命中否决项且成稿通过才写通过。正式预检锁住全卡，改任何字段都须重审。

```sh
python3 scripts/compile_prompt.py preflight --draft --session "$TASK"
# 填完动作卡并复核后
python3 scripts/compile_prompt.py preflight --session "$TASK"
```

仅换角色时在原会话保留旧设计卡和输出，保持附件职责不变。原先无身份图时可在末尾追加一张，职责固定写“只参考成年角色身份与体态，沿用原稿全部创作决定”。先生成新卡副本，用以下命令逐项检查，再对新卡运行预检。保留原版后把新卡放入该会话的设计卡.json，原 P01.md 等移到本地原稿子目录防止冲突。禁止拿换角覆盖原稿。

```sh
python3 scripts/compile_prompt.py identity_diff "$TASK/原稿/设计卡.json" "$TASK/设计卡.json"
```

## 视频

解锁后根据动态候选定时段，不运行图片预检。各条 shots 的 slots 完整填写 opening、pose、wear、styling、expression、light、background，依次写开场、支点、穿法与受力、两处妆发或配饰细节、可见表演或画外依据、光向与阴影、简短环境。背景不超过七槽总字数的 18%。video_prompt 按[视频格式](output-format.md)保留七槽逐字原句，按时段记录同源机位和动作。多镜按切点逐段核对，整条 V 文件须有时间轴。

## 提交核对

```sh
python3 scripts/compile_prompt.py compile_and_lint --session "$TASK" --attachment "$ROLE"
```

每个真实用户附件按提交顺序重复 --attachment，无附件省略。图库路径、哈希和本包近似指纹命中即拦截。近似检查只辅助识别常见重编码、缩放和镜像，无法判定所有裁剪、拼图或变体，必须人工核对来源。每个用户素材均有明确职责，Flow 实际 --ref 与清单一致。

打开 P01.md 等核对完整正文、对应拍法、六图 trace 与原句。原始模板不变，输出按拍法调整第 3 节和必要的相机冲突语句。旧成稿可读，旧设计卡不能冒充新会话。视频打开 V01.txt 等核对镜头与来源。按入口交付或继续实测，完成后通过 history_memory.py record 记录主题与实际来源，避免近期重复。

仅在指定复拍或局部修改时免新抽图。保留原图依据，仍填完整模板，用 image_prompt.mode_template 取得对应拍法的正文并替换四个占位，执行 python3 scripts/lint_prompt.py P01.md 检查。此检查只验证成稿，不声称完成新创作六图流程。
