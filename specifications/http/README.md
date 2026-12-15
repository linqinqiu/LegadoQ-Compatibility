# HTTP 规范

- category：`http`
- 用例目录：`fixtures/http/`
- 用例格式：`schemas/test-case.schema.json`；贡献规则见 `../../CONTRIBUTING.md`

## 范围与覆盖清单

书源与脚本的 HTTP 行为，覆盖：GET/POST、表单与 JSON 请求、Header、
Cookie、Referer、User-Agent、重定向、gzip/deflate、字符编码、超时、
重试、TLS 错误。安全侧约束（SSRF、Cookie 隔离）以 security 规范为准，
本规范规定功能语义。

## 已确认行为

- 首批 21 条用例固定了请求/响应形状与重定向取正文等基本语义
  （合成 *.example 域名与模拟响应，不访问真实站点）。
- 重定向后以最终 URL 作为相对链接补全基准的方向已在用例中固定，
  细节待验证。

## 待验证行为（pending-verification）

以下行为尚未经旧版参考（实测或一手文档）核验。在核验完成前，相关用例
标 `pending-verification`，notes 写清待验证点；不得把推测写成旧版事实，
也不得用新版实现输出反证预期。核验后在用例 `legacy_reference` 记录
版本、日期与方法，并改判 required / allowed-difference。

- 重定向次数上限、303/307/308 的方法与 body 处理、跨源重定向时
  Header/Cookie 的剥离规则；
- Cookie Jar 的作用域（按书源/按域名）、持久化与过期处理；
- Referer/User-Agent 默认值与书源 header 覆盖优先级；
- 字符编码判定顺序（响应头/ meta/探测）与乱码回退；
- 超时数值、重试次数与退避、TLS 错误（自签/过期/域名不符）是报错
  还是放行——放行属危险历史行为，不因兼容保留；
- gzip/deflate/br 解码支持范围、表单编码细节（空格 + vs %20）。

## 断言方式

用例以模拟请求/响应为输入，断言最终 URL、请求头构成、解码后正文
或错误类型；不断言真实网络时序。超时/重试类断言行为形状（次数上限、
错误类型），不断言精确毫秒。

## 安全与边界注意

所有请求（含重定向每一跳与最终连接 IP）必须过 SSRF 校验；Cookie
跨源隔离；响应大小与解压后大小设上限；TLS 校验不得默认关闭。
见 security 规范 security-001~004/007。
