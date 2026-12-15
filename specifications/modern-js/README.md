# Modern JavaScript 规范

- category：`modern-js`
- 用例目录：`fixtures/modern-js/`
- 用例格式：`schemas/test-case.schema.json`；贡献规则见 `../../CONTRIBUTING.md`

## 范围与覆盖清单

新版 JavaScript 环境的语义，覆盖：Promise、async/await、fetch、
Request/Response/Headers、模块作用域、异常处理、新版 API、
执行时间与资源限制。与 Legacy JS **分别定义、互不混入**：
Modern 环境不暴露 Java/Android 宿主对象，Legacy 环境不默认获得
Modern API。本规范不预设 JS Runtime 技术路线（不指定引擎），
只规定可观察语义；引擎选型由 LegadoQ-Next 另行决策并以本规范验收。

## 已确认行为

- Promise/async-await/异常等语言语义按 ECMAScript 标准（用例
  modern-js-001/002/006）。
- 与 Legacy 隔离是规范性要求：Modern 环境中 `typeof java` 为
  "undefined"（modern-js-008，required）。

## 待验证行为（pending-verification）

以下行为尚未经旧版参考（实测或一手文档）核验。在核验完成前，相关用例
标 `pending-verification`，notes 写清待验证点；不得把推测写成旧版事实，
也不得用新版实现输出反证预期。核验后在用例 `legacy_reference` 记录
版本、日期与方法，并改判 required / allowed-difference。

- fetch/Request/Response/Headers 是否提供、完整度（迭代、append
  合并、流式 body）与是否复用 HTTP 规则的 Cookie/重定向/SSRF 策略；
- 脚本执行模型：模块作用域还是 classic script、顶层 await、
  多次执行间全局共享与否、import 的可用范围；
- 新版宿主 API 清单（存储、网络、编码等）与权限模型；
- 超时/内存上限数值与错误类型命名（TimeoutError 与否）；
- 顶层返回 Promise 时宿主取值的规则与未捕获 rejection 的处理。

## 断言方式

脚本为输入，expected.value 为（await 后的）结果值；fetch 类用例
必须带 mock_response，不访问真实网络。资源限制类用 expected_error。

## 安全与边界注意

Modern API 的权限面须最小化：fetch 必须走与 HTTP 相同的安全策略
（SSRF 逐跳校验、Cookie 隔离、响应大小上限）；模块系统不得提供
任意文件/网络逃逸。见 security 规范。
