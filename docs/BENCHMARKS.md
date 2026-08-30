# RAW AI Mobile — Benchmarks

> 所有性能结论必须有表内数据支撑（CORE_SPEC Rule 6）。
> Phase 0 先记录「读取」成本。没有真实 A6700 ARW 时只保留表头，禁止填假数据。

环境占位（有真实文件后再填）：

| 项 | 值 |
|---|---|
| 机器 | Cloud Agent Linux（无真实 ARW）；用户侧应为 MacBook Air M1 |
| OS / Python | Linux / Python 3.12.3（本环境） |
| rawpy / LibRaw | rawpy 0.27.0 已在本环境安装成功；正向读取待真实 ARW |
| 测量命令 | `python scripts/read_arw.py <file.ARW> --json` |

## Phase 0 — ARW 读取

| 文件 | 尺寸 (W×H) | ISO | 读取耗时 (s) | Bayer pattern | 峰值内存 | 备注 |
|---|---|---|---|---|---|---|
| | | | | | | 待真实 ARW |
| | | | | | | |
| | | | | | | |

填写说明：

- 文件：本地路径或文件名，勿提交真实 RAW。
- 尺寸：metadata 中的 visible width × height。
- ISO：EXIF / metadata；读不到则写 `null` 并在备注说明。
- 读取耗时：脚本打印的 `read_seconds`（含 imread + 取出 Bayer，不含预览则注明）。
- Bayer pattern：如 `RGGB`。
- 峰值内存：脚本打印的 `peak_rss_mb`（进程 RSS，平台单位已换算为 MB）。

## 后续阶段（尚未开始）

Phase 1+ 的预处理、训练、Android tile 推理表在进入对应 Phase 后再加，不预先编造数字。
