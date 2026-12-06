# 来源记录

- skill: `qwen-image-local`
- kind: `local`
- status: `confirmed`
- source: 用户在 2026-12-06 要求把本机 Qwen 多图参考实测流程做成独立 Skill，本项目编写并维护。
- version: `1.0.0`。实测依赖为 `h3-image-mlx 0.1.0a10`、`h3-image-mlx-qwen-runtime 0.1.0a1` 和 `mlx 0.32.5`。
- author: 用户定义任务和本地运行约束，由 Codex 编写调用说明。
- license: unknown。用户未为本 Skill 指定独立发布许可。运行依赖和权重沿用各自的许可。
- collected_at: `2026-12-06`，本地新建。
- recorded_at: `2026-12-06`
- evidence: 本机 Apple M5 32 GiB 双参考预热与正式出图记录，使用正式出图验证默认参数和磁盘缓存策略。

## 运行依赖

- [Anionex Qwen 后端文档](https://github.com/Anionex/h3-image-mlx/blob/21a7b72d89ed4a68bd5b689418313caca642f251/docs/QWEN.md)
- [h3-image-mlx 0.1.0a10](https://pypi.org/project/h3-image-mlx/0.1.0a10/) 与 [Qwen 原生运行时 0.1.0a1](https://pypi.org/project/h3-image-mlx-qwen-runtime/0.1.0a1/)
- [原始 8-bit 权重与许可证](https://huggingface.co/ddalcu/Qwen-Image-2.1-Turbo-MLX-Serve-8bit/tree/214ca346520a59597b89bd77408afa49d526bde5) · [Anionex 固定权重清单](https://github.com/Anionex/h3-image-mlx/blob/21a7b72d89ed4a68bd5b689418313caca642f251/src/h3_image_mlx/qwen/weights.json)

## 本机实测依据

macOS 26.6.2，Apple M5，32 GiB 统一内存。两张独立参考图以有序附件传入，一张控制机器人主体，一张控制配色。W8A8 `micro-fast` 在 1024×1024、Turbo 8 步、CFG 1、seed 42、参考条件尺寸 512 下生成可解码 PNG。预热后提交至保存为 71.5 秒，进程物理内存采样峰值 3.62 GiB，正式轮内存压力正常。色板影响了背景和多个部件，外壳没有依提示改成紫色。

创建 Skill 后复用文档中的命令，用原双参考和一条新提示词执行，完整生成 1024×1024 PNG，共 73.8 秒。机器人造型、橙色侧板和深紫背景均符合对应参考，眼睛与胸徽的配色仍有偏差。
