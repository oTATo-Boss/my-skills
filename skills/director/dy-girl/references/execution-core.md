# 执行卡（v11.0.0）

在 `dy-girl` 包根目录执行（Python 3.10+，附件近似比对需 Pillow）。`$TASK` 为本次任务目录绝对路径。

## 1. 查记忆并抽图

```sh
python3 scripts/history_memory.py recent --limit 5
python3 scripts/compile_prompt.py draw --blind --mode image --session "$TASK" --avoid-recent 3
```

- 抽图默认从 168 张精选图库全库均匀抽 6 张候选（已移除旧 S 池亮房偏置，自动避开近期用过的图）。可用 `--query`、`--vibe`、`--hook`、`--palette` 表达偏好，`--exclude` 排除指定编号。
- 用看图工具亲眼打开候选原图比较，优中选优挑出 **1–2 张最辣最色、最显胸腰腿张力的主图**（不要把主图的高尺度服装和姿势改保守，也不强行把 6 张全缝进同一张成片）。

## 2. 写精简观察并解锁

在 `$TASK/观察.json` 中，为选中的主图（至少 1 张，建议 1–3 张）写清两件事：**看到了什么 + 它为什么勾人**（每张至少 10 个有效汉字）：

```json
{
  "hero_refs": ["D054"],
  "observations": {
    "D054": "低角度暗调石材矮台侧倚，近腿斜伸占满左下角，头顶近光打亮肩胸与冷白长腿，靠纵深腿线与暗底高反差抓人。"
  }
}
```

运行解锁，生成轻量 `$TASK/设计卡.json`：

```sh
python3 scripts/compile_prompt.py unlock --session "$TASK"
```

## 3. 填写设计卡与 20 字段动作卡

在 `$TASK/设计卡.json` 中填写：
- `shooting_mode`：整组唯一拍法（`对镜自拍` / `前置自拍` / `固定支架` / `后置自拍` / `他拍`；按调用方要求约束，抖音号默认只选前三种本人自拍）。
- `alluring_intent`：本组核心擦边意图。
- `profile_prompt`：根据角色身份图如实填写的面部、发色与体态锚点。
- `reference_rules`：用户实际附带的参考图职责列表（按附件顺序，无附件填 `[]`）。
- `shots`：默认 3 张（`P01`、`P02`、`P03`，可按需增减），每张填 `id`、`hook`（一句话区分卖点）以及完整的 **20 字段 `action_json`**（见 [mode_template.json](../templates/mode_template.json)）。
  - **防偷懒硬规则**：20 个字段全部必填、禁止留空或占位符、禁止写“同上”，每项都要用具体感官词写实画面。
  - **组内差异**：同一种拍法下，靠站/坐/蹲/半躺重心、正侧角度或远近裁切拉开大轮廓变化，每张都能独立作封面。

## 4. 编译校验与写回记忆

```sh
python3 scripts/compile_prompt.py compile_and_lint --session "$TASK" --attachment "$ROLE"
```

- 每个真实用户附件重复传一次 `--attachment`（无附件省略）。脚本自动执行：
  1. **防库图误传拦截**：比对附件 SHA256 与 `luma16` 近似指纹，命中内置 168 张图库立即报错拦截。
  2. **20 字段防偷懒校验**：缺字段、空值、占位符、字数敷衍或拍法冲突立即报错。
  3. **成稿编译与避雷检查**：输出精简高密度的 `P01.md`、`P02.md`、`P03.md`（每份约 2KB），并自动跑 `lint_prompt.py` 拦截棚拍词、假长臂、空泛词及“厚实内衬/无走光/严密遮挡”等自我阉割词。
- 打开编译后的 `P01.md` 等人工核对一遍，确认有 100 分冲击力后再提交生图。
- 完成后记录防重记忆：

```sh
python3 scripts/history_memory.py record --media image --theme "本次主题名" --refs D054 ...
```
