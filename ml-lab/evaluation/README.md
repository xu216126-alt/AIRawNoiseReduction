# evaluation

Phase 2：同一批 val patch 上对比 identity / 传统高斯 / AI。

```bash
python scripts/compare_baseline.py \
  --val ml-lab/datasets/generated/scene03/patches \
  --ckpt models/a6700/model-v001/weights.pt \
  --limit-patches 32
```

指标：线性 Bayer `[0,1]` 上的 L1 / MSE / PSNR。预览 JPEG 仅供看图，不进训练。
表骨架见 `docs/BENCHMARKS.md`。2 个场景会过拟合，数字不是产品结论。
