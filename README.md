# LegadoQ-Compatibility

LegadoQ 双线共享资产：书源兼容规范、测试语料、数据 Schema、迁移规范、兼容性报告。共享知识，不共享未经验证的实现；旧版与新版每次发布同跑同一语料。

目录规划：
- specifications/（legacy-json、legacy-js、modern-js、selectors、http）
- fixtures/（json-sources、js-sources、html、json、http-responses、expected）
- corpus/（anonymized、synthetic）
- schemas/、migrations/、reports/

用例状态：PASS / PARTIAL / UNSUPPORTED / FAILED / UNVERIFIED。
语料须记录来源、授权、版本、预期行为与敏感信息处理；不收录作品内容。
