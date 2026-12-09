# 多参数量化加速 V2 任务构造、生成与恢复

Agent 按任务指定时长、画幅、提示词、参考图和交付目录；至少一张图片，纯文生未验证。不将素材或凭据写入技能目录。

```bash
python3 "$SKILL_DIR/scripts/build_jobs.py" \
  --prompt-file /绝对路径/任务/prompt.txt --name shot01 \
  --seconds 15 --aspect 9:16 --quality 720P \
  --image /绝对路径/任务/人物.png --audio /绝对路径/任务/音色.wav \
  --output /绝对路径/任务/jobs.json
python3 "$SKILL_DIR/scripts/rh_minimax_h3.py" /绝对路径/任务/jobs.json \
  --output /绝对路径/任务/输出 --dry-run
python3 "$SKILL_DIR/scripts/rh_minimax_h3.py" /绝对路径/任务/jobs.json \
  --output /绝对路径/任务/输出
```

示例不规定所有任务的时长或画幅。构造器拒绝覆盖已有 jobs；dry-run 不上传、不提交、不验证线上节点或账户余额。

- `--quality 480P|720P|1080P` 分别设置 **0.5、1、2 MP**；默认 720P（1 MP）。这是用户指定的档位映射，实际输出宽高不一定是标准分辨率。也可 `--megapixels` 指定数值。默认 Plus；2 MP 及以上使用 Ultra，显式传入其他实例会拒绝。
- `--image` 重复 1–6 次，`--audio` 重复 0–3 次，`--video` 可指定 1 段参考视频并开启参考视频开关。单文件限 30 MB，按参数顺序绑定素材，按文件路径去重上传。
- `--lora-N-name`、`--lora-N-strength`（N=1–2）可覆盖应用的两组默认值。`--lora-trigger` 默认留空，按任务填写。旧调用中的 `--lora-3-strength 0` 和 `--lora-4-strength 0` 可继续使用，构造器会省略已不存在的槽位。
- 默认 `--output-format video`；`zip` 对应 `199/value=true`，ZIP 输出仍待实测。
- `--auto-prompt true|false` 控制自动提示词，默认为 `true`。其他可用参数见[节点映射](api.md)。

第 2、3 张参考图槽空置时提交 `None`，以清除应用示例图。其他空可选素材槽省略。小白版 V2 的历史 jobs 须用当前构造器重建，已有 taskId 可直接恢复。

`<name>_submitting.json` 保存不含 Key 的请求与状态，`<name>_<taskId>.json` 保存状态、usage 和结果检查。平台返回 `803` 且无 taskId 时回执为 `REJECTED`，先按节点错误修正参数。提交结果不明时先查平台。已有 taskId 用以下命令恢复查询和下载。

```bash
python3 "$SKILL_DIR/scripts/rh_minimax_h3.py" --resume TASK_ID \
  --name 原任务名 --output /绝对路径/原输出目录
```

其他应用的历史任务可恢复，但其他应用 ID 和缺 appId 的 jobs 拒绝提交；查询恢复与当前应用选择相互独立。
