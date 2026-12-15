# LegadoQ-Compatibility 初始兼容性报告（2026-12-15，无 Adapter 基线）

> 本报告由 report-generator 在无旧版/新版 Adapter 的条件下实际生成，
> 全部 265 条用例为 UNVERIFIED。它记录语料规模与分类分布，
> 不是兼容通过证据；接入真实 Adapter 后重新生成。

- Cases: 265
- Legacy adapter: `none (UNVERIFIED)`
- Modern adapter: `none (UNVERIFIED)`
- Compare mode: per-case assertion
- Summary: PASS 0, EXPECTED-DIFF 0, UNSUPPORTED 0, REGRESSION 0, UNVERIFIED 265

## By category

| Category | Total | PASS | EXPECTED-DIFF | UNSUPPORTED | REGRESSION | UNVERIFIED | Pass rate (of decided) |
|---|---:|---:|---:|---:|---:|---:|---:|
| cbz | 3 | 0 | 0 | 0 | 0 | 3 | n/a (unverified) |
| css | 33 | 0 | 0 | 0 | 0 | 33 | n/a (unverified) |
| epub | 4 | 0 | 0 | 0 | 0 | 4 | n/a (unverified) |
| http | 33 | 0 | 0 | 0 | 0 | 33 | n/a (unverified) |
| jsonpath | 26 | 0 | 0 | 0 | 0 | 26 | n/a (unverified) |
| legacy-js | 63 | 0 | 0 | 0 | 0 | 63 | n/a (unverified) |
| legacy-json | 8 | 0 | 0 | 0 | 0 | 8 | n/a (unverified) |
| migration | 6 | 0 | 0 | 0 | 0 | 6 | n/a (unverified) |
| modern-js | 8 | 0 | 0 | 0 | 0 | 8 | n/a (unverified) |
| pdf | 3 | 0 | 0 | 0 | 0 | 3 | n/a (unverified) |
| regex | 33 | 0 | 0 | 0 | 0 | 33 | n/a (unverified) |
| security | 8 | 0 | 0 | 0 | 0 | 8 | n/a (unverified) |
| txt | 4 | 0 | 0 | 0 | 0 | 4 | n/a (unverified) |
| xpath | 33 | 0 | 0 | 0 | 0 | 33 | n/a (unverified) |

## Differences and regressions

None recorded.

## UNVERIFIED (265)

cbz: 3, css: 33, epub: 4, http: 33, jsonpath: 26, legacy-js: 63, legacy-json: 8, migration: 6, modern-js: 8, pdf: 3, regex: 33, security: 8, txt: 4, xpath: 33

Cases: cbz-001, cbz-002, cbz-003, epub-001, epub-002, epub-003, epub-004, http-001, http-002, http-003, http-004, http-005, http-006, http-007, http-008, http-009, http-010, http-011, http-012, http-013, http-014, http-015, http-016, http-017, http-018, http-019, http-020, http-021, http-022, http-023, http-024, http-025, http-026, http-027, http-028, http-029, http-030, http-031, http-032, http-033, legacy-js-001, legacy-js-002, legacy-js-003, legacy-js-004, legacy-js-005, legacy-js-006, legacy-js-007, legacy-js-008, legacy-js-009, legacy-js-010, legacy-js-011, legacy-js-012, legacy-js-013, legacy-js-014, legacy-js-015, legacy-js-016, legacy-js-017, legacy-js-018, legacy-js-019, legacy-js-020, legacy-js-021, legacy-js-022, legacy-js-023, legacy-js-024, legacy-js-025, legacy-js-026, legacy-js-027, legacy-js-028, legacy-js-029, legacy-js-030, legacy-js-031, legacy-js-032, legacy-js-033, legacy-js-034, legacy-js-035, legacy-js-036, legacy-js-037, legacy-js-038, legacy-js-039, legacy-js-040, legacy-js-041, legacy-js-042, legacy-js-043, legacy-js-044, legacy-js-045, legacy-js-046, legacy-js-047, legacy-js-048, legacy-js-049, legacy-js-050, legacy-js-051, legacy-js-052, legacy-js-053, legacy-js-054, legacy-js-055, legacy-js-056, legacy-js-057, legacy-js-058, legacy-js-059, legacy-js-060, legacy-js-061, legacy-js-062, legacy-js-063, legacy-json-001, legacy-json-002, legacy-json-003, legacy-json-004, legacy-json-005, legacy-json-006, legacy-json-007, legacy-json-008, migration-001, migration-002, migration-003, migration-004, migration-005, migration-006, modern-js-001, modern-js-002, modern-js-003, modern-js-004, modern-js-005, modern-js-006, modern-js-007, modern-js-008, pdf-001, pdf-002, pdf-003, security-001, security-002, security-003, security-004, security-005, security-006, security-007, security-008, css-001, css-002, css-003, css-004, css-005, css-006, css-007, css-008, css-009, css-010, css-011, css-012, css-013, css-014, css-015, css-016, css-017, css-018, css-019, css-020, css-021, css-022, css-023, css-024, css-025, css-026, css-027, css-028, css-029, css-030, css-031, css-032, css-033, jsonpath-001, jsonpath-002, jsonpath-003, jsonpath-004, jsonpath-005, jsonpath-006, jsonpath-007, jsonpath-008, jsonpath-009, jsonpath-010, jsonpath-011, jsonpath-012, jsonpath-013, jsonpath-014, jsonpath-015, jsonpath-016, jsonpath-017, jsonpath-018, jsonpath-019, jsonpath-020, jsonpath-021, jsonpath-022, jsonpath-023, jsonpath-024, jsonpath-025, jsonpath-026, regex-001, regex-002, regex-003, regex-004, regex-005, regex-006, regex-007, regex-008, regex-009, regex-010, regex-011, regex-012, regex-013, regex-014, regex-015, regex-016, regex-017, regex-018, regex-019, regex-020, regex-021, regex-022, regex-023, regex-024, regex-025, regex-026, regex-027, regex-028, regex-029, regex-030, regex-031, regex-032, regex-033, xpath-001, xpath-002, xpath-003, xpath-004, xpath-005, xpath-006, xpath-007, xpath-008, xpath-009, xpath-010, xpath-011, xpath-012, xpath-013, xpath-014, xpath-015, xpath-016, xpath-017, xpath-018, xpath-019, xpath-020, xpath-021, xpath-022, xpath-023, xpath-024, xpath-025, xpath-026, xpath-027, xpath-028, xpath-029, xpath-030, xpath-031, xpath-032, xpath-033, txt-001, txt-002, txt-003, txt-004

## UNSUPPORTED (0)

None.

## Corpus size vs long-term target

| Category | Cases | Target |
|---|---:|---:|
| cbz | 3 | 10 |
| css | 33 | 50 |
| epub | 4 | 20 |
| http | 33 | 50 |
| jsonpath | 26 | 30 |
| legacy-js | 63 | 80 |
| legacy-json | 8 | 100 |
| migration | 6 | 20 |
| modern-js | 8 | 50 |
| pdf | 3 | 15 |
| regex | 33 | 50 |
| security | 8 | 30 |
| txt | 4 | 20 |
| xpath | 33 | 50 |
| **Total** | **265** | **575** |

## Corpus validation

- Cases validated: 265
- Failures: 0
- Warnings: 92 (includes deprecated `allowed-diff` alias uses)
