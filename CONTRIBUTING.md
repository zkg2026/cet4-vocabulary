# 参与贡献 / Contributing

感谢你愿意改进这个项目。下面是几条约定，能帮我们更快地合并你的修改。

## 可以贡献什么

- **报告数据问题**：某个词的音标、释义、词性、词形变化有误，或缺少某个大纲词条。请附上 `id`（通常是单词本身）、当前值、期望值以及依据（官方大纲页码、权威词典截图/链接）。
- **改进脚本**：PDF 解析规则、ECDICT 清洗逻辑、导出格式、校验规则。
- **改进离线网页**：`web/index.html` 的交互、可访问性、移动端体验（保持零外部依赖）。
- **补充文档**：错别字、表述不清、翻译。

## 重要原则

1. **不要直接手改 `data/`、`wordlists/`、`web/data.js`、`web/standalone.html` 里的生成产物。** 这些文件由 `scripts/build_dataset.py` 生成，手改会在下次构建时被覆盖，也过不了校验。
   - 网页界面改动写在 `web/index.html`，单文件版会在构建时自动重新内联生成；
   - 某个词的联想记忆图片不贴切 → 改 `scripts/visuals.py` 的 `OVERRIDES` / `FINE_OVERRIDES` / `RULES` / `SENSE_MAP`（不要手改 `web/data.js` 里的 `visual` 字段）；若用了新的 emoji 图形，先运行 `python scripts/fetch_visuals.py` 把对应的 Twemoji SVG 下载到 `web/visuals/`，再重新构建；
   - 词形问题 → 改 `scripts/build_dataset.py` 里的解析规则或 `SPLIT_CELL_OVERRIDES` / `PHRASE_FIXES`；
   - 词典义项问题 → 在 `MANUAL_ENTRIES` 中补充或修正该词条，并在 `source_note` 说明原因；
   - 导出格式问题 → 改 `build_dataset.py` 的写出函数，并同步更新 `scripts/validate_data.py`。
2. **保持可复现**：构建必须是确定性的。不要引入随机、时间戳或依赖网络请求的步骤（`--date` 由调用者显式传入）。
3. **改完请本地跑一遍**：

   ```bash
   python -m pip install -r requirements-build.txt
   python scripts/build_dataset.py --pdf <大纲PDF> --ecdict <stardict.csv> --out . --date 2026-12-29
   python scripts/validate_data.py
   ```

   没有原始 PDF/CSV 也可以只改代码：至少保证 `python -m py_compile scripts/*.py` 通过、`python scripts/validate_data.py` 通过，并在 PR 描述里说明为什么没有重新生成数据。
4. **同步文档**：新增或改动字段时，同步更新 `docs/SCHEMA.md`、`data/metadata.json` 的说明以及 README 中的统计数字。
5. **一个 PR 只做一件事**，标题写清楚改了什么；涉及统计数字变化时，在描述里贴出 `validate_data.py` 的输出。

## 提交信息

使用简短的中文或英文祈使句即可，例如：

```
fix: split multi-pronunciation phonetics without a space (abuse, bath, live)
data: add manual entry for "smartphone"
docs: clarify 5,377 vs 5,418 row count
```

## 许可证

提交贡献即表示你同意以 MIT 许可证发布你的代码与文档修改；数据部分遵循 `LICENSE` 与 `docs/THIRD_PARTY_NOTICES.md` 的说明。请勿提交来自版权词典的大段原文释义。
