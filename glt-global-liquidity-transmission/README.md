# GLT 全球流动性传导与资产配置监测

**当前运行版本：[GLT Lite V2.0](docs/GLT-Lite-V2.0.md)，2026-11-30 切换。** GLT 看流动性是否传导至金融市场、资金流向哪些资产。GLI 独立运行，只供对照；不修改 GLI 任务和数据。

## 现在怎么运行

- 四层：流动性供给、金融条件、风险偏好、实际资金流向。保留 13 项核心指标和四层定性判断，不发综合分、分层数字分或三资产数字分。
- BTC、黄金、美国、台湾、香港、大陆、日本、韩国八个市场，各看未来 24 小时和 7 天。保留锁定日期与基准、标的、目标时点、方向、置信度和判定带；缺关键证据写「无法判断」，复盘不改写原预测。
- 优先用官方来源。注明统计日期、口径、单位及是否缺报；来源明确为零才记零。价格、持仓规模不当作资金流。缺报不阻塞可支持的定性结论。

| 交付 | ChatGPT（台湾时间） | Muse（台湾时间） |
| --- | --- | --- |
| 日报 | 每天 08:00，对话 | 每天约 08:11 生成，约 09:27 同步到空间 |
| 周报 | 周一 09:00，对话 | 周一约 08:11 生成，约 09:27 同步到空间 |

日报参考 500–800 字，周报参考 1,000–1,500 字。13 项证据可按四层合并简述，八市场放一张两列展望表，保留来源链接和缺口，不在正文重复指标。GitHub 归档不等于空间已可见；需要验收时分别记录生成、归档和空间读回。

## 入口

- [现行规范](docs/GLT-Lite-V2.0.md) · [Muse 迁移与执行要求](docs/Muse-GLT-Lite-V2.0-migration.md) · [GitHub 协作和回执 #14](https://github.com/glwxt/8799/issues/14)
- [报告档案](data/) · [首期 Muse 日报](data/2026-11-30-glt-daily-briefing.md) · [首期 Muse 周报](data/2026-11-30-glt-weekly-report.md)
- [ChatGPT 独立周报](docs/GLT-Lite-2026-11-30-ChatGPT-weekly-recovery.md) · [到期独立复盘](docs/GLT-Lite-2026-11-30-ChatGPT-weekly-review.md)

V1.0 的[方法](docs/GLT-methodology.md)、[离线评分工程](engineering/v0.2.0/)和[旧版项目说明](https://github.com/glwxt/8799/blob/1ea47e791cb3c7e0b5950864b8e2fbe4dd620127/glt-global-liquidity-transmission/README.md)留档。旧数字评分、覆盖率门槛及逐日工程验收不再是 Lite 的运行要求，不标为已验收；历史任务资料与原报告保留。Muse 空间和定时任务由 Muse 托管，这个仓库不是空间的可直接部署副本。
