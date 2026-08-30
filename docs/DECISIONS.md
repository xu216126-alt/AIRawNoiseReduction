# RAW AI Mobile — 决策记录

> 只记录已做出的选择与理由。CORE_SPEC 仍是最高约束。

---

## D001 — 当前只做 Phase 0，先在 Mac 侧读 RAW

- 日期：2026-08-30
- 阶段：Phase 0
- 决策：先在 Mac / 本地 Python 环境验证 A6700 ARW 可读，再考虑 Android。
- 理由：
  - CORE_SPEC §14 Phase 0 验收是「Mac 上成功读取 ARW + Bayer + metadata」，并禁止开始复杂 UI。
  - 真实设备约束是 Sony A6700 + Android + MacBook Air M1；Cloud Agent 是 Linux，没有真机与真 ARW。
  - RAW 解码与 metadata 结构是后续 dataset / 训练 / Android 推理的共同前置。Mac 侧失败则 Android 侧没有意义。
- 不做：本阶段不装 Android SDK、不写 JNI、不搭 App UI。

## D002 — 解码路径选用 rawpy / LibRaw，禁止自写 ARW decoder

- 日期：2026-08-30
- 阶段：Phase 0
- 决策：Phase 0 使用 **Python + rawpy（底层 LibRaw）** 读取 ARW。
- 为什么需要：必须拿到 Bayer 平面、CFA、black/white level、尺寸、位深；这是 CORE_SPEC §5 的硬验收。
- 为什么不用现有库：仓库里没有解码实现；MVP 明确禁止自写 ARW decoder。
- 为什么不是 Android 系统 RAW API：那是 Phase 3 的设备侧问题；Phase 0 要先在桌面得到正确数据作为对照。
- 对 APK size 的影响：本决策只作用于 `ml-lab/`，**不进入 APK**。Android 侧解码库另立决策。
- License：
  - rawpy：MIT
  - LibRaw：LGPL-2.1 / CDDL-1.0（由 rawpy 动态链接，桌面实验可接受）
  - 若未来在 Android 静态链入 LibRaw，需要单独评估 license 与体积，不在本决策范围内。
- 维护成本：成熟库，覆盖 Sony ARW；比自维护 decoder 低一个数量级。
- 依赖边界：`rawpy`、`numpy`；预览用 `Pillow`。不引入 PyTorch / OpenCV / 训练栈。
- ISO / orientation：rawpy 对 EXIF 暴露不稳定。用可选的纯 Python 库 `exifread`（BSD）补 ISO、orientation、时间戳；缺失时字段为 `null`，不假装读到。
- 回退：若某环境 `pip install rawpy` 失败，保留纯 Python CLI 入口与 `requirements.txt`，打印安装说明并以非 0 退出。不改为手写 decoder。
- 验证（Cloud Agent Linux，2026-08-30）：`pip install -r ml-lab/requirements.txt` 成功，得到 rawpy 0.27.0；`import rawpy` 成功。无真实 A6700 ARW，故未做正向读取；无路径 / 假文件均以非 0 退出。

## D003 — 暂缓 Android UI 与 App 工程

- 日期：2026-08-30
- 阶段：Phase 0
- 决策：`android-app/` 只放说明 README，不创建假 Activity / 假 JNI。
- 理由：CORE_SPEC §14 Phase 0 禁止复杂 UI；§20 明确不要「顺便做完整编辑器」。没有正确 Bayer 数据之前，UI 无法验证核心假设。
- 复评时机：Phase 3（设备推理）/ Phase 4（导入 → Before/After → 导出）。

## D004 — 预览只用于 Phase 0 验收，不是产品 demosaic

- 日期：2026-08-30
- 阶段：Phase 0
- 决策：`--preview` 调用 rawpy 的基础 `postprocess()` 仅生成核查看图。
- 理由：Phase 0 验收包含「能生成基础预览」。这不是产品色彩科学，也不进入 Android pipeline。
- 约束：代码与文档必须标明 verification-only；后续 demosaic 路径另做。

## D005 — 真实 ARW 不入库

- 日期：2026-08-30
- 阶段：Phase 0（Phase 1 仍有效）
- 决策：`test-data/` 用 `.gitignore` 忽略 `*.ARW` 及大文件；`ml-lab/datasets/generated/` 忽略 npy / 再生产物。
- 理由：ARW 体积大、含拍摄信息；npy 成对 Bayer 也很大。用户在本机放置与 regenerate。
- 目录（Phase 1 更新）：优先 `test-data/a6700/scene01/`，**不再强迫** `iso3200/` 子目录。旧 ISO 分层仍可被递归扫描命中。

## D006 — Phase 1 对齐依赖 opencv-python-headless（CORE_SPEC Rule 5）

- 日期：2026-08-30
- 阶段：Phase 1
- 决策：多帧平移估计使用 **opencv-python-headless** 的相位相关，失败再试 ECC（仅 translation）。
- 为什么需要：同一 ISO 连拍必须在 Bayer/线性域对齐后才能平均；numpy / rawpy 都不提供配准。
- 为什么不用现有库：仓库内无配准实现。禁止为 MVP 手写 correlator。
- 为什么 headless：桌面批处理不需要 GUI/Qt，体积与依赖更小。
- 对 APK size 的影响：**不进入 APK**。仅 `ml-lab/`。
- License：Apache-2.0。
- 维护成本：一个 pip 依赖；对齐失败则记录并跳过，不静默输出错位平均。
- 约束：位移四舍五入到 **偶数 Bayer 像素**，避免 RGGB 相位被破坏。不做 demosaic 后再当 RAW。相位相关使用 Hanning 窗。
- 验证（Cloud Agent Linux，2026-08-30）：`opencv-python-headless` 5.0.0.93 安装成功；`python -m unittest discover -s ml-lab -p "test_*.py"` 39 tests OK（mock Bayer / 假文件名，无真实 ARW）。

## D007 — 文件命名：`sceneXX_fYY_isoZZZZ.ARW`

- 日期：2026-08-30
- 阶段：Phase 1
- 决策：扫描 `test-data/a6700/**/*.{ARW,arw}`，只把匹配
  `scene01_f01_iso3200.ARW`（`{scene}_f{frame}_iso{iso}`）的文件编入分组。
- 理由：用户已按此命名拍完 scene01；比相机默认 `DSC0xxxx.ARW` + ISO 子目录更适合多帧/多 ISO。
- 未匹配文件名会列入 unmatched，不假装是某一组。

## D008 — N=2 只做最小实验，不把平均当高质量 GT

- 日期：2026-08-30
- 阶段：Phase 1
- 决策：
  - N>=2 才对齐/平均；N=1 明确 skip（ISO 10000 等当前可能只有单帧）。
  - 2 帧平均噪声大约只降 **√2 ≈ 1.4x**，**不是**高质量 GT。
  - 禁止：把参与平均的帧再当 noisy、去配「含自己的平均图」（泄漏）。
- 用户现状：ISO 3200 / 6400 大约各 2 帧连拍；ISO 10000 及其他可能单帧。
- 建议：补拍到 **8+ 帧** 后再认真谈 clean reference。

## D009 — 默认配对：leave-one-out + cross-ISO weak clean

- 日期：2026-08-30
- 阶段：Phase 1
- 决策：默认写出两类 pair：
  1. **leave-one-out**：noisy = f_i，clean = 仅其余帧的平均。N=2 时即 f01 vs f02（clean 仍是单帧，很吵）。
  2. **cross-ISO**：某 ISO 的多帧平均当 **weak clean**；noisy 用**同一场景其他 ISO 的单帧**。
- 低 ISO 100 / 200：只作辅助参考，**不能当绝对 GT**（曝光/噪声模型不同）。
- 输出约定（`ml-lab/datasets/generated/`）：
  - `manifest.json` + 每组 `group.json`
  - `average.npy` / `ref.npy` / `pairs/*/noisy.npy|clean.npy|pair.json`
  - 数值：float32，线性 `[0,1]` = `(raw - black) / (white - black)`
  - 大文件 gitignore，不入库

## D010 — 进入 Phase 1，仍不做训练 / Android

- 日期：2026-08-30
- 阶段：Phase 1
- 决策：Phase 0 用户 Mac 读取验证已通过，本阶段只做 dataset pipeline。
- 不做：训练、模型、Android UI、自写 decoder、完整编辑器、一次做完 Phase 2。

## D011 — 进入 Phase 2，只做最小训练入口

- 日期：2026-08-30
- 阶段：Phase 2
- 决策：在 Mac 上落地最小 Bayer denoiser 训练 / patch 推理 / 传统 baseline 对比。不进入 Android。
- 理由：CORE_SPEC §14 Phase 2 验收是「Mac 上训练出第一个可见效果的 denoiser」并与传统 baseline 对比。Cloud 无 ARW/npy，脚本必须在用户 Mac 上可跑。
- 成功标准（本阶段）：训得动 + val loss 下降 + 预览没有崩。**不是**产品画质。2 个场景会过拟合。
- 不做：Android、tile 产品化、完整 U-Net、GAN/扩散、超分、RGB 先 demosaic 再训、云端、多品牌。

## D012 — 4 通道 RGGB pack + 极小 residual CNN（model-v001）

- 日期：2026-08-30
- 阶段：Phase 2
- 决策：
  - 输入/输出：把 256×256 Bayer mosaic **pack 成 4×128×128**（R, G1, G2, B），保持相位。
  - 不采用 1 通道 mosaic 卷积（容易混相位）；也不先 demosaic 成 RGB 再训。
  - 学习：预测噪声，`denoised = input - noise`（residual learning）。
  - 架构：`TinyBayerResDenoiser`，width=16、depth=3。先证明能训，不追求画质。
  - 版本目录：`models/a6700/model-v001/`。权重 gitignore。新产品写 `model-v002/`，不覆盖 v001。
- 理由：CORE_SPEC §6 要求 Bayer/RAW 输入、residual、轻量网络；M1 上短 epoch 必须数分钟到一两小时可跑完。

## D013 — train/val 按场景划分，只用 leave-one-out

- 日期：2026-08-30
- 阶段：Phase 2
- 决策：
  - train：`scene02` 的 `*_loo_*` patch
  - val：`scene03` 的 `*_loo_*` patch（跨场景，才能看过拟合）
  - 排除：`scene01`（N=2，clean 太吵）、任何 `*cross-iso*` / `*__clean_iso*`
  - 不要把同一场景 patch 随机打乱混进 val 当唯一划分
- 理由：同场景随机划分会泄漏纹理，val 数字好看但没有泛化信息。cross-ISO 曝光/噪声模型不同，本阶段不进默认训练。

## D014 — 引入 torch（桌面训练，不进 APK）（CORE_SPEC Rule 5）

- 日期：2026-08-30
- 阶段：Phase 2
- 决策：`ml-lab/requirements.txt` 增加 `torch>=2.0.0`，不锁死过大版本，不引入 Lightning / wandb。
- 为什么需要：CORE_SPEC §8 指定 PyTorch 做训练。
- 为什么不用现有库：仓库内无训练实现；numpy/opencv 不能训练神经网络。
- 对 APK size 的影响：**不进入 APK**。仅 `ml-lab/`。
- License：BSD-style（PyTorch）。
- 维护成本：一条 pip；轮子体积大（桌面可接受）。Mac M1 用 PyPI 轮子走 MPS；无 CUDA 则 CPU。
- 设备：`MPS → CUDA → CPU`。
- 验证（Cloud Agent Linux，2026-08-30）：`pip install torch --index-url https://download.pytorch.org/whl/cpu` 得到 torch 2.13.0+cpu；`python -m unittest discover -s ml-lab -p "test_*.py"` **57 tests OK**（mock 256×256 Bayer、只收 `*_loo_*`、排除 cross-iso/scene01、limit-patches、1 epoch 训练环、infer、传统高斯对比）。无真实 patch，不把 mock 数字写入 BENCHMARKS。

## D015 — 部署转换 / Android 推迟到 Phase 3

- 日期：2026-08-30
- 阶段：Phase 2
- 决策：本阶段不做 ONNX / TFLite / NNAPI / Android 推理。`scripts/infer_patch.py` 只做桌面 patch 级推理，供以后 A/B。
- 复评时机：Phase 3，按目标机实测再选后端（CORE_SPEC §8 / Rule 10）。
