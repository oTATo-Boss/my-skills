# 视频执行卡（独立于图片 20 字段模板）

1. 先读 [导演心法与审美标准](aesthetic-core.md)，明确本条视频的「第一眼主卖点」与起止动作。
2. 在包根目录抽图与动态方案：

```sh
python3 scripts/history_memory.py recent --limit 5
python3 scripts/compile_prompt.py draw --blind --mode video --session "$TASK" --avoid-recent 3
```

3. 打开选中的参考原图，在 `$TASK/观察.json` 填写 `hero_refs` 与 `observations` 后运行 `unlock`：

```sh
python3 scripts/compile_prompt.py unlock --session "$TASK"
```

4. 在 `$TASK/设计卡.json` 为每条 `V01` 填满七槽 `slots`（`opening`、`pose`、`wear`、`styling`、`expression`、`light`、`background`，背景不超过总字数 18%）与带时间轴（如 `0–4秒`、`4–8秒`）的 `video_prompt`：
   - 单镜格式：`【视频梗概】` → `【参考素材】` → `【内容】`（含“随手拍”与时间轴）。
   - 多镜格式：`【视频梗概】` → `【影片质感】` → `【素材锁定】` → `【分镜】`（逐镜标号与起止秒数）。
5. 编译校验并写回记忆：

```sh
python3 scripts/compile_prompt.py compile_and_lint --session "$TASK" --attachment "$ROLE"
python3 scripts/history_memory.py record --media video --theme "本次视频主题" --refs ...
```
