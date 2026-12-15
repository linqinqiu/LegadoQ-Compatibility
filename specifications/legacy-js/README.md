# Legacy JavaScript 规范

- category：`legacy-js`
- 用例目录：`fixtures/legacy-js/`
- 用例格式：`schemas/test-case.schema.json`；贡献规则见 `../../CONTRIBUTING.md`

## 范围与覆盖清单

旧版 JavaScript 规则的宿主语义——重点不是 JS 语法本身，而是旧版
Java/Android 宿主 API：Java 对象调用、Java 与 JS 类型转换、数组与
集合、字符串处理、HTTP 宿主接口、Cookie/Header、规则执行上下文
（result、baseUrl、src 等宿主变量）、异常处理、超时与无限循环防护。
本规范描述的是**宿主语义契约**，不绑定 Rhino 或任何具体引擎：
引擎差异若影响语义，记 allowed-difference 并写明理由，不把引擎
偶然行为升格为标准。与 Modern JS 严格分离，见 modern-js 规范。

## 已确认行为

- 规则脚本在宿主上下文中执行，宿主变量（如 result）可被脚本读取，
  脚本返回值作为规则结果（首批 legacy-js 用例已固定基本形状）。
- 31 条首批用例中 13 条宿主语义存疑项已标 allowed-diff（弃用别名，
  待迁移为 allowed-difference 并补旧版验证）。
- 无限循环必须被超时终止（安全底线，见 security 规范）。

## 待验证行为（pending-verification）

以下行为尚未经旧版参考（实测或一手文档）核验。在核验完成前，相关用例
标 `pending-verification`，notes 写清待验证点；不得把推测写成旧版事实，
也不得用新版实现输出反证预期。核验后在用例 `legacy_reference` 记录
版本、日期与方法，并改判 required / allowed-difference。

- 宿主 API 清单与签名（java.* 对象、网络/编码/加密等工具方法）逐项
  是否存在、参数与返回类型；
- Java↔JS 类型转换细节：数字（int/long/double）、字符串、List/Map/
  数组与 JS Array/Object 的互转与可变性；
- HTTP 宿主接口的同步/异步形态、Cookie Jar 与 Header 的读写语义；
- 执行上下文变量集合与生命周期（跨规则/跨书源是否共享、jsLib 作用域）；
- 异常类型映射、超时上限与终止后宿主状态；
- 旧版特有语法扩展（如 Java 类访问写法）的确切范围。

## 断言方式

脚本 + context 为输入，expected.value 为返回值；报错类用
expected_error 断言错误类型。宿主对象类用例断言可观察行为
（返回值/副作用记录），不断言引擎内部表示。

## 安全与边界注意

Legacy 脚本是不可信代码：宿主 API 不得提供文件系统任意读写、
任意网络（SSRF）、反射逃逸等能力；危险的历史宿主能力不因兼容而
保留，差异记 allowed-difference 并注明安全理由。执行必须有时间与
资源上限，见 security 规范。
