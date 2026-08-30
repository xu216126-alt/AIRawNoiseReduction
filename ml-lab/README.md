# ml-lab

Mac / 本地实验区。Phase 1 做 dataset pipeline，不包含训练。

## 入口

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r ml-lab/requirements.txt
python scripts/read_arw.py --help
python scripts/list_raw_dataset.py test-data/a6700
python scripts/build_pairs.py test-data/a6700 --out ml-lab/datasets/generated
python scripts/build_patches.py ml-lab/datasets/generated --size 256 --out ml-lab/datasets/generated/patches
```

无 ARW 时脚本以非 0 退出，并打印用法。这是预期行为。

单元测试（不依赖真实 RAW；用假文件名 / mock Bayer）：

```bash
python -m unittest discover -s ml-lab -p "test_*.py"
```

## 子目录

| 路径 | 何时实现 |
|---|---|
| `raw_io/` | Phase 0 |
| `datasets/` `preprocessing/` | Phase 1（当前） |
| `training/` `evaluation/` `conversion/` `benchmarks/` | Phase 2+ 占位，禁止现在做训练 |

不要把实验代码混进 `android-app/`。
