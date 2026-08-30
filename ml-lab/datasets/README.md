# datasets

Phase 1：组织 A6700 多帧并写出 noisy / weak-clean pair。

- 发现：`python scripts/list_raw_dataset.py test-data/a6700`
- 对齐/平均/配对：`python scripts/build_pairs.py test-data/a6700 --out ml-lab/datasets/generated`
- 产出在 `generated/`（gitignore）。不要提交 npy / ARW / jpg。

N=2 平均不是高质量 GT。详见 `docs/DECISIONS.md` D008 / D009。

Phase 2 训练只收 `*_loo_*` patch（默认 train=scene02，val=scene03）。排除 scene01 与 cross-iso，见 D013。
