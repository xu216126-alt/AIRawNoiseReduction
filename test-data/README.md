# test-data

放置 **Sony A6700** 真实 ARW，按 ISO 分目录。真实文件 **不要提交**（见 `.gitignore`）。

## 如何放置 A6700 ARW

1. 从相机或电脑拷贝 `.ARW`（不要先转 JPEG）。
2. 按拍摄 ISO 放入对应目录：

```text
test-data/a6700/iso3200/DSC0xxxx.ARW
test-data/a6700/iso6400/DSC0xxxx.ARW
test-data/a6700/iso12800/DSC0xxxx.ARW
```

3. 其它 ISO（如 1600 / 25600）可自建 `iso1600/` 等目录，同样被 gitignore。
4. 本地验证：

```bash
python scripts/read_arw.py test-data/a6700/iso6400/你的文件.ARW --json
```

当前仓库与 Cloud Agent 环境都 **没有** 真实 A6700 样张。没有文件时不要改脚本去假装成功。
