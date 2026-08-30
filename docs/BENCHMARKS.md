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
