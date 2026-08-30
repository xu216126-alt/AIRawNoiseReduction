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
- 阶段：Phase 0
- 决策：`test-data/` 用 `.gitignore` 忽略 `*.ARW` 及大文件；目录只保留说明与 ISO 分层。
- 理由：ARW 体积大、含拍摄信息；仓库几乎无代码阶段也不该提交真实底片。用户在 Mac 上将 A6700 文件放入对应 ISO 目录后本地验证。
