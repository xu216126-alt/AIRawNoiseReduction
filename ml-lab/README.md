# ml-lab

Mac / 本地实验区。Phase 2 做最小 Bayer 训练，不包含 Android。

## 入口

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r ml-lab/requirements.txt
python scripts/read_arw.py --help
python scripts/train_denoise.py \
  --train ml-lab/datasets/generated/scene02/patches \
  --val ml-lab/datasets/generated/scene03/patches \
  --epochs 2 --limit-patches 256
```

无 ARW / 无 `*_loo_*` patch 时脚本以非 0 退出，并打印用法。这是预期行为。

单元测试（不依赖真实 RAW；用 mock Bayer）：

```bash
python -m unittest discover -s ml-lab -p "test_*.py"
```

## 子目录

| 路径 | 何时实现 |
|---|---|
| `raw_io/` | Phase 0 |
| `datasets/` `preprocessing/` | Phase 1 |
| `training/` `evaluation/` | Phase 2（当前） |
| `conversion/` | Phase 3 再做部署转换 |
| `benchmarks/` | 测量记录 |

不要把实验代码混进 `android-app/`。
