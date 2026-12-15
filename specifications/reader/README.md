# 阅读器（TXT/EPUB/PDF/CBZ） 规范

- category：`txt / epub / pdf / cbz`
- 用例目录：`fixtures/txt/、fixtures/epub/、fixtures/pdf/、fixtures/cbz/`
- 用例格式：`schemas/test-case.schema.json`；贡献规则见 `../../CONTRIBUTING.md`

## 范围与覆盖清单

本地文档阅读，覆盖：TXT、EPUB2、EPUB3、PDF、CBZ/CBR；章节目录、
图片、编码、页码与章节定位、书签、阅读进度、注释；超长章节、
空章节与异常文件。用例以合成结构描述输入（文件清单/元数据/文本
样本），不提交来源不明的二进制。

## 已确认行为

- 四类格式各有首批合成用例固定元数据/目录/定位的形状；
- CBZ 路径穿越条目必须拒绝（cbz-003，required，安全底线）；
- 损坏文件必须给明确错误而非崩溃（方向已定，错误命名待冻结）。

## 待验证行为（pending-verification）

以下行为尚未经旧版参考（实测或一手文档）核验。在核验完成前，相关用例
标 `pending-verification`，notes 写清待验证点；不得把推测写成旧版事实，
也不得用新版实现输出反证预期。核验后在用例 `legacy_reference` 记录
版本、日期与方法，并改判 required / allowed-difference。

- TXT：章节标题正则集合、编码探测顺序、书名推断、进度粒度；
- EPUB：NCX 与 nav 优先序、封面判定、固定布局处理、spine 与目录
  不一致的取舍；
- PDF：页码基数、大纲解析、加密/损坏处理、文本层提取质量口径；
- CBZ/CBR：图片排序（自然序 vs 字典序）、ComicInfo 读取、CBR
  （RAR）支持与否；
- 书签/注释锚点模型与进度在格式间的统一表示（与 migration 规范联动）。

## 断言方式

断言结构化结果（元数据、目录树、页序、恢复位置）或 expected_error；
超长/空章节断言不截断、不丢章。真实二进制样本须有许可证并放 corpus/。

## 安全与边界注意

文档是不可信输入：容器解压限制（条目数/大小/压缩比）、路径穿越
拒绝、XML 外部实体（XXE）禁用、图片解码资源上限。见 security-008。
