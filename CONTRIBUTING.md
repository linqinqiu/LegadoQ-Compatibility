# 语料贡献规则

定位：书源兼容性标准库 + 可重复执行的测试语料库。语料是资产：每条有永久 ID、来源、许可证、版本、预期行为。

## 八类语料
Legacy JSON / Legacy JS / 规则解析器（CSS/XPath/JSONPath/Regex）/ HTTP 网络 / Modern JS / 阅读器格式 / 数据迁移 / 安全异常。
来源构成：合成样本为主，授权或自有真实样本脱敏后少量，历史回归样本防复发。

## 铁律
- 不默认 GitHub 公开书源可复制；上游 GPL 仓只借语义自写 fixture，不复制原文；无 LICENSE 来源不复制。
- 不收录真实书源集合、作品内容、用户隐私（Cookie/Token/阅读记录必须脱敏）。
- 预期结果独立于实现：不由被测解析器自生成 expected。
- 每条用例符合 schemas/test-case.schema.json；状态口径 PASS/EXPECTED-DIFF/UNSUPPORTED/REGRESSION/UNVERIFIED。
- fixtures 放小型可执行样本，corpus 放较大真实样本，不混放。
