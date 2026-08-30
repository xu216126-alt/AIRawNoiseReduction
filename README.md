# RAW AI Mobile — Cursor 启动说明

这是一个由单人开发的移动端相机 RAW AI 降噪 MVP。

当前真实设备：
- Sony A6700
- Android 手机
- MacBook Air M1

核心产品：

> 将 Sony A6700 的 ARW RAW 导入 Android 手机，在本地进行 AI RAW 降噪，保留高质量工作空间，并导出 TIFF/JPEG。

第一阶段只做：

`A6700 ARW -> RAW Decode -> Bayer RAW -> AI Denoise -> Demosaic -> TIFF/JPEG`

不要做完整 Lightroom，不要同时支持多品牌，不要做 iOS，不要做云端。

开始任何代码任务前必须读取：

`docs/CORE_SPEC.md`

并遵循：

`docs/AI_CODING_AGENT_INSTRUCTIONS.md`

项目开发原则：

**先证明画质，再优化性能；先证明价值，再扩展兼容性；先完成闭环，再增加功能。**

---

## 当前 Phase

**Phase 2 — AI Baseline**（最小 Bayer denoiser 训练入口）。不是 Android UI，不是产品画质。

清单与决策：`docs/TODO.md`、`docs/DECISIONS.md`、`docs/BENCHMARKS.md`。

## 最小入口

```bash
pip install -r ml-lab/requirements.txt

# Phase 1 dataset（若尚未生成 loo patch）
python scripts/read_arw.py test-data/a6700/scene01/scene01_f01_iso3200.ARW --json
python scripts/build_pairs.py test-data/a6700 --out ml-lab/datasets/generated
python scripts/build_patches.py ml-lab/datasets/generated --size 256 --out ml-lab/datasets/generated/patches

# Phase 2 冒烟（先跑这个；M1 约 2–5 分钟）
python scripts/train_denoise.py \
  --train ml-lab/datasets/generated/scene02/patches \
  --val ml-lab/datasets/generated/scene03/patches \
  --epochs 2 --limit-patches 256

# Phase 2 全量（同一划分；M1 会慢，请先冒烟）
python scripts/train_denoise.py \
  --train ml-lab/datasets/generated/scene02/patches \
  --val ml-lab/datasets/generated/scene03/patches \
  --epochs 2
```

真实 ARW / npy 已被 gitignore。没有 loo patch 时训练脚本以非 0 退出并打印用法。2 个场景会过拟合；成功标准是训得动，不是产品画质。

## 仓库结构

```text
android-app/   # Phase 3/4，当前仅说明
ml-lab/        # Phase 0 RAW 读取实验
test-data/a6700/
models/a6700/
scripts/
docs/
```
