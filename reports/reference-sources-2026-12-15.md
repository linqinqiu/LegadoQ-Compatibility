# 参考来源依据总清单（2026-12-15 核验）

证据等级：A 一手核验（仓库/提交/许可证实读）/ B 可靠二手 / C 单方未充分验证 / D 假设。功能定位多为 README 自述，未经源码深核前不作结论。

## 一、Legado 血缘与分支（A：存在/HEAD/许可证已核）
| 来源 | 状态 | 许可证 | 借鉴定位 |
|---|---|---|---|
| gedoor/legado | 近半年仅公告提交 | 无 LICENSE | 历史兼容基准，只看思想 |
| LegadoTeam/legado | HEAD 330e606 2026-11-01 | GPL-3.0 | 主线语义基准 |
| Luoyacheng/legado-E (Sigma) | 2026-08 后未提交 | GPL-3.0 | 分支创新 |
| HapeLee/legado-with-MD3 | 活跃 2026-12-11 | GPL-3.0 | MD3/Compose/主题 |
| CCSSNE/legadoC | 快照仓 | GPL-PLUS 非标准 | 听书专项，只看思想 |
| rimvoid/legado (Archive) | 2026-09 v15 | GPL-3.0 | EPUB/分页/主题自述待核 |
| refgd/legado (阅读R) | 2026-06 | GPL-3.0 | AI/媒体扩展自述待核 |
| huajideshutiao/legado | 活跃 2026-12-11 | GPL-3.0 | KMP+Compose Multiplatform 重构自述待核 |

## 二、服务端与规则（A）
| lukelzlz/legado-server | 活跃，0.2.1 | GPL-3.0 | 同形态对照组 |
| hectorqin/reader-legado | 停滞 21 月 | GPL-3.0 | 核心复用边界 |
| 821938089/LegadoParser | 停滞 4.5 年 | GLWT | 解析交叉验证，只看思想 |
| z1131392774/legado-source-generator | 2026-11 更新 | MIT | 可视化书源生成 |
| LegadoTeam/Legado-docs | 2026-05 同步 | 无 LICENSE | 规则语法权威入口 |
| LegadoTeam/Legado-Tauri | 已删库 2026-05-28 | 无 | 新版 JS 规范仅作设计参考，生态存续未核验 |

## 三、资源生态（A，聚合仓只研究机制不取内容）
XIU2/Yuedu（GPL，规模最大）、aoaostar/legado（无 LICENSE，资源最全）、tickmao/Novel（MIT，主题/TTS 配置）、jing332/tts-server-android（无许可证）、wangz-code/legado-edge-tts（MIT）。

## 四、JS 引擎（A，Gate 0 候选）
boa-dev/boa（MIT+Unlicense，自述 experimental）、quickjs-ng/quickjs（MIT）、mozilla/rhino（MPL 2.0，现有 legadoQ 用 1.8.0）、HtmlUnit/htmlunit-core-js（MPL 2.0）。

## 五、外部方案文件（B/C，用户转发）
五层来源框架、独立定位方案、Tauri+Rust 两轮研究报告、双线协同战略——框架与风险分析可借，具体仓库状态以本清单核验为准；报告承认未做构建/端到端测试。

## 使用纪律
GPL/无许可证/非标准许可证来源只借思想机制、重新实现；聚合仓不内置不分发书源；自述功能进研究前须源码核验；引用带 HEAD/日期，超 30 天重取。
