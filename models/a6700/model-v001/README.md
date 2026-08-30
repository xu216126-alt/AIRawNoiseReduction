# model-v001

Phase 2 第一版：**极小** packed-RGGB residual CNN。目标是「Mac 上训得动」，不是产品画质。

| 项 | 值 |
|---|---|
| 输入 / 输出 | 4×(H/2)×(W/2) RGGB pack，Bayer 域 |
| 学习 | 预测噪声，`denoised = input - noise` |
| 宽度 / 深度 | 16 / 3 |
| 权重 | `weights.pt`（gitignore，不入库） |
| 配置 | `config.json`（训练时写出） |

不要覆盖本目录去做 v002。新产品写到 `models/a6700/model-v002/`。

ONNX / TFLite / Android 转换推迟到 Phase 3，见 `docs/DECISIONS.md` D015。
