# training

Phase 2：Mac 上训练最小 Bayer RAW denoiser。

```bash
pip install -r ml-lab/requirements.txt

# 冒烟（先跑；M1 大约数分钟）
python scripts/train_denoise.py \
  --train ml-lab/datasets/generated/scene02/patches \
  --val ml-lab/datasets/generated/scene03/patches \
  --epochs 2 --limit-patches 256

# 全量（同一划分；M1 会慢）
python scripts/train_denoise.py \
  --train ml-lab/datasets/generated/scene02/patches \
  --val ml-lab/datasets/generated/scene03/patches \
  --epochs 2

python scripts/infer_patch.py \
  --ckpt models/a6700/model-v001/weights.pt \
  --input path/to/0000_noisy.npy
```

只收 `*_loo_*`。排除 scene01、`*cross-iso*`、`*__clean_iso*`。
默认 device：MPS（M1）→ CUDA → CPU。

不要把实验代码混进 `android-app/`。
