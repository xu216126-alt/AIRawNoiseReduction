# test-data

放置 **Sony A6700** 真实 ARW。真实文件 **不要提交**（见 `.gitignore`）。

## 推荐布局（Phase 1，已确认）

按场景目录 + 文件名编码 scene / frame / ISO，**不再强迫** `iso3200/` 子目录：

```text
test-data/a6700/scene01/scene01_f01_iso3200.ARW
test-data/a6700/scene01/scene01_f02_iso3200.ARW
test-data/a6700/scene01/scene01_f01_iso6400.ARW
test-data/a6700/scene01/scene01_f01_iso10000.ARW
```

命名：

```text
{scene}_f{frame}_iso{iso}.ARW
例：scene01_f01_iso3200.ARW
```

用户本机示例：

`/Users/a1-6/AIRawNoiseReduction/test-data/a6700/scene01/`

已拍 ISO：100, 200, 640, 1600, 3200, 6400, 10000。连拍目前主要在 3200 / 6400（N 可能只有 2）。

旧的 `iso3200/` 等分层仍然可以被递归扫描到，但新数据请用 scene 目录 + 上述文件名。

## 本地命令

```bash
python scripts/list_raw_dataset.py test-data/a6700
python scripts/read_arw.py test-data/a6700/scene01/scene01_f01_iso3200.ARW --json
```

当前仓库与 Cloud Agent 环境都 **没有** 真实 A6700 样张。没有文件时脚本会以非 0 退出并打印用法。
