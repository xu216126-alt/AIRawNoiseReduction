# RAW AI Mobile — Benchmarks

> 所有性能结论必须有表内数据支撑（CORE_SPEC Rule 6）。
> 禁止填假数据。Cloud Agent 无真实 ARW；Phase 0 正向读取由用户在 Mac 上完成。

## 环境

| 项 | 值 |
|---|---|
| 机器 | 用户 MacBook Air M1（正向读取）；Cloud Agent Linux（无 ARW，仅单测） |
| 相机 | SONY ILCE-6700 |
| OS / Python（Cloud） | Linux / Python 3.12 |
| rawpy / LibRaw | rawpy 0.27.0（Cloud 已装）；用户 Mac 已用 rawpy 读通 |
| 测量命令 | `python scripts/read_arw.py <file.ARW> --json` |

## Phase 0 — ARW 读取（用户 Mac，2026-08-30）

用户路径（不在仓库内）：`/Users/a1-6/AIRawNoiseReduction/test-data/a6700/scene01/`

| 文件 | 尺寸 visible (W×H) | raw (W×H) | ISO | 位深 | Bayer | black | white | 读取耗时 (s) | 峰值内存 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|
| scene01_f01_iso3200.ARW | 6240×4168 | 6272×4168 | 3200 | 14 | RGGB | 512 | 16380 | 未记录 | 未记录 | 读通；预览颜色/亮度正常 |
| （同场景 iso6400） | 6240×4168 | 6272×4168 | 6400 | 14 | RGGB | 512 | 16380 | 未记录 | 未记录 | 读通；预览正常 |
| （同场景 iso10000） | 6240×4168 | 6272×4168 | 10000 | 14 | RGGB | 512 | 16380 | 未记录 | 未记录 | 读通；预览正常 |

填写说明：

- 文件：本地文件名，勿提交真实 RAW。
- 耗时 / 峰值内存：请在 Mac 上跑 `--json` 后把 `read_seconds` / `peak_rss_mb` 补进本表。

## Phase 1 — 预处理（待用户本机对 scene01 跑）

| 命令 | scene / ISO | N | 对齐 | pair 数 | 耗时 (s) | 备注 |
|---|---|---|---|---|---|---|
| `list_raw_dataset.py` | scene01 / 多 ISO | 待跑 | n/a | n/a | | Cloud 无 ARW |
| `build_pairs.py` | iso3200 / 6400 | 约 2 | 待跑 | | | N=2 平均 ≈1.4x，非 GT |
| `build_pairs.py` | iso10000 及其他 | 1 | skip | | | 不能平均 |
| `build_patches.py --size 256` | | | | | | 偶数对齐 |

已知数据约束（不是 benchmark 数字，但是后续训练必须记住）：

- 已拍 ISO：100, 200, 640, 1600, 3200, 6400, 10000（无 12800）
- 连拍：用户说明只有 ISO 3200 与 6400 有连拍，N 可能只有 2
- 低 ISO 100/200：辅助参考，不是绝对 GT

## Phase 2 — 训练 / 传统 baseline（待用户 Mac 填写）

划分（见 D013）：train=`scene02` `*_loo_*`，val=`scene03` `*_loo_*`。排除 scene01 与 cross-iso。

冒烟命令：

```bash
python scripts/train_denoise.py \
  --train ml-lab/datasets/generated/scene02/patches \
  --val ml-lab/datasets/generated/scene03/patches \
  --epochs 2 --limit-patches 256
```

全量会慢，请先冒烟。

| 项 | 冒烟 (--limit-patches 256) | 全量 | 备注 |
|---|---|---|---|
| 机器 | MacBook Air M1 | 同左 | Cloud 无真实 patch |
| device | 待填（应为 mps） | | 无 MPS 则 cpu |
| n_train / n_val | 待填 | scene02 ≈11520 / scene03 ≈11520 | 只计 loo |
| epoch 时间 (s) | 待填 | 待填 | 日志里的 time= |
| train L1 | 待填 | 待填 | |
| val L1 / val MSE | 待填 | 待填 | 2 场景会过拟合 |

同一批 val patch 对比（CORE_SPEC §16）。指标在**线性 Bayer [0,1]** 上，不是 RGB。

```bash
python scripts/compare_baseline.py \
  --val ml-lab/datasets/generated/scene03/patches \
  --ckpt models/a6700/model-v001/weights.pt \
  --limit-patches 32
```

| Method | n | L1 | MSE | PSNR (dB) | 备注 |
|---|---|---|---|---|---|
| A. identity（原始 noisy） | 待填 | | | | 下限 |
| B. gaussian packed σ=1（传统 baseline） | 待填 | | | | 分通道，不混 Bayer 相位 |
| C. AI model-v001 | 待填 | | | | 无权重则先空着 |

禁止填假数据。Cloud 仅用 mock 测通接口，不把 mock 数字写入本表。

成功标准：训得动 + val loss 下降 + 预览不崩。**不是**产品画质。
