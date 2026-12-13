# 视频执行卡（独立于图片 20 字段模板）

1. 先读 [导演心法与审美标准](aesthetic-core.md)，明确本条视频的「第一眼主卖点」与起止动作。
2. 在包根目录抽图与动态方案：

```sh
python3 scripts/history_memory.py recent --limit 5
python3 scripts/compile_prompt.py draw --blind --mode video --session "$TASK" --avoid-recent 3
```

3. 逐张打开候选与指定服装原图，在 `$TASK/观察.json` 填写 `hero_refs`、`observations` 和 [服装记录](execution-core.md#服装记录) `wardrobe` 后运行 `unlock`：

```sh
python3 scripts/compile_prompt.py unlock --session "$TASK"
```

4. 在 `$TASK/设计卡.json` 为每条 `V01` 填满七槽 `slots`（`opening`、`pose`、`wear`、`styling`、`expression`、`light`、`background`，背景不超过总字数 18%）与带时间轴（如 `0–4秒`、`4–8秒`）的 `video_prompt`：
   - 按[服装参考与设计](aesthetic-core.md#4-服装参考与设计)把保留短语原词写入 `wear` 或 `styling` 并落在视频正文。穿搭槽交代衣服色款、面料、裁剪、层次与鞋袜，造型槽交代五金、配饰及落点。时间轴写起始穿法、动作造成的牵拉或堆褶、饰物惯性和停稳后的状态。逐镜检查领口、门襟、扣件数量、配色与叠穿关系连续，不能转身换料或凭空多出饰物。
   - 单镜格式：`【视频梗概】` → `【参考素材】` → `【内容】`（含“随手拍”与时间轴）。
   - 多镜格式：`【视频梗概】` → `【影片质感】` → `【素材锁定】` → `【分镜】`（逐镜标号与起止秒数）。
5. 编译校验并写回记忆：

```sh
python3 scripts/compile_prompt.py compile_and_lint --session "$TASK" --attachment "$ROLE"
python3 scripts/history_memory.py record --media video --theme "本次视频主题" --refs ...
```
