# rule-golden 语料清单（第一批）

来源：linqinqiu/legadoQ `product/app/src/test/resources/rule-golden`，基线提交 bc510e1（2026-12-15）。
性质：合成 fixture（域名均为 *.example），不含真实书源集合与作品内容。
结构：15 组用例，每组含 source.json（书源规则）+ 页面样本（html/json）+ expected（预期输出）。
用途：旧版与新版同跑同一语料做差分验收；状态口径 PASS/PARTIAL/UNSUPPORTED/FAILED/UNVERIFIED。
