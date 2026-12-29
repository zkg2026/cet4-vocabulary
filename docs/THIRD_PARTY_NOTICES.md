# 第三方声明 / Third-Party Notices

本仓库的**代码**（`scripts/`、`web/index.html`）与**项目自行整理的词形数据**（`data/official_syllabus.json`、`data/cet6_starred_headwords.*`、`data/cet4_headwords.txt` 等）以 MIT 许可证发布，见根目录 `LICENSE`。

数据集中来自第三方的部分如下。

## 1. ECDICT

- 项目：ECDICT — Free English to Chinese Dictionary Database
- 作者：Linwei（skywind3000）
- 地址：<https://github.com/skywind3000/ECDICT>
- 使用版本：commit `c1643ac0235c55445b07b0bbe551c0f26899afbc`（`stardict.7z` → `stardict.csv`）
- 许可证：MIT License，Copyright (c) 2025 Linwei
- 许可证全文：`docs/ECDICT-LICENSE.txt`

**使用范围**：`data/cet4_words.*`、`data/by_letter/*`、`wordlists/*.md`、`web/data.js` 中的音标（`phonetic`、`phonetics`）、中文释义（`translations`）、英文释义（`definitions`）、词形变化（`forms`）、柯林斯星级（`collins`）、牛津 3000 标记（`oxford_3000`）、词频（`frequency`）以及 `ecdict_cet4_tag` / `ecdict_cet6_tag`，均由 ECDICT 的对应字段清洗、裁剪、重排而来。

按 MIT 许可证要求，上述数据再分发时保留版权声明与许可声明；`docs/ECDICT-LICENSE.txt` 即为其完整文本，`data/metadata.json` 的 `sources.ecdict` 记录了来源与版本。

> ECDICT 的释义、音标来自其上游多部词典的整理，仅用于学习与研究。若需商业使用，请自行评估上游词典的版权风险。

## 2. 全国大学英语四、六级考试大纲（2016 年修订版）

- 发布方：全国大学英语四、六级考试委员会 / 教育部教育考试院
- 地址：<https://cet.neea.edu.cn/html1/folder/16113/1588-1.htm>
- 本仓库**不包含**大纲 PDF 原件，只包含从大纲词表表格中提取的**词形清单与页码溯源信息**（`data/official_syllabus.json` 等）。

词形（单词拼写本身）属于事实性信息，但大纲的编排、表格与文本仍可能受发布方权利保护。本仓库与全国大学英语四、六级考试委员会、教育部教育考试院**没有任何隶属、合作或背书关系**；“CET-4”“四级”等仅用于指明词汇范围。

## 3. Twemoji（联想记忆图片素材）

- 项目：Twemoji — Twitter/X 开源的 emoji 图形库（社区维护分支 jdecked/twemoji）
- 地址：<https://github.com/jdecked/twemoji>
- 使用范围：`web/visuals/*.svg`（712 张 SVG 图形）以及内嵌在 `web/data.js`、`web/standalone.html` 的 `window.CET4_VISUALS` 中的同名 data URI 副本，用作网页词条旁的联想记忆图片
- 许可证：图形采用 **CC-BY 4.0**（<https://creativecommons.org/licenses/by/4.0/>），项目代码采用 MIT License，Copyright (c) Twitter, Inc and other contributors
- 获取方式：`scripts/fetch_visuals.py` 从 jsDelivr CDN（`https://cdn.jsdelivr.net/gh/jdecked/twemoji@latest/assets/svg/`）下载原始 SVG 文件，未对图形内容做修改（仅作为 data URI 内嵌）

按 CC-BY 4.0 要求，再分发这些图形时需保留署名与许可声明：本文件、`README.md` 与 `data/metadata.json` 的 `visuals.artwork` 均记录了 Twemoji 的项目地址与 CC-BY 4.0 许可。图形本身仅作为词义联想的示意图标，其设计版权归原作者所有。

## 4. Unicode CLDR 中文注解（联想词提示）

- 项目：Unicode Common Locale Data Repository (CLDR) — Chinese Annotations
- 地址：<https://github.com/unicode-org/cldr-json>
- 使用范围：`scripts/visual_cues.json`（从 `annotations/zh/annotations.json` 提取的 712 个 emoji 中文名称，用作图片悬停提示与闪卡背面联想词）
- 许可证：**Unicode License**（<https://www.unicode.org/license.txt>），Copyright © 1991–2026 Unicode, Inc.

## 5. 构建与运行依赖

| 依赖 | 用途 | 许可证 |
| --- | --- | --- |
| [PyMuPDF](https://github.com/pymupdf/PyMuPDF) | 解析官方大纲 PDF（仅构建时使用，不随仓库分发） | AGPL-3.0 / 商业双许可 |
| [py7zr](https://github.com/miurahr/py7zr) | 解压 ECDICT 的 `stardict.7z`（可选，仅构建时使用） | LGPL-2.1 |
| Python 标准库 | 其余全部构建、校验逻辑 | PSF License |

`web/index.html` 不引用任何第三方 JS/CSS/字体，可完全离线运行；联想图片以 data URI 内嵌，不产生任何外部图片请求。

## 6. 免责声明

本数据集由脚本自动生成，并经过 `scripts/validate_data.py` 的一致性校验，但**不保证**内容完全无误（例如个别词条的释义取舍、音标记法可能带有源词典的瑕疵）。使用前请以官方大纲与权威词典为准。详见 `README.md` 的“免责声明”一节。
