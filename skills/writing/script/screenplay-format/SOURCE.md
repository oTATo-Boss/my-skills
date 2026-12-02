# 来源记录

- skill: `screenplay-format`
- kind: `local`
- status: `confirmed`
- source: 用户提供的 `screenplay-format-v1.1.0.zip`。
- version: `1.6.1`，见 `SKILL.md` 元数据及包内 README。
- author: 用户本人，已在导入请求中明确确认。
- license: `unknown`，原包未附许可证。
- collected_at: `2026-12-01`
- recorded_at: `2026-12-01`
- evidence: 用户确认自研并要求安装及推送。原 ZIP 的 SHA-256 为 `8d3b772df3d41cf02bcc8b226b5426fa8aaaefcf6008a987c801b1a050f6fbec`。

## 导入范围

保留原包的入口、参考资料、模板、示例、脚本和测试。包内引用的格式标准见 [跨格式规范](references/formats.md)。

## 工作台扩展

2026-12-01 在开发仓库加入工作台多材料收稿模式、基础分析 v1 Schema、示例和校验。正文 Schema 维持 1.1。

2026-12-01 发布 v1.3.0，工作台基础分析 v2 移除制作类型，补充面向观众的地区判断与双向本地化依据。

2026-12-01 发布 v1.4.0，基础分析移至独立的 screenplay-basic-analysis，保留正文结构、渲染与导出。

2026-12-02 发布 v1.5.0，新增工作台分段映射 Schema、行号范围与纠错约定。

2026-12-02 发布 v1.5.1，区分文档附件占位符与剧中使用的文件名，补充收稿边界与示例。

2026-12-02 发布 v1.6.0，新增材料分类规则和行范围 Schema。格式整理先区分五类材料，只对正文分集分场，其余供助手参考。正文 Schema 保持 1.1。

2026-12-02 发布 v1.6.1，将独立的正文导航标签归入其他参考资料，并明确按宿主实际提供的行号分类附件占位符。
