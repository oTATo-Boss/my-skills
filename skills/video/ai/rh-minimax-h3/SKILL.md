---
name: rh-minimax-h3
description: 使用 RunningHub MiniMax H3 多参数视频生成量化加速 V2 应用生成视频；支持多图、音视频参考、两组 LoRA、分辨率档位、安全凭据、任务构造与结果恢复。用户提到 RH-minimax-H3 或 RunningHub H3 时使用。
metadata:
  version: "5.0.0"
---

# RH-minimax-H3

当前应用为 RunningHub **MinimaxH3 多参数视频生成量化加速 V2**，ID `2084320751339032577`。旧应用已有任务可用 taskId 查询恢复；新任务用当前应用重建 jobs。依赖 Python 3.9+、`requests`，可选 `ffprobe`。接口或工作流可能更新，按需核对当前节点。

## 参数和默认配置

Agent 根据任务指定提示词、**时长 5–15 秒、画幅、1–6 张参考图和输出目录**，可选最多 3 段音频与 1 段参考视频。按输入顺序传所用素材槽。支持 1:1、2:3、3:2、3:4、4:3、9:16、16:9、21:9。

用户指定画质档为 **480P→0.5 MP、720P→1 MP、1080P→2 MP**。默认 720P（1 MP）+ Plus，1080P 使用 Ultra；可按任务指定其他 MP 或实例，2 MP 及以上须 Ultra。实际尺寸以输出文件为准。应用页介绍的常用范围为 0.4–0.9 MP，更高档位仍需线上验证。

两组 LoRA 沿用当前应用的默认值。第二个文件名在扩展名前有一个空格。

| 槽位 | 文件名 | 强度 |
|---|---|---:|
| 1 | `MysticXXX_MMH3-V1.safetensors` | 0.4（接口值 `0.4000000000000001`） |
| 2 | `H3_Motion_BoosterV2 .safetensors` | 0 |

触发词默认留空，可以按任务显式覆盖。更换 LoRA 时同步检查触发词。自动提示词由 `185/value` 控制，Skill 默认开启，可用 `--auto-prompt true|false` 指定。采样步数沿用应用默认 10，默认直接输出视频，交付以真实返回为准。

## 凭据与执行

先运行 `python3 "$SKILL_DIR/scripts/credentials.py" status`；优先读取环境变量 `RUNNINGHUB_API_KEY`，其次 `~/.config/runninghub/.env`，可通过 `RUNNINGHUB_ENV_FILE` 指定。两个 RH Skill 默认共用此配置；新 Key 用隐藏输入保存、权限 0600；禁止泄露凭据，详见 [credentials.md](references/credentials.md)。

按 [usage.md](references/usage.md) 创建 jobs 并先 `--dry-run`；dry-run 不联网、不验证账户或节点。经任务授权才能提交，默认并发提交多个独立任务；同一 API Key 在两个 RH Skill、所有批次和进程之间合计最多 3 个远端在途任务。有空位即补交下一项，不串行等待整批，远端确认终态后即释放名额，下载不占远端名额。保存无 Key 的提交回执和 taskId；提交结果不明、查询超时或连接中断不得盲目重提。已有 taskId 用 `--resume TASK_ID --name 原名称 --output 原目录` 查询并下载，不重新提交。报告 taskId、平台 usage、文件、实际尺寸与时长；usage 缺失如实说明。用户要求生成后直接交付时不增加画面审查。

提交明确返回 `803` 且无 taskId 时，保存 `REJECTED` 并释放该预约，核对字段后才重新提交。已有回执按其状态处理。

## 跨 Skill 共享额度

继续用原有 `jobs` 数组批量入口，执行器自动并发。`scripts/rh_queue.py` 与 Qwen 包使用相同队列协议和默认目录 `~/.local/state/runninghub/queue/`，按 API Key 分组、跨进程加锁，记录不含 Key。不要为同一 Key 分开指定队列目录。

提交不明、查询超时或进程退出都不能证明远端已结束，预约保持；等待者可以查询已知 taskId 并在终态回收。H3 遇到结果不明时沿用现有策略暂停该批后续提交，已在途任务继续查询。若无 taskId，先在平台核实，再把 taskId 关联原始提交回执：

```bash
python3 "$SKILL_DIR/scripts/rh_queue.py" --receipt /absolute/path/output/name_submitting.json --task-id VERIFIED_TASK_ID
python3 "$SKILL_DIR/scripts/rh_minimax_h3.py" --resume VERIFIED_TASK_ID --name name --output /absolute/path/output
```

`RH_QUEUE_DIR` 可供隔离测试，不是提高额度的开关。队列只协调使用这两个 Skill 的本机进程；其他机器或网页提交的任务也消耗平台额度。

## 参考与验证

- [usage.md](references/usage.md)：构造、可选参数与恢复。
- [api.md](references/api.md)：当前节点、限制和实测范围。
- [sources.md](references/sources.md)：来源及版本。
- 离线行为：`python3 "$SKILL_DIR/tests/test_helpers.py"`；假服务：`python3 "$SKILL_DIR/tests/mock_test.py"`。假服务不调用 RunningHub。
