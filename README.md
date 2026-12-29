# CET-4 Open Vocabulary · 开源大学英语四级词汇库

[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Entries](https://img.shields.io/badge/entries-6%2C292-blue.svg)](#数据概览)
[![Official rows](https://img.shields.io/badge/official%20rows-5%2C377-orange.svg)](#数据概览)
[![Validate](https://github.com/zkg2026/cet4-vocabulary/actions/workflows/validate.yml/badge.svg)](https://github.com/zkg2026/cet4-vocabulary/actions/workflows/validate.yml)

一套**完整、可复现、开箱即用**的大学英语四级（CET-4）词汇数据：词形取自全国大学英语四、六级考试大纲（2016 年修订版）词表，音标、中英文释义、词形变化与词频取自 MIT 许可的开源词典 [ECDICT](https://github.com/skywind3000/ECDICT)。仓库同时提供 JSON / JSONL / CSV / TSV / TXT / Anki 卡组 / Markdown 分字母词表 / 单文件离线学习页（内置每日任务、错词本、间隔复习与每词开源联想图片）八种形态，以及从原始 PDF 一键重建全部数据的脚本。

> 独立开源项目，与全国大学英语四、六级考试委员会、教育部教育考试院无任何隶属或合作关系。

## 数据概览

| 指标 | 数值 |
| --- | ---: |
| **四级词条总数** | **6,292** |
| ├ 大纲核心词头（行首主词头） | 4,126 |
| ├ 仅作为同族派生词出现 | 2,166 |
| └ 既是主词头又是派生词 | 3（daily、depth、trial） |
| 官方大纲词表行数（2016 版，逐行核对） | 5,377 |
| ├ 四级行（不带 ★） | 4,114 |
| └ 六级行（带 ★） | 1,263 |
| 含音标 | 6,230（99.0%） |
| 含中文释义 | 6,292（100%） |
| 含英文释义 | 6,273（99.7%） |
| 含词形变化 | 5,281 |
| 含柯林斯星级 / 牛津 3000 标记 | 5,526 / 2,961 |
| 含 BNC 词频 / 当代语料词频 | 6,179 / 6,105 |
| 多读音词条 | 95 |
| 同形词分组（上标编号，如 wind¹/wind²） | 74 |
| 附带：六级 ★ 主词头 | 1,281 |

**为什么是 6,292 而不是 4,114？** 官方词表每行左列是主词头（4,114 个四级行），右侧单元格还列出了同族派生词（如 ability、abolition、abusive）。本库把主词头与派生词**全部展开为独立词条**，并用 `syllabus.role` 区分，因此既能按“核心词”只背 4,126 个词头，也能按完整词族学习全部 6,292 个词形。

**为什么官方行数是 5,377 而不是 5,418？** 大纲前言写“共收录 5,418 条”，但词表表格实际为满页 42 行 × 128 页 + 末页 1 行 = 5,377 行。本库以表格实际行数为准，差异原因与核对方法见 [docs/DATA_SOURCES.md](docs/DATA_SOURCES.md)。

## 立即使用

### 1. 离线网页检索 + 学习（零依赖）

**推荐：只下载 [`web/standalone.html`](web/standalone.html) 这一个文件**（约 7.2 MB），双击即可在任何浏览器里离线使用，无需联网、无需安装、无需其他文件。词库数据已完整内嵌在文件里，所以无论放在桌面、U 盘、聊天附件还是压缩包内都不会再出现“无法加载 data.js”。

四个分区：

| 分区 | 能做什么 |
| --- | --- |
| 📚 词库检索 | 每个单词左侧配有一张与词义相符、带语义彩色徽章的开源联想图片（Twemoji SVG），卡片、闪卡与错词本一致显示；按单词、音标、中文、英文释义、同族词全文检索（空格分隔多个关键词为「且」）；按 全部 / 核心词 / 大纲派生词 / 高频词 与首字母筛选；点击卡片展开完整释义、词形变化与「加入错词本 / 标记已掌握 / 重置进度」；`/` 聚焦搜索框，`Esc` 清空，🎲 随机抽词 |
| 🗓️ 今日任务 | 自动生成「到期复习 + 今日新词」的闪卡队列，显示今日新词/复习进度、待复习数、错词本、连续打卡、预计学完日期与考试倒计时；完成后可「加练 10 个新词」 |
| 🔁 复习 · 错词本 | 「复习到期词」「复习错词本」「高频词复习」三种自由复习；错词本表格列出每个错词的错误次数、复习阶段、上次学习日期，可一键移除或跳回词库查看 |
| 📊 统计与设置 | 自由设置每日新词数（0–300）、每日复习上限（0–500）、新词顺序（高频优先 / 字母序 / 核心词优先 / 随机）、新词范围（全部 / 仅核心词头 / 仅高频词）、考试日期；查看累计学习、已掌握、正确率、最近 7 天作答柱状图；导出 / 导入 / 清空学习记录 |

**每日任务与间隔复习规则**

- 每日任务 = 到期复习词（错词本优先，受「每日复习上限」限制）+ 今日新词（受「每日新词数」限制，按设置的范围与顺序抽取）。设置改动立即生效，不需要重建任务。
- 联想记忆图片：每个词条都配一张与词义相符的**真实开源图片**作为记忆锚点，并装入按语义着色的圆角徽章（14 类配色：自然绿、食物橙、人物蓝、情绪粉、法律灰、财经金、科技紫……），同类词形成颜色线索，辨识度高、便于联想。词库卡片显示在单词左侧（36 px 徽章），闪卡显示为大图（约 168 px 徽章），鼠标悬停或闪卡答案区还会显示中文联想词（如 `earthquake → 🌋 火山`、`apple → 🍎 红苹果`）。图片取自开源图形库 **Twemoji**（[jdecked/twemoji](https://github.com/jdecked/twemoji)，图形 CC-BY 4.0），共 712 张 SVG，已以 data URI 形式内嵌进 `web/data.js` 与 `web/standalone.html`，离线可用、无任何网络请求。词义→图片由 `scripts/visuals.py` 在构建时确定性生成：**6,292 个词条全部精确匹配到具体词义，零通用词性兜底**——1,552 个高频/功能词手写覆盖、1,033 个抽象/派生/复合词逐词精选覆盖、906 个精确义项、2,801 条有序中文关键词规则（义项优先，避免次义项“劫持”主词义）；配色与中文联想词由 `scripts/visual_style.py` 结合 Unicode CLDR 中文注解生成。图片文件由 `scripts/fetch_visuals.py` 一次性抓取并随仓库提交，构建过程本身完全离线。
- 闪卡流程：看单词回忆（联想图片作为提示）→ `空格` / `Enter` 或点「显示答案」→ `1` 不认识 / `2` 模糊 / `3` 认识（也可点击按钮），`Esc` 退出学习。
- 答「认识」：复习阶段 +1，下次复习间隔按 **1 → 2 → 4 → 7 → 15 天** 递增；连续答对 6 次记为「已掌握」，不再排期。
- 答「模糊」：阶段 -1，次日再复习，不计入错词本。
- 答「不认识」：阶段归零、立即进入错词本，并在本次学习末尾再出现一次；之后按 1 天间隔重新排队，连续答对 3 次后自动移出错词本（也可在错词本里手动移除）。
- 高频词 = BNC 或当代语料排名前 2000、柯林斯 ≥4 星、或牛津 3000 核心词，共 3,154 个；「新词顺序：高频优先」与「高频词复习」都基于这个集合。
- 学习记录只保存在当前浏览器的 `localStorage`（键名 `cet4-study-v1`），不会上传；换设备或清理浏览器前请在「统计与设置」里导出 JSON 备份。

其它：

- 右上角「JSON 数据」按钮可直接把完整词库另存为 `cet4_words.json`
- 支持深色模式（自动跟随系统，可手动切换并记忆）

> 仓库里的 [`web/index.html`](web/index.html) + [`web/data.js`](web/data.js) 是分离式版本，便于二次开发：**两者必须放在同一目录**（不要把 `index.html` 单独拷走，也不要在压缩包里直接打开 `index.html`，浏览器不会加载压缩包里的 `data.js`）。若浏览器限制 `file://`，可在仓库根目录运行：
>
> ```bash
> python -m http.server 8000 --directory web
> # 浏览器打开 http://localhost:8000/
> ```

### 2. 直接下载数据文件

| 文件 | 体积 | 用途 |
| --- | ---: | --- |
| [`web/standalone.html`](web/standalone.html) | 7.2 MB | **单文件离线检索页**，词库与 712 张联想图片已内嵌，下载这一个文件即可本地使用 |
| [`data/cet4_words.json`](data/cet4_words.json) | 8.1 MB | 主数据，6,292 个词条对象的 JSON 数组 |
| [`data/cet4_words.jsonl`](data/cet4_words.jsonl) | 5.3 MB | 每行一个词条，流式处理 / 导入数据库 |
| [`data/cet4_words.csv`](data/cet4_words.csv) | 2.1 MB | UTF-8 带 BOM，Excel / WPS 双击可开，20 列 |
| [`data/cet4_words.tsv`](data/cet4_words.tsv) | 1.3 MB | 6 列精简版：单词 / 音标 / 词性 / 中文 / 英文 / 角色 |
| [`data/cet4_anki.tsv`](data/cet4_anki.tsv) | 1.6 MB | Anki 导入文件（Front / Back / Tags，含 HTML） |
| [`data/cet4_words.txt`](data/cet4_words.txt) | 56 KB | 每行 `单词<Tab>音标<Tab>中文`，肉眼浏览 / grep |
| [`data/cet4_headwords.txt`](data/cet4_headwords.txt) | 32 KB | 仅 4,126 个核心词头，每行一个 |
| [`data/cet6_starred_headwords.json`](data/cet6_starred_headwords.json) | 205 KB | 附带的 1,281 个六级 ★ 主词头（无释义） |
| [`data/official_syllabus.json`](data/official_syllabus.json) | 2.6 MB | 官方词表 5,377 行逐行溯源（原始写法、展开词形、页码） |
| [`data/by_letter/`](data/by_letter/) | 28 个文件 | 按首字母拆分的 JSON 数组 + `manifest.json` |
| [`wordlists/`](wordlists/) | 28 个文件 | 按字母分页的 Markdown 词表（A–Z、OTHER、索引 README），GitHub 内直接浏览 |

完整字段定义见 [docs/SCHEMA.md](docs/SCHEMA.md)。

### 3. 导入 Anki

1. Anki → 工具 → 管理笔记类型 → 添加「基础」；
2. 文件 → 导入 → 选择 `data/cet4_anki.tsv`；
3. 字段分隔符选 **Tab**，笔记类型选「基础」，勾选「允许 HTML」，第 3 列映射到 Tags。

牌组标签为 `cet4::core`（核心词）与 `cet4::derivative`（派生词），可按标签筛选只背核心词。

### 4. Python 读取示例

```python
import json

words = json.load(open("data/cet4_words.json", encoding="utf-8"))
print(len(words))  # 6292

# 只取核心词头
core = [w for w in words if w["syllabus"]["is_core_headword"]]

# 按中文释义反查（例：查“放弃”）
hits = [w["word"] for w in words
        if any("放弃" in t["meaning"] for t in w["translations"])]
print(hits[:10])

# 取一个词的全部信息
w = next(x for x in words if x["word"] == "abandon")
print(w["phonetic"], w["translations"], w["forms"], w["syllabus"]["pages"])
```

### 5. JavaScript / 前端示例

```html
<script src="web/data.js"></script>
<script>
  // window.CET4_WORDS: 词条数组；window.CET4_META: 统计信息
  const hits = window.CET4_WORDS.filter(w =>
    w.translations.some(t => t.meaning.includes("环境")));
  console.log(window.CET4_META.total, hits.map(w => w.word));
</script>
```

### 6. 词条长什么样

```json
{
  "id": "abandon",
  "word": "abandon",
  "word_lower": "abandon",
  "phonetic": "/əˈbændən/",
  "phonetics": ["/əˈbændən/"],
  "pos": ["vt", "n"],
  "translations": [
    {"pos": "vt.", "meaning": "放弃, 抛弃, 遗弃, 使屈从, 沉溺, 放纵"},
    {"pos": "n.", "meaning": "放任, 无拘束, 狂热"}
  ],
  "definitions": [
    {"pos": "n", "text": "the trait of lacking restraint or control; reckless freedom from inhibition or worry"},
    {"pos": "v", "text": "forsake, leave behind"}
  ],
  "forms": {"past_tense": "abandoned", "past_participle": "abandoned",
            "present_participle": "abandoning", "third_person_singular": "abandons",
            "plural": "abandons"},
  "collins": 3,
  "oxford_3000": true,
  "frequency": {"bnc": 2057, "contemporary": 2182},
  "syllabus": {
    "level": "cet4", "role": "headword", "is_core_headword": true,
    "official_forms": ["abandon"], "homograph_indices": [],
    "family_heads": ["abandon"], "related_words": [], "pages": [17]
  },
  "also_cet6_headword": false,
  "also_in_cet6_family": false,
  "ecdict_cet4_tag": true,
  "ecdict_cet6_tag": true
}
```

## 仓库结构

```
.
├── data/                     # 全部导出数据（由脚本生成）
│   ├── cet4_words.json/.jsonl/.csv/.tsv/.txt
│   ├── cet4_headwords.txt
│   ├── cet4_anki.tsv
│   ├── cet6_starred_headwords.json/.txt
│   ├── official_syllabus.json
│   ├── metadata.json
│   └── by_letter/{a..z}.json + manifest.json
├── wordlists/                # 按字母分页的 Markdown 词表
├── web/
│   ├── standalone.html       # 单文件离线版：内嵌全部数据与图片，下载即用
│   ├── index.html            # 离线检索界面（分离式，需与 data.js 同目录）
│   ├── data.js               # window.CET4_WORDS / window.CET4_VISUALS / window.CET4_META
│   └── visuals/*.svg         # 712 张 Twemoji 开源联想图片（CC-BY 4.0）
├── scripts/
│   ├── build_dataset.py      # 从官方 PDF + ECDICT 重建全部数据
│   ├── visuals.py            # 词义→联想图片（emoji 键）映射表与匹配逻辑
│   ├── visual_style.py       # 14 类语义配色徽章与分类规则
│   ├── visual_cues.json      # CLDR 中文联想词（emoji 键 → 中文名）
│   ├── fetch_visuals.py      # 抓取 Twemoji SVG 到 web/visuals/（仅维护时使用）
│   └── validate_data.py      # 一致性校验（仅标准库）
├── docs/
│   ├── DATA_SOURCES.md       # 来源、解析规则、例外与复现步骤
│   ├── SCHEMA.md             # 字段说明
│   ├── THIRD_PARTY_NOTICES.md
│   └── ECDICT-LICENSE.txt
├── .github/workflows/validate.yml
├── LICENSE                   # MIT
├── CONTRIBUTING.md
├── CITATION.cff
└── requirements-build.txt
```

## 数据来源与可信度

| 来源 | 版本 / 校验 | 用途 |
| --- | --- | --- |
| 全国大学英语四、六级考试大纲（2016 年修订版） | PDF SHA-256 `9166d3c0…f3cfd1f1`，词表印刷页 16–144 | 词形范围、核心词/派生词关系、同形词编号、页码 |
| [ECDICT](https://github.com/skywind3000/ECDICT)（MIT） | commit `c1643ac0…`，`stardict.7z` SHA-256 `f370a0ec…` | 音标、中英文释义、词形变化、柯林斯星级、牛津 3000、BNC/当代语料词频 |

可信度保障：

- 官方 PDF 由脚本逐页解析，**硬断言** 5,377 行 / 4,114 四级行 / 1,263 六级行，不匹配即构建失败；
- 每一行、每个词形的来源页码都保存在 `data/official_syllabus.json`，可逐条回查；
- 21 个人工补充词条（如 `a`、`app`、`smartphone`、`email`）单独标记 `source_note`，不混入词典数据；
- `scripts/validate_data.py` 在每次提交与 PR 时校验字段完整性、唯一性、各格式同步性与已知脏数据黑名单。

## 重新构建

```bash
python -m pip install -r requirements-build.txt

# 1) 从官方地址下载大纲 PDF 与 ECDICT stardict.7z，解压出 stardict.csv
#    （地址与 SHA-256 见 docs/DATA_SOURCES.md）

# 2) 重建 data/、wordlists/、web/data.js 与 web/standalone.html
python scripts/build_dataset.py \
  --pdf ../sources/cet-syllabus-2016.pdf \
  --ecdict ../sources/ecdict/stardict.csv \
  --out . --date 2026-12-29 \
  --pdf-sha256 9166d3c03b7bc43abd9d9df91bd2ef8085b4419286f1e5ca100dea68f3cfd1f1 \
  --ecdict-sha256 f370a0ecb58ada758d9dfe739db1667fd4ed87ed3055a4a7cb6c7054ecdf83d6

# 3) 校验
python scripts/validate_data.py
```

构建是确定性的：相同输入与 `--date` 得到逐字节相同的输出。解析规则、官方拼写记号（`labo(u)r`、`realize/-ise`、`check/cheque` 等）的展开方式、5 处单元格拆分与 5 处短语空格修复见 [docs/DATA_SOURCES.md](docs/DATA_SOURCES.md)。

## 已知限制

- 音标与释义来自 ECDICT，个别条目带有源词典的瑕疵（例如 `grandchildren` 的音标只给出复合词后半段 `/tʃildrən/`），已在文档中记录；
- `collins`、`oxford_3000`、`frequency`、`ecdict_cet4_tag` 为 ECDICT 的独立标注，与官方大纲口径不同，仅供参考；
- 六级 ★ 词只提供主词头清单，不含释义；官方 `★` 标记仅表示“六级词”，不代表四级考试不考；
- 词频为 BNC / 当代语料排名，不是考试真题词频。

## 免责声明

本项目为个人整理的开源数据，与全国大学英语四、六级考试委员会、教育部教育考试院无关，也未获其授权或背书。数据由脚本自动生成，虽经校验，但不保证完全无误；考试范围请以官方最新大纲为准。ECDICT 释义的版权归其原作者所有，商业使用前请自行评估。

## 参与贡献

欢迎提 Issue 或 PR 修正词条、改进解析规则或网页体验，请先阅读 [CONTRIBUTING.md](CONTRIBUTING.md)。**不要直接手改 `data/` 下的生成文件**，改动应落在 `scripts/build_dataset.py` 并重新构建。

## 引用

```bibtex
@misc{zkg2026cet4vocab,
  title  = {CET-4 Open Vocabulary: an open, reproducible College English Test Band 4 word list},
  author = {zkg2026},
  year   = {2026},
  version = {1.0.0},
  url    = {https://github.com/zkg2026/cet4-vocabulary},
  note   = {MIT License}
}
```

## 许可证与致谢

- 代码与词形整理数据：[MIT](LICENSE) © 2026 zkg2026
- 词典数据：[ECDICT](https://github.com/skywind3000/ECDICT) MIT © 2025 Linwei，全文见 [docs/ECDICT-LICENSE.txt](docs/ECDICT-LICENSE.txt)
- 第三方组件与免责声明：[docs/THIRD_PARTY_NOTICES.md](docs/THIRD_PARTY_NOTICES.md)

感谢 [skywind3000/ECDICT](https://github.com/skywind3000/ECDICT) 提供的开源词典数据，让这份词表能够附带完整的音标、释义与词频。
