# 数据来源与构建方法

本仓库的词表**词形**来自官方考试大纲，**音标、释义、词形变化、词频**来自开源词典 ECDICT。所有数据都由 `scripts/build_dataset.py` 从这两份原始材料重新生成，没有手工录入词条（21 个特殊词条除外，见下文）。

## 1. 词形来源：全国大学英语四、六级考试大纲（2016 年修订版）

| 项目 | 值 |
| --- | --- |
| 文件 | `全国大学英语四、六级考试大纲（2016年修订版）.pdf` |
| 发布方 | 全国大学英语四、六级考试委员会 / 教育部教育考试院 |
| 大纲页面 | <https://cet.neea.edu.cn/html1/folder/16113/1588-1.htm> |
| PDF 地址 | <https://cet.neea.edu.cn/res/Home/1704/55b02330ac17274664f06d9d3db8249d.pdf> |
| SHA-256 | `9166d3c03b7bc43abd9d9df91bd2ef8085b4419286f1e5ca100dea68f3cfd1f1` |
| 词表印刷页码 | 16–144 |
| 词表 PDF 页码 | 21–149（PDF 页码 = 印刷页码 + 5，代码中 `VOCAB_FIRST_PAGE = 20` 为 0 起始索引） |

> 该 PDF 未随仓库分发（体积大且版权归发布方所有）。构建前请自行从上方官方地址下载并核对 SHA-256。

### 1.1 词表版式

词表每页是一张三列表格：左列为字母序主词头（行首），右侧单元格列出该主词头的同族派生词或相关词。格内出现 `★` 表示该词属于**六级**（CET-6）；上标数字区分同形词（如 wind¹ / wind²）。全书共 74 组同形词。

### 1.2 行数口径：5,377 行，而非前言所称 5,418 条

前言写“共收录 5,418 条”，但逐页数表格实际行数为：

- 满页 42 行 × 128 页 = 5,376 行
- 末页 1 行
- 合计 **5,377 行**，其中不带 `★` 的四级行 **4,114** 行，带 `★` 的六级行 **1,263** 行。

两个数字相差 41，最可能的原因是前言按“词条（含派生词逐个计数）”统计，而表格按“行”排版。本仓库以**表格实际行数**为准，并把这一差异写入 `data/metadata.json` 的 `official_table` 与 `docs` 说明中，避免使用者对不上账。

### 1.3 PDF 解析规则

1. 用 PyMuPDF（`import fitz`）打开 PDF，词表位于 0 起始索引第 20–148 页（共 129 页）。
2. 对每页 `get_text("rawdict")`，按字符 `origin.y` 基线聚类成行，行内按 x 坐标排序还原文本。
3. 正文 span 字号约 9.7pt，上标数字字号约 5.34pt；按字号区分正文与同形词编号，再把上标挂到其所在列。
4. 列归属使用 5 个列锚点 `[81.0, 168.6, 250.8, 333.0, 415.2]` 把页面横向切成 5 个 zone，同一 PDF 行内落在同一 zone 的碎片会按 x 排序拼接（解决 `fulfil(` + `l)`、`marvel(` + `l)ous`、`mo(u)` + `ld` 这类跨行断字）。
5. 字符归一化：私有字形 `Ｇ` → `-`、`\U001001b3` → `'`；全角转半角（NFKC）；按字间距恢复空格（`according to`、`ought to`、`owing to`、`baby boom`、`baby boomer`）。
6. 末页只有一行，过滤纯数字行（页码）。
7. 断言：总行数 = 5377、四级行 = 4114、六级 ★ 行 = 1263，任何一项不符则构建失败。

### 1.4 官方拼写记号的展开

大纲用缩写记号节省版面，构建时按下列规则展开：

| 记号 | 例子 | 展开结果 |
| --- | --- | --- |
| 括号可选拼写 | `labo(u)r` | `labor`、`labour` |
| 括号可选词尾 | `ax(e)` | `ax`、`axe` |
| 斜杠并列 | `check/cheque` | `check`、`cheque` |
| 连字符后缀简写 | `realize/-ise` | `realize`、`realise`（取 BNC 语料中出现的最长合法前缀，避免造出 `littre`、`mettre` 之类错拼） |
| 短语缩写 | `coup(d'état)` | `coup`、`coup d'état` |

大小写归并：同一 `word_lower` 下若存在小写形式，`word` 字段显示小写；否则保留官方大写（如 `April`、`Buddhism`）。

### 1.5 人工介入的例外

所有例外都在 `scripts/build_dataset.py` 顶部集中声明，便于审计：

- `SPLIT_CELL_OVERRIDES`（5 处）：PDF 单元格内两个词粘连、无空格分隔，需手工拆开：
  `advertisement/ad advertising`、`esthetic/aesthetic esthetics/aesthetics`、`inquiry/enquiry inquisitive`、`refrigerator/fridge refrigeration`、`standardize/-ise standardization/-sation`。
- `PHRASE_FIXES`（5 处）：PDF 字距过窄导致空格丢失：`according to`、`ought to`、`owing to`、`baby boom`、`baby boomer`。
- `MANUAL_ENTRIES`（21 条）：官方词表收录但 ECDICT 缺失或义项不符的词，由项目维护者补充音标、词性、中英文释义：`a`、`an`、`app`、`online`、`smartphone`、`blog`、`email`、`download`、`laptop`、`cyberspace`、`air-conditioning`、`air-conditioner`、`high-tech`、`knowhow`、`jetlag`、`hotdog`、`freshman`、`bbq`、`axe`、`tv`、`coup d'état`。这些词条的 `source_note` 字段为 `"Project-maintained supplement (ECDICT entry missing or unsuitable for the CET-4 sense)."`。
- `data/metadata.json` 的 `build_notes`：记录唯一被丢弃的派生异形 `instalation`（出自 `instal(l)ation`，该拼写不符合英语正字法，故只保留 `installation`）。

### 1.6 已知取舍

- 官方印刷 `sober/-re` 疑似笔误（按词义应为 `somber/-bre`），保守处理为只取 `sober`。
- `Celsius/-cius` 同时产出 `Celsius`、`celsius` 两个拼写，归并后保留官方大写 `Celsius` 为主词形。
- `grandchildren` 在 ECDICT 中的音标为 `.tʃildrәn`（只给了复合词后半部分），因此该条音标显示为 `/tʃildrən/`，属于源词典缺陷。

## 2. 词典来源：ECDICT

| 项目 | 值 |
| --- | --- |
| 仓库 | <https://github.com/skywind3000/ECDICT> |
| 许可证 | MIT（Copyright © 2025 Linwei），全文见 `docs/ECDICT-LICENSE.txt` |
| Commit | `c1643ac0235c55445b07b0bbe551c0f26899afbc` |
| 归档 | `stardict.7z`（约 51 MB），SHA-256 `f370a0ecb58ada758d9dfe739db1667fd4ed87ed3055a4a7cb6c7054ecdf83d6` |
| 解压后 | `stardict.csv`（约 222 MB，3,402,564 条可用记录），SHA-256 `88fce01e0a30524192a62e363d47eeb036fa17820d5826121b3b419fd67a3996` |

使用字段：`word`、`phonetic`、`definition`（英文释义）、`translation`（中文释义）、`pos`、`collins`、`oxford`、`bnc`、`frq`、`exchange`（词形变化）。

### 2.1 查词与清洗

- 查词依次尝试：精确匹配 → 小写 → 去重音符号（`café` → `cafe`）→ 连字符/空格互换 → 去句点。同一 `word` 有多条记录时按 `collins`/`oxford`/`bnc` 等评分取最优。
- 中文释义：还原字面 `\r` `\n` `\t`，把 `<br>` 换行，剥离 `[医]`、`[网络]` 等领域标签；优先保留通用义项，过滤纯 `人名` 义项。
- 英文释义：解析 WordNet 风格的行首词性（`n/v/a/s/r` → `n/v/adj/adj/adv`），每条词条最多保留 8 条。
- 音标：私有字符归一（`ә`→`ə`、`є`→`ɛ`、`^`→`ɡ`），去 `\`，`'`→`ˈ`、`:`→`ː`，逗号后接音素转为次重音 `ˌ`；`.` / `;` / `, ` 用作多读音分隔（仅当 `.` 位于两个带主重音的音段之间，或整条音标完全没有重音标记时才视为分隔符，否则视作音节边界），输出统一为 `/…/`。
- 词性：`a./adj.` 归一为 `adj.`，`vt.vi.` → `vt./vi.`，`interj.` → `int.`，并生成粗粒度 `pos` 数组（`n`、`v`、`vt`、`vi`、`adj`、`adv` 等）。
- 词形变化：由 `exchange` 字段的 `p/d/i/3/s/r/t` 前缀映射为 `past_tense` / `past_participle` / `present_participle` / `third_person_singular` / `plural` / `comparative` / `superlative`。

## 3. 复现步骤

```bash
# 1) 准备原始材料（目录任意，下面以仓库上一级的 sources/ 为例）
#    a. 从官方地址下载大纲 PDF -> sources/cet-syllabus-2016.pdf
#    b. 从 ECDICT 仓库下载 stardict.7z -> sources/stardict.7z
#       并用 7-Zip / py7zr 解压出 sources/ecdict/stardict.csv

# 2) 安装构建依赖
python -m pip install -r requirements-build.txt

# 3) 重新生成 data/、wordlists/、web/data.js 与 web/standalone.html（单文件离线版）
python scripts/build_dataset.py \
  --pdf ../sources/cet-syllabus-2016.pdf \
  --ecdict ../sources/ecdict/stardict.csv \
  --out . \
  --date 2026-12-29 \
  --pdf-sha256 9166d3c03b7bc43abd9d9df91bd2ef8085b4419286f1e5ca100dea68f3cfd1f1 \
  --ecdict-sha256 f370a0ecb58ada758d9dfe739db1667fd4ed87ed3055a4a7cb6c7054ecdf83d6

# 4) 一致性校验（CI 也执行同一条命令）
python scripts/validate_data.py
```

## 网页联想记忆图片（词义 → Twemoji SVG + 语义徽章）

网页版每个词条都带一个 `visual` 字段（单个 emoji，作为图片的语义键），页面再通过 `window.CET4_VISUALS` 把该 emoji 解析成一张**真实的开源 SVG 图片**显示在单词旁边，`window.CET4_VISUAL_INFO` 提供语义配色徽章类别与中文联想词（词库卡片、闪卡、错词本三处一致）。

**1) 词义 → 图片的映射**（`scripts/visuals.py`，完全离线、确定性）：同一份输入永远得到同一份输出，匹配顺序为：

1. `OVERRIDES`：1,552 个手写覆盖（冠词、代词、助动词、介词、连词、数词、星期月份、颜色，以及高频易误配词）；
2. `FINE_OVERRIDES`：1,033 个逐词精选覆盖，专门解决抽象词、派生词、复合词与规则难以区分的词（`earthquake → 🌋`、`briefcase → 💼`、`dizzy → 😵`、`negotiation → 🤝`、`obesity → 🍔` 等），彻底消除“同一通用图标套几百个词”的低辨识度问题；
3. `RULES`：835 条有序规则、约 10,600 个中文关键词（动物、身体、人物、饮食、植物、建筑、交通、服饰、情绪、文体、科技、体育等）。匹配采用**义项优先**：按词典义项顺序逐个尝试，先查 `SENSE_MAP` 再查规则，第一个能配图的义项即定图，避免“air 空气/曲调 → 🎶 旋律”这类次义项劫持；多字关键词按子串匹配，单字关键词必须与某个完整义项相等（避免“抽**象** → 🐘”），并已剔除“部/节/回/本/盖/签/粘贴”等过宽词；命中 2,801 词；
4. `SENSE_MAP`：417 个高频抽象义项的精确匹配（如 `承认 → ✅`、`废除 → ❌`），命中 906 词。

当前 6,292 个词条**全部匹配到具体词义，通用词性兜底为 0**。

**2) 图片素材**（`scripts/fetch_visuals.py`）：从开源表情图形库 **Twemoji**（<https://github.com/jdecked/twemoji>，由 Twitter/X 开源并持续维护，图形采用 CC-BY 4.0 许可）按码点键下载 SVG（`🍎 → 1f34e.svg`，`🧑‍🏫 → 1f9d1-200d-1f3eb.svg`，去掉 U+FE0F；个别 ZWJ 序列在 Twemoji 文件名中需保留尾部 `-fe0f`，脚本会自动回退尝试），保存到 `web/visuals/` 并提交到仓库。当前共 **712 张 SVG**（约 2.5 MB），对应 6,292 个词条用到的 718 个 emoji 图形（含变体选择符）。抓取是一次性维护步骤，`build_dataset.py` 构建时只读取已提交的本地文件，**不访问网络**，并以 `data:image/svg+xml;base64,...` 的形式内嵌进 `web/data.js` 与 `web/standalone.html`。

**3) 视觉特色（语义徽章 + 中文联想词）**（`scripts/visual_style.py`、`scripts/visual_cues.json`）：每个 emoji 按语义归入 14 类配色徽章（自然、动物、食物、人物、情绪、身体、交通、科技、财经、法律、文体、居家、动作、符号），徽章以柔和渐变底色 + 细描边 + 轻投影衬托图片，使同类词形成颜色记忆线索、图片在卡片中更醒目；联想词取自 Unicode CLDR 中文注解（[unicode-org/cldr-json](https://github.com/unicode-org/cldr-json)，Unicode License），固化为 `scripts/visual_cues.json`，悬停图片或翻开闪卡答案时显示（例如 `🌋 火山`、`🍎 红苹果`），强化“单词—图片—中文义”的联结。

**4) 当前构建的来源分布**见 `data/metadata.json` 的 `visuals.sources`、`visuals.categories` 与 `visuals.artwork`。如需改进某个词的联想图：改 `scripts/visuals.py`（`OVERRIDES` / `FINE_OVERRIDES` / `RULES` / `SENSE_MAP`），若新增了 emoji 图形则运行一次 `python scripts/fetch_visuals.py` 补齐图片，再重新运行构建命令即可。

构建输出应包含：

```
5377 rows: 4114 CET-4, 1263 CET-6 (starred)
CET-4 entries: 6292 (core headwords: 4126, derivative-only: 2166)
Starred CET-6 headwords (bonus): 1281
```

校验通过时最后一行是：

```
OK: 6292 CET-4 entries (4126 core headwords + 2166 derivative-only); 5377 official rows (4114 CET-4 / 1263 CET-6); all exports and metadata are consistent.
```

> 构建只依赖 PyMuPDF 与 Python 标准库（`py7zr` 仅用于自己解压 ECDICT 归档）。整个构建是确定性的：同样的输入与 `--date` 会得到逐字节相同的输出。
