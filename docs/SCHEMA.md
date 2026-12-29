# 数据格式说明（Schema v1.0.0）

仓库里所有导出文件都由同一份内存记录生成，字段语义完全一致。主格式是 `data/cet4_words.json`（一个包含 6,292 个对象的 JSON 数组），其余格式是它的投影。

## 1. 词条对象（`data/cet4_words.json` / `.jsonl`）

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `id` | string | 稳定主键，等于 `word_lower` 再做 ASCII 化（去重音、非字母数字转 `-`），全库唯一 |
| `word` | string | 显示词形。同 `word_lower` 下优先小写；没有小写形式时保留官方大写（`April`、`Buddhism`） |
| `word_lower` | string | `word` 的小写形式，检索/关联用 |
| `phonetic` | string | 首选音标，`/…/` 包裹；多读音时以 `; ` 分隔（如 `/ə; eɪ/`）。缺失为 `""` |
| `phonetics` | string[] | 全部读音，每个元素独立 `/…/`；`phonetics[0] === phonetic` 或为其拆解 |
| `pos` | string[] | 粗粒度词性标签，如 `["vt","n"]`、`["adj"]` |
| `translations` | `{pos, meaning}[]` | 中文释义；`pos` 为词典原始词性标签（如 `"vt."`），`meaning` 为中文义项串（`；` 分隔多个义项） |
| `definitions` | `{pos, text}[]` | 英文释义（来自 WordNet 风格数据，最多 8 条）；`pos` 为 `n`/`v`/`adj`/`adv` |
| `forms` | object | 词形变化，键为 `past_tense`、`past_participle`、`present_participle`、`third_person_singular`、`plural`、`comparative`、`superlative`，值为字符串；无变化时为 `{}` |
| `collins` | int \| null | 柯林斯星级 1–5，缺失为 `null` |
| `oxford_3000` | bool | 是否属于牛津 3000 核心词 |
| `frequency` | `{bnc, contemporary}` | BNC 词频排名与当代语料排名（整数，越小越常见），缺失为 `null` |
| `syllabus` | object | 大纲溯源信息，见下表 |
| `also_cet6_headword` | bool | 该词形同时是大纲六级 ★ 主词头（5 条：appropriate、converse、despatch、invalid、staple 等） |
| `also_in_cet6_family` | bool | 该词形作为六级行的派生词出现 |
| `ecdict_cet4_tag` | bool | ECDICT 的 `tag` 字段是否标注 CET-4（独立第三方标注，仅供交叉参考） |
| `ecdict_cet6_tag` | bool | ECDICT 的 `tag` 字段是否标注 CET-6 |
| `source_note` | string，可选 | 仅人工补充词条带此字段，说明来源为项目维护 |

### `syllabus` 子对象

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `level` | string | 固定 `"cet4"`（本数据集的收录范围） |
| `role` | string | `"headword"`（作为大纲行首主词头出现）、`"derivative"`（仅作为同族派生词出现）、`"headword+derivative"`（两者皆是，3 条：daily、depth、trial） |
| `is_core_headword` | bool | `role` 为 `headword` 或 `headword+derivative` 时为 `true`（共 4,126 条） |
| `official_forms` | string[] | 触发该词条的官方原始词形（已展开记号），如 `["a/an"]`、`["labour"]` |
| `homograph_indices` | int[] | 同形词编号（上标），无编号为 `[]` |
| `family_heads` | string[] | 所属同族词头（官方原始写法） |
| `related_words` | string[] | 同一词族的相关词（已规范化为本数据集中的词形），最多 5 个 |
| `pages` | int[] | 出现的印刷页码（16–144） |

### 示例（截取 `abandon`）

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
  "forms": {
    "past_participle": "abandoned",
    "past_tense": "abandoned",
    "present_participle": "abandoning",
    "third_person_singular": "abandons",
    "plural": "abandons"
  },
  "collins": 3,
  "oxford_3000": true,
  "frequency": {"bnc": 2057, "contemporary": 2182},
  "syllabus": {
    "level": "cet4",
    "role": "headword",
    "is_core_headword": true,
    "official_forms": ["abandon"],
    "homograph_indices": [],
    "family_heads": ["abandon"],
    "related_words": [],
    "pages": [17]
  },
  "also_cet6_headword": false,
  "also_in_cet6_family": false,
  "ecdict_cet4_tag": true,
  "ecdict_cet6_tag": true
}
```

## 2. 派生格式

### `data/cet4_words.jsonl`
每行一个词条对象，字段与上节完全相同（UTF-8，LF 换行）。适合流式处理、导入数据库或训练语料。

### `data/cet4_words.csv`（UTF-8 with BOM，Excel 可直接打开）

| 列 | 说明 |
| --- | --- |
| `id`, `word`, `phonetic` | 同上 |
| `pos` | 粗粒度词性，`/` 连接，如 `vt/n` |
| `translations` | 中文释义，`；` 分隔，形如 `vt. 放弃, 抛弃；n. 放任` |
| `definitions` | 英文释义，` \| ` 分隔 |
| `forms` | `key=value; ` 形式，如 `past_tense=abandoned; plural=abandons` |
| `collins`, `oxford_3000` | 同上（布尔值为 `true`/`false`） |
| `bnc_rank`, `contemporary_rank` | `frequency.bnc` / `frequency.contemporary` |
| `role`, `is_core_headword` | `syllabus.role` / `syllabus.is_core_headword` |
| `official_forms` | ` / ` 连接 |
| `homograph_indices` | `,` 连接 |
| `related_words` | `,` 连接 |
| `also_cet6_headword`, `ecdict_cet4_tag`, `ecdict_cet6_tag` | 同上 |
| `pages` | 印刷页码，`;` 连接 |

### `data/cet4_words.tsv`
精简 6 列：`word`、`phonetic`、`pos`、`chinese`（`vt. 放弃；n. 放任`）、`english`（` | ` 分隔）、`role`。适合直接粘贴进表格或数据库。

### `data/cet4_anki.tsv`
Anki 可直接导入的 3 列制表符文件（Front / Back / Tags），无表头：
- Front = `word`
- Back = 音标 + `<br>` + 中文释义 + `<br>` + 英文释义 + `<br>` + 词形变化（HTML）
- Tags = `cet4::core` 或 `cet4::derivative`

导入方式：Anki → 工具 → 管理笔记类型 → 添加“基础”卡片 → 文件 → 导入 → 选择 `cet4_anki.tsv`，字段分隔符选 Tab，勾选“允许 HTML”。

### `data/cet4_words.txt`
全部 6,292 个词条，每行 `word<TAB>phonetic<TAB>中文释义`，方便肉眼浏览或脚本 grep。

### `data/cet4_headwords.txt`
仅 4,126 个核心词头（大纲行首主词头），每行一个词。

### `data/cet6_starred_headwords.json` / `.txt`
附带的 1,281 个六级 ★ 主词头（超出四级范围，仅供参考，不含释义）。JSON 为对象数组，字段：`word`、`official_forms`、`homograph_indices`、`pages`、`related_words`；`.txt` 每行一个词。

### `data/by_letter/{a..z}.json` + `manifest.json`
按 `word` 首字母分组的同构词条数组（元素结构与主格式完全相同）；`manifest.json` 的 `letters` 数组给出每个字母的 `letter`、`file`、`count`。

### `data/official_syllabus.json`
官方词表的**逐行溯源**，数组长度 5,377，顺序与 PDF 一致：

| 字段 | 说明 |
| --- | --- |
| `id` | `official-0001` 起顺序编号 |
| `page_printed` / `page_pdf` | 印刷页码 / PDF 页码（1 起始） |
| `level` | `"cet4"` 或 `"cet6"`（带 ★ 的行） |
| `starred` | bool，是否为六级 ★ 行 |
| `homograph_index` | int \| null，上标编号 |
| `primary_raw` | 行首主词头的官方原始文本 |
| `primary_forms` | 主词头展开后的词形列表 |
| `related_raw` | 右侧单元格的原始文本列表 |
| `related_forms` | 右侧单元格展开后的词形（扁平） |
| `related_forms_by_cell` | 按单元格分组的展开词形 |
| `all_raw` | 整行原始文本（主词头 + 右侧各格） |
| `all_forms` | 与 `all_raw` 一一对应的展开词形列表 |

### `data/metadata.json`
| 字段 | 说明 |
| --- | --- |
| `schema_version` | 当前 `1.0.0` |
| `name`, `generated_on`, `license` | 数据集名称、生成日期、许可说明 |
| `sources` | 两个来源的标题、URL、SHA-256、commit 等 |
| `official_table` | 官方表格统计：`rows_extracted` 5377、`cet4_primary_rows` 4114、`cet6_starred_rows` 1263、`rows_per_full_page` 42、`full_pages` 128、`last_page_rows` 1、`stated_total_in_preface` 5418、`homograph_groups` 74、`note` |
| `cet4_dataset` | 本数据集统计（见 README 表格） |
| `files` | 各导出文件的相对路径索引 |
| `build_notes` | 构建过程中被丢弃的非法派生异形记录 |

### `wordlists/A.md` … `Z.md` + `README.md`
按字母分页的 Markdown 词表，每行 `单词 | 音标 | 词性与中文释义 | 类型`，可直接在 GitHub 或任意 Markdown 阅读器中浏览。

### `web/data.js`、`web/index.html` 与 `web/standalone.html`
`data.js` 只定义两个全局变量：

```js
window.CET4_META = { name, version, total, core, derivative_only };
window.CET4_WORDS = [ /* 与 data/cet4_words.json 相同的词条对象，外加一个 visual 字段 */ ];
```

- 网页词条比 `data/cet4_words.json` 多一个 `visual` 字段：**联想记忆图片的 emoji 键（单个 emoji 字符串）**，例如 `"visual": "🍎"`。该字段只写入 `web/data.js` / `web/standalone.html`，不改变核心数据文件（JSON/CSV/TSV/Anki）的结构。页面用 `window.CET4_VISUALS`（`{ "1f34e": "data:image/svg+xml;base64,..." }`，键为去掉 U+FE0F 的小写十六进制码点、以 `-` 连接）把 `visual` 解析为 Twemoji 开源 SVG 图片并显示在单词旁；`window.CET4_VISUAL_INFO`（`{ "1f34e": {"cue":"红苹果","cat":"food"} }`）提供中文联想词与 14 类语义配色徽章。映射由 `scripts/visuals.py` 在构建时确定性生成（6,292 词全部精确匹配、零词性兜底），配色与联想词由 `scripts/visual_style.py` 基于 Unicode CLDR 中文注解生成，图片由 `scripts/fetch_visuals.py` 从 [jdecked/twemoji](https://github.com/jdecked/twemoji)（CC-BY 4.0）抓取到 `web/visuals/`；`validate_data.py` 会检查 6,292 个词条都有 `visual`、每个 `visual` 都有对应的内嵌 SVG data URI 与合法徽章/联想词，以及 `web/visuals/` 中存在源文件；`data/metadata.json` 的 `visuals` 记录了各来源命中数量、徽章类别分布、内嵌图片数与素材许可。

- `index.html` 是分离式页面：通过 `<script src="./data.js">` 读取词库，**必须与 `data.js` 位于同一目录**；若被浏览器限制 `file://` 或要共享给他人，推荐用下面的本地服务器或直接分发单文件版。
- `standalone.html` 是**单文件离线版**，由 `build_dataset.py` 在构建时把 `data.js` 完整内联进 `index.html` 生成：没有任何外部脚本、样式、字体或网络请求，单独拷贝/发送这一个文件即可双击离线检索；右上角「JSON 数据」按钮会把内嵌词库导出为 `cet4_words.json` 下载。

```bash
python -m http.server 8000 --directory web
# 打开 http://localhost:8000/ （或 /standalone.html）
```

#### 网页内置的学习记录（localStorage）

页面内的「今日任务 / 复习 · 错词本 / 统计与设置」把学习进度保存在浏览器 `localStorage`，键名 `cet4-study-v1`，值为一个 JSON 对象：

```json
{
  "settings": { "dailyNew": 20, "dailyReview": 60, "order": "freq", "scope": "all", "examDate": "" },
  "words": {
    "abandon": { "box": 2, "due": "2026-12-31", "wrong": 1, "right": 3, "hard": 0,
                 "lapses": 1, "inWrong": false, "mastered": false,
                 "first": "2026-12-29", "last": "2026-12-29" }
  },
  "days": { "2026-12-29": { "nw": 20, "rev": 14, "ok": 28, "hard": 4, "bad": 2, "ans": 34 } },
  "streak": { "last": "2026-12-29", "count": 1 }
}
```

| 字段 | 说明 |
| --- | --- |
| `settings.dailyNew` | 每日新词数（0–300） |
| `settings.dailyReview` | 每日复习上限（0–500） |
| `settings.order` | 新词顺序：`freq` 高频优先 / `alpha` 字母序 / `core` 核心词优先 / `random` 随机 |
| `settings.scope` | 新词范围：`all` 全部 / `core` 仅核心词头 / `hf` 仅高频词 |
| `settings.examDate` | 考试日期（`YYYY-MM-DD`，可为空） |
| `words[id]` | 单词学习状态：`box` 复习阶段 0–6（6 为已掌握）、`due` 下次到期日、`wrong`/`right`/`hard` 各档作答次数、`lapses` 遗忘次数、`inWrong` 是否在错词本、`mastered` 是否已掌握、`first`/`last` 首次与最近学习日 |
| `days[date]` | 每日计数：`nw` 新学、`rev` 任务内复习、`ok`/`hard`/`bad` 三档作答、`ans` 总作答 |
| `streak` | 连续打卡：`last` 最近学习日、`count` 连续天数 |

间隔规则：答「认识」阶段 +1，间隔 `1 → 2 → 4 → 7 → 15` 天，达到阶段 6 记为已掌握；答「模糊」阶段 -1、次日复习；答「不认识」阶段归零、进入错词本并在当天再出现一次；阶段 ≥3 时自动移出错词本。高频词判定：`bnc ≤ 2000` 或 `contemporary ≤ 2000` 或 `collins ≥ 4` 或 `oxford_3000 = true`（共 3,154 条）。
