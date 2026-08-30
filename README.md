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

**Phase 1 — Dataset Pipeline**（组织 / 对齐 / 平均 / patch）。不是训练，不是 Android UI。

清单与决策：`docs/TODO.md`、`docs/DECISIONS.md`、`docs/BENCHMARKS.md`。

## 最小入口

```bash
pip install -r ml-lab/requirements.txt
python scripts/read_arw.py test-data/a6700/scene01/scene01_f01_iso3200.ARW --json
python scripts/list_raw_dataset.py test-data/a6700
python scripts/build_pairs.py test-data/a6700 --out ml-lab/datasets/generated
python scripts/build_patches.py ml-lab/datasets/generated --size 256 --out ml-lab/datasets/generated/patches
```

把真实 ARW 放到 `test-data/a6700/scene01/`，命名 `scene01_f01_iso3200.ARW`（文件已被 gitignore）。没有文件时脚本会以非 0 退出并打印用法。

## 仓库结构

```text
android-app/   # Phase 3/4，当前仅说明
ml-lab/        # Phase 0 RAW 读取实验
test-data/a6700/
models/a6700/
scripts/
docs/
```
