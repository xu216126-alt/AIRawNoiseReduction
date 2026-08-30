# scripts

最小可测试入口（CORE_SPEC Rule 8）。

| 脚本 | Phase | 作用 |
|---|---|---|
| `read_arw.py` | 0 | 读取 ARW → Bayer + metadata（rawpy / LibRaw） |
| `list_raw_dataset.py` | 1 | 扫描 `sceneXX_fYY_isoZZZZ.ARW`，按 scene+iso 打印帧数 |
| `build_pairs.py` | 1 | 对齐 / 平均 / leave-one-out + cross-ISO pair |
| `build_patches.py` | 1 | 从 pair 切 256/512 偶数对齐 Bayer patch |

```bash
python scripts/read_arw.py --help
python scripts/list_raw_dataset.py test-data/a6700
python scripts/build_pairs.py test-data/a6700 --out ml-lab/datasets/generated
python scripts/build_patches.py ml-lab/datasets/generated --size 256 --out ml-lab/datasets/generated/patches
```
