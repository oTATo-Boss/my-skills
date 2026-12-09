# RunningHub H3 应用及节点

当前应用是 [MinimaxH3 多参数视频生成量化加速 V2](https://www.runninghub.ai/ai-detail/2084320751339032577)，ID `2084320751339032577`。2026-12-09 对照用户提供的 API 示例和线上 `apiCallDemo` 核对 26 个字段。[节点快照](node_map.json) 保留应用默认参数，示例提示词和素材已清空。

| 节点 | 用途 |
|---|---|
| 141、142、143、161、175、176 / image | 参考图 1–6 |
| 144、160、189 / audio | 参考音频 1–3 |
| 164 / video，163 / value | 参考视频和启用开关 |
| 150 / value，185 / value | 提示词和自动优化开关 |
| 115 / aspect_ratio，147 / value，186 / value | 画幅、百万像素、时长（秒） |
| 192 / value | 采样步数，应用默认 10 |
| 159、193 / lora_name、strength_model | 两组 LoRA 名称与模型强度 |
| 206 / value | LoRA 触发词，应用默认空字符串 |
| 171、179、169 / value | 高一致性参考、文生视频、补帧开关，示例均为 false |
| 199 / value | ZIP 输出开关，默认 false |

默认 LoRA 名称和强度直接取应用示例。第二组文件名 `H3_Motion_BoosterV2 .safetensors` 的扩展名前有空格，强度为 `0`。

Skill 沿用 480P/720P/1080P 对应 0.5/1/2 MP、默认 Plus、2 MP 及以上用 Ultra 的配置。应用页介绍的常用范围是 0.4–0.9 MP。当前应用曾在 0.8 MP + Plus、15 秒、四图两音频下返回 1216×672、15.083 秒视频（任务 `2115032448303980545`，2026-10-27）；该记录来自历史配置。2026-12-09 的验证覆盖节点、离线构造和本地假服务。当前 LoRA 组合与其他画质档的线上生成仍待验证。

## 接口

- 上传使用 `POST /openapi/v2/media/upload/binary`，取 `data.fileName`。
- 提交使用 `POST /openapi/v2/run/ai-app/2084320751339032577`。
- 查询使用 `POST /openapi/v2/query`，传入 taskId。下载 `results[].url` 时省略 Key。
- 节点发现使用 [GET /api/webapp/apiCallDemo](https://www.runninghub.cn/runninghub-api-doc-cn/api-425749011)。凭据在内存中注入，只提取必要节点元数据。提交不明时先核对任务记录。
