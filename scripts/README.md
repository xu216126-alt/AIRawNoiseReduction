# scripts

最小可测试入口（CORE_SPEC Rule 8）。

| 脚本 | Phase | 作用 |
|---|---|---|
| `read_arw.py` | 0 | 调用 `ml-lab/raw_io/read_arw.py`，读取 ARW → Bayer + metadata |

```bash
python scripts/read_arw.py --help
python scripts/read_arw.py /path/to/A6700.ARW --json
```
