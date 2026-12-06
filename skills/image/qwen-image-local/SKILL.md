---
name: qwen-image-local
description: 用本机 Qwen Image 2.1 Turbo 8-bit 的 h3-image-mlx 后端按顺序做多图参考编辑，输出 PNG。适用于用户指定本地 Qwen、多图参考，或要求用不同附件分别控制主体、配色、风格和构图的本地 Qwen 任务。
metadata:
  version: "1.0.0"
---

# 本机 Qwen 多图参考编辑

使用独立环境的 `.venv/bin/h3-image-mlx` 和 `--model qwen-image-2.1-turbo`。默认运行目录为 `~/Desktop/AI/model/qwen image 2.1`，可通过 `QWEN_IMAGE_LOCAL_ROOT` 指向迁移后的目录。模型为 `ddalcu/Qwen-Image-2.1-Turbo-MLX-Serve-8bit`，`--models` 直接指向含 `model_index.json` 的原始权重目录。可以用 `QWEN_IMAGE_LOCAL_MODELS` 指定同一模型的已有副本。

## 组织参考图

- 按用户给定的次序传入 2–10 张参考图，每张各用一个 `--reference`。CLI 接受 PNG、JPEG、WebP。提示词中的 `<image1>`、`<image2>` 按传入顺序从 1 编号。
- 交代每张图贡献什么，以及主体、构图或局部细节中要保留什么。用户未指定分工时，根据图的内容和任务指定角色，例如保留 `<image1>` 的主体，从 `<image2>` 借用颜色与材质。保留用户给出的原提示词和精确文案。 关键配色可在同一句里写明参考图、部位和色名，例如眼睛用 `<image2>` 的青绿色。

## 运行

先确认独立 CLI 可执行、原始模型目录含 `model_index.json`，并检查参考图可读。默认使用 M5 已实测的 W8A8 `micro-fast`、Turbo 8 步、CFG 1、1024×1024 和 512 像素参考条件尺寸。使用用户指定的画布和 seed。没有固定 seed 的要求时可省略 `--seed`。其他原生尺寸需为 256–4096 内的 32 的倍数。优先顺序出图，避免多轮并行占用统一内存。

```bash
qwen_root="${QWEN_IMAGE_LOCAL_ROOT:-$HOME/Desktop/AI/model/qwen image 2.1}"
qwen_models="${QWEN_IMAGE_LOCAL_MODELS:-$HOME/.mlx-serve/models/ddalcu/Qwen-Image-2.1-Turbo-MLX-Serve-8bit}"
qwen_output="$qwen_root/outputs/qwen-$(date +%Y%m%d-%H%M%S)-$$.png"
qwen_prompt='Preserve the subject and silhouette from <image1>. Apply the color palette and material finish from <image2>.'
qwen_refs=("/absolute/path/subject.png" "/absolute/path/palette.png")
qwen_ref_args=()
for qwen_ref in "${qwen_refs[@]}"; do
  qwen_ref_args+=(--reference "$qwen_ref")
done

mkdir -p "$(dirname "$qwen_output")"
"$qwen_root/.venv/bin/h3-image-mlx" generate \
  --model qwen-image-2.1-turbo --models "$qwen_models" \
  --backend w8a8 --memory-mode micro-fast --cache "$qwen_root/w8a8-cache" \
  --width 1024 --height 1024 --steps 8 --cfg 1 \
  --reference-mode edit --reference-resolution 512 "${qwen_ref_args[@]}" \
  --prompt "$qwen_prompt" --output "$qwen_output" --progress
```

默认保存到运行目录的 `outputs/`，用户指定路径时按其路径保存。首次编辑会为 W8A8 和视觉编码准备衍生缓存，本机实测约 7.73 GB，后续由 `--cache` 复用。缓存和输出都放在原始模型目录之外。

## 检查结果

- 等 CLI 结束，解码 PNG 并核对尺寸，按用户要求检查各参考图的实际作用。交付可打开的绝对文件路径，说明影响结果的偏差。需要记录推理参数与阶段数据时可追加 `--metrics "/absolute/path/metrics.json"`。
- 遇到缺权重、文件异常或进程失败，记录真实报错并检查原进程状态，避免同一请求重复运行。怀疑权重不符时，使用同一 CLI 执行 `verify --model qwen-image-2.1-turbo --models "$qwen_models"`，由清单校验大小和 SHA-256。环境或权重缺失时报告具体路径及缺项，安装或下载按该次任务的授权处理。
