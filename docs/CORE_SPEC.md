# RAW AI Mobile MVP — Core Project Specification

> 项目代号：RAW AI Mobile
> 文档定位：这是本项目的核心指导文件，供 Cursor / Claude Code / Codex / 其他 AI 编程工具作为长期开发上下文使用。
> 当前项目阶段：MVP / 技术可行性验证
> 开发者规模：1 人
> 当前设备：Sony A6700 + Android 手机 + MacBook Air M1
> 首要原则：先验证核心假设，再扩展功能；优先复用现有底层能力，不重复造轮子。

---

## 0. 给 AI 开发助手的最高优先级指令

你正在协助开发一个“手机端相机 RAW AI 降噪工具”，而不是一个通用照片编辑器。

项目核心价值只有一个：

> 用户将 Sony A6700 拍摄的 ARW RAW 文件导入 Android 手机后，可以在手机本地获得明显优于原始 RAW/传统降噪的高 ISO 降噪结果，并保留足够的高位深后期空间，然后导出 TIFF/JPEG。

任何开发决策都必须优先考虑：

1. 是否直接服务于 RAW → AI 降噪 → 导出的核心闭环。
2. 是否适合单人开发。
3. 是否可以复用成熟的开源库/系统能力，而不是自己从零实现。
4. 是否能帮助尽快验证“画质价值”和“用户愿意使用”的核心假设。
5. 是否会引入明显的长期架构债务。

如果一个功能不能明显增强以上目标，MVP 阶段默认不做。

不要自行扩大需求，不要擅自加入社交、云相册、复杂修图、订阅体系、批量工作流等非核心功能。

---

# 1. 产品定义

## 1.1 产品一句话

手机上的相机 RAW AI 降噪工具。

## 1.2 用户场景

用户使用 Sony A6700 在高 ISO 下拍摄照片，例如 ISO 3200 / 6400 / 12800。用户将 ARW 文件传输到 Android 手机，在手机上导入 RAW，并执行 AI 降噪。用户可以查看原图与 AI 结果的细节差异，然后导出高位深结果到其他后期软件继续处理。

## 1.3 第一版目标

只解决一个问题：

> “高 ISO 相机 RAW 在手机上能否得到明显更干净、同时保持真实细节的结果？”

第一版产品必须优先证明：

- RAW 文件可以稳定导入。
- RAW 元数据可以读取。
- Sony A6700 ARW 可以被正确处理。
- AI 降噪模型可以在 Android 设备本地运行。
- 结果没有明显塑料感、过度锐化或 AI 幻觉纹理。
- 用户能够通过 Before/After 直观看到变化。
- 可以导出 16-bit TIFF 和 JPEG。

---

# 2. 明确的 MVP 范围

## 2.1 必须实现

### 输入
- Sony A6700 ARW RAW
- 本地文件选择器
- 文件基础信息读取
- ISO、尺寸等 metadata 展示

### RAW Pipeline
- RAW 文件解析
- Bayer RAW 数据访问
- 黑电平/白电平等必要信息读取
- RAW 到内部线性高位深工作空间
- 与 RAW 数据匹配的基础 demosaic 路径

### AI
- RAW/Bayer 域降噪模型
- 支持 ISO 依赖的降噪强度
- Tile-based inference
- Android 本地推理
- 模型版本管理

### UI
- 导入
- 处理
- Before/After 对比
- 降噪强度
- 基础处理状态
- 导出

### 输出
- 16-bit TIFF
- JPEG
- 输出时避免不必要的 8-bit 中间损失

## 2.2 第二阶段再做

- 曝光
- 白平衡
- 高光
- 阴影
- 对比度
- 更好的 RAW 工作流
- RAW 参数项目文件
- 更高效 GPU/NNAPI 推理
- 更多 Sony 机型

## 2.3 MVP 明确不做

- Android 原生相机拍摄
- iOS
- 多品牌相机同时支持
- 完整 Lightroom 级编辑器
- LUT
- HSL
- 曲线
- 局部蒙版
- 人像 AI
- 天空 AI
- 超分辨率
- AI 生成人像/纹理
- 云端推理
- 社交功能
- 云相册
- 在线同步
- 社区
- 复杂账号体系
- 批量处理
- 镜头校正数据库
- 完整色彩科学系统

---

# 3. 为什么只做 Sony A6700 + Android

当前拥有的真实设备：

- Sony A6700
- Android 手机
- MacBook Air M1

项目不要求为了 MVP 购买新硬件。

Sony A6700 的好处：

- 有真实机器可以持续采集训练/验证数据。
- 同一相机可以构造一致的实验条件。
- 第一阶段只需要研究单一传感器及其 RAW 特性。
- 典型 Bayer RAW，避免第一阶段同时处理 Fujifilm X-Trans 等更复杂 CFA。

Android 的优势：

- 当前开发设备已有。
- 产品首先验证本地 RAW 推理是否可行，而不是验证 iOS 商业生态。

未来再扩展 iOS 与更多相机。

---

# 4. 总体技术架构

建议采用以下逻辑层次：

```text
RAW File
  ↓
RAW Decoder / Metadata Reader
  ↓
Camera Profile / RAW Normalization
  ↓
Bayer RAW Tensor
  ↓
AI Denoise Model
  ↓
Denoised Linear Bayer / RAW-like Buffer
  ↓
Demosaic
  ↓
High Bit Depth Working Buffer
  ↓
Optional Basic Adjustments
  ↓
Export
  ├─ 16-bit TIFF
  └─ JPEG
```

Android App 内部建议分层：

```text
ui/
  Import
  Processing
  Viewer
  Export

raw/
  RawReader
  MetadataParser
  RawNormalizer
  CameraProfile

ml/
  DenoiseModel
  InferenceEngine
  TileProcessor
  ModelManager

pipeline/
  RawPipeline
  PreviewPipeline
  FullResolutionPipeline

export/
  TiffExporter
  JpegExporter

core/
  ProjectState
  Logging
  Performance
```

不要让 UI 直接调用底层 RAW/AI 逻辑。必须通过明确的 service/pipeline 层连接。

---

# 5. RAW 解码策略

## 5.1 第一原则

优先使用成熟 RAW 解码能力。

候选方向包括：

- Android/系统可用 RAW 能力
- LibRaw 或其他成熟 RAW 解码库
- 原生 C/C++ 库通过 JNI/NDK 集成

不要在 MVP 阶段自己实现 ARW 解码器。

## 5.2 必须验证的数据

对 A6700 ARW 至少确认：

- image width
- image height
- bit depth
- Bayer/CFA pattern
- ISO
- black level
- white level
- color metadata（能获取多少就获取多少）
- orientation
- capture timestamp（可选）

所有 RAW metadata 都应该在内部以结构化对象保存，不允许在 UI 层散落解析逻辑。

示意：

```kotlin
data class RawMetadata(
    val width: Int,
    val height: Int,
    val bitDepth: Int,
    val iso: Int?,
    val blackLevel: Float?,
    val whiteLevel: Float?,
    val cfaPattern: CfaPattern,
    val orientation: Int
)
```

以上只是设计示意，可根据最终技术栈调整。

---

# 6. AI 降噪核心策略

## 6.1 第一版不追求“复刻 DeepPRIME"

DeepPRIME 是长期积累的商业系统。本项目第一阶段的目标不是复制其内部实现，而是验证：

> 用较小的 RAW AI denoising network 是否可以在手机本地得到明显的高 ISO 画质提升。

## 6.2 第一版模型

优先尝试：

- Bayer/RAW 输入
- 轻量 U-Net / ResNet-like / NAF-like 等适合移动推理的架构
- FP16 或 INT8 可部署版本
- residual learning
- tile inference

第一版优先级：

```text
真实细节保留 > 噪声消除 > 极致锐度 > 推理速度
```

## 6.3 严禁的行为

模型不得为了“看起来更清晰”而主动创造明显不存在的纹理。

重点避免：

- 人脸假纹理
- 发丝幻觉
- 建筑纹理幻觉
- 星星/灯光伪造
- 规则图案重复
- 强烈塑料感
- 过度锐化 halo

产品定位是摄影后期，不是生成式图片增强。

---

# 7. 训练数据计划

## 7.1 数据原则

最重要的是高质量真实数据，而不是盲目追求数量。

第一阶段只采集自己的 A6700 数据。

建议场景覆盖：

- 人脸/皮肤
- 头发
- 树叶
- 建筑
- 文字
- 布料
- 天空
- 纯色墙面
- 阴影
- 夜景
- 细小灯光
- 高反差场景

## 7.2 ISO 范围

重点：

- ISO 3200
- ISO 6400
- ISO 12800

可扩展：

- ISO 1600
- ISO 25600

## 7.3 Ground Truth 策略

优先尝试真实多帧平均：

```text
固定机位
固定对焦
固定白平衡
固定场景
固定构图

同一 ISO 连续拍摄 N 张
        ↓
配准
        ↓
多帧平均
        ↓
近似 clean reference
```

早期实验也可以用低 ISO 长曝光作为辅助参考，但不能默认认为低 ISO 单帧就是绝对 Ground Truth。

## 7.4 数据集切片

完整 RAW 不直接用于每次训练。

推荐：

```text
RAW
 ↓
Normalize
 ↓
Random Crop
 ↓
256×256 / 512×512 patch
 ↓
Training
```

必须保持 Bayer 结构一致。

不要随意把 Bayer RAW 先 demosaic 成 RGB 再当作第一版 RAW denoise 输入。

---

# 8. 训练与验证策略

开发训练主要在 MacBook Air M1 上进行。

第一阶段不追求巨型模型。

建议按如下顺序：

```text
Baseline
 ↓
小模型
 ↓
验证真实提升
 ↓
优化数据
 ↓
优化模型
 ↓
再考虑部署优化
```

训练工具可以使用：

- Python
- NumPy
- PyTorch
- OpenCV（用于必要的数据处理/对齐）

模型部署转换方向：

```text
PyTorch
 ↓
ONNX（如需要）
 ↓
TensorFlow Lite / ONNX Runtime Mobile / Android NNAPI / GPU
```

最终具体后端根据 Android 目标设备实际性能测试决定。

不要因为某一种推理框架“理论上更好”就在早期提前重构。先让端到端模型跑起来。

---

# 9. Android 推理架构

## 9.1 第一版目标

优先稳定运行，不追求极限性能。

允许：

- 单张 RAW 处理 10～30 秒
- 预览先低分辨率
- 全尺寸后台处理

## 9.2 双阶段处理

### Preview

```text
RAW
 ↓
Downsample / smaller tiles
 ↓
AI
 ↓
Fast Preview
```

### Full Resolution

```text
RAW
 ↓
Tile Processor
 ↓
AI
 ↓
Stitch
 ↓
Full Resolution Output
```

## 9.3 Tile 处理

避免一次把整张 26MP RAW 送入模型。

需要：

- tile size 可配置
- overlap 可配置
- border handling
- 无明显 stitching seam
- 内存峰值监控

默认可以从 256 / 512 / 1024 等尺寸做 benchmark，不要预先假设最佳值。

---

# 10. UI / UX 要求

## 首页

只保留：

> 导入 RAW

## 处理页面

核心视觉必须是 Before / After。

建议支持：

- 左右滑块
- 100% 细节观察
- 放大查看
- 原图 / AI结果切换
- 当前 ISO / 分辨率显示
- AI处理进度

## MVP 处理控制

第一版只有：

- AI 降噪开/关
- 降噪强度（可选）
- 导出

如果模型质量在固定强度下足够稳定，可以第一版完全取消强度滑块。

## 第二版才加入

- 曝光
- 白平衡
- 高光
- 阴影

---

# 11. 输出策略

第一版不要试图生成真正意义上的 CR3/ARW/NEF 等相机原生 RAW。

内部采用：

```text
Original RAW
+
Denoised working buffer
+
Edit parameters
```

但 MVP 可以先简化为：

```text
ARW
 ↓
AI Denoise
 ↓
16-bit TIFF / JPEG
```

只要 TIFF 保持足够高的位深和线性/合理色彩空间，就能让用户继续进入其他后期软件。

后续再研究：

> “如何让 AI 降噪结果成为可重复计算的非破坏性 RAW workflow。”

---

# 12. 项目数据结构

建议保留以下核心对象：

```text
RawAsset
  - uri/path
  - camera
  - metadata
  - hash

DenoiseConfig
  - modelVersion
  - strength
  - tileSize

ProcessingResult
  - sourceHash
  - modelVersion
  - outputPath
  - processingTime
  - peakMemory

ProjectState
  - sourceRaw
  - denoiseConfig
  - futureEditParams
```

模型必须拥有明确 version，例如：

```text
model-a6700-v001
model-a6700-v002
```

这样以后重新比较模型不会混乱。

---

# 13. 目录结构建议

```text
raw-ai-mobile/

  android-app/
    app/
    core/
    raw/
    ml/
    pipeline/
    export/
    ui/

  ml-lab/
    datasets/
    preprocessing/
    training/
    evaluation/
    conversion/
    benchmarks/

  test-data/
    a6700/
      iso3200/
      iso6400/
      iso12800/

  models/
    a6700/
      model-v001/
      model-v002/

  docs/
    CORE_SPEC.md
    DECISIONS.md
    BENCHMARKS.md
    TODO.md

  scripts/

  README.md
```

实际目录可以根据技术栈调整，但逻辑职责必须保持清晰。

---

# 14. 开发阶段划分

## Phase 0 — RAW 技术验证

目标：

> 在 Mac 上成功读取 A6700 ARW，并得到正确 Bayer RAW / metadata。

验收：

- ARW 能读取
- Bayer pattern 正确
- ISO 正确
- 尺寸正确
- 能生成基础预览

禁止：开始做复杂 UI。

---

## Phase 1 — Dataset Pipeline

目标：

> 能自动把 RAW 转成训练所需 patch。

验收：

- 多帧数据可组织
- clean/noisy pair 可生成
- patch 可批量生成
- dataset 可以 repeatably regenerate

---

## Phase 2 — AI Baseline

目标：

> 在 Mac 上训练出第一个可见效果的 denoiser。

验收：

- ISO 3200 有明显提升
- ISO 6400 有明显提升
- ISO 12800 不出现严重幻觉
- 与传统降噪 baseline 做对比

---

## Phase 3 — Android Inference

目标：

> 模型能在真实 Android 设备上推理。

验收：

- 模型正确加载
- 小图成功推理
- tile 推理成功
- Full-resolution 成功
- 无明显 seam
- 内存稳定

---

## Phase 4 — MVP App

目标：

> 普通用户能够从文件导入 ARW，并看到 AI 前后效果。

验收流程：

```text
选 ARW
 ↓
看到预览
 ↓
点击 AI Denoise
 ↓
等待
 ↓
查看 Before / After
 ↓
导出 TIFF/JPEG
```

---

## Phase 5 — 用户验证

目标：

> 找真实摄影用户判断效果是否有实际价值。

不要先问：

> “这个 App 好不好？”

应该测试：

- 用户是否愿意上传/导入 RAW
- 用户是否愿意再次处理
- 用户是否认为细节明显更好
- 用户是否愿意把结果用于正式照片
- 用户是否愿意付费

---

# 15. 评价指标

不要只看 PSNR。

建议至少同时观察：

### 技术指标
- PSNR
- SSIM
- LPIPS（如资源允许）
- 推理时间
- 峰值内存
- 输出分辨率

### 摄影质量
- 色度噪声
- 亮度噪声
- 细节保持
- 边缘保持
- 纹理真实性
- 高光/暗部稳定性
- AI 幻觉

### 用户指标
- Before/After 偏好率
- 二次使用率
- 导出率
- 正式照片采用率
- 付费意愿

---

# 16. Baseline 对比要求

任何模型升级都必须与以下结果至少做一次对比：

```text
A. 原始 RAW / 基础 RAW 输出
B. 传统降噪 baseline
C. 当前 AI 模型
```

不能只因为“新模型比旧模型好”就认为成功。

必须持续证明：

> 当前模型是否真的让最终照片更好。

---

# 17. AI Coding Assistant 工作规则

Cursor / Claude Code / Codex 等工具必须遵循：

## Rule 1
先阅读本核心文件，再修改代码。

## Rule 2
每次开发前先确认当前任务属于哪个 Phase。

## Rule 3
不要擅自扩大 MVP。

## Rule 4
优先最小改动，不进行无必要的大规模重构。

## Rule 5
任何底层库引入都需要说明：
- 为什么需要
- 为什么不能使用现有库
- 对 APK size 的影响
- 对 license 的影响
- 对维护成本的影响

## Rule 6
任何性能优化必须基于 benchmark，不允许凭感觉。

## Rule 7
任何 AI 模型修改必须保留旧模型用于 A/B 对比。

## Rule 8
所有关键算法都要提供最小可测试入口。

## Rule 9
不要把实验代码直接混入正式 Android UI 逻辑。

## Rule 10
遇到架构不确定问题，优先做一个最小实验验证，而不是直接实现完整方案。

---

# 18. 每个 AI Coding Task 的标准流程

任何 Coding Agent 接收到任务时，按以下顺序执行：

```text
1. 阅读 CORE_SPEC.md
2. 判断当前 Phase
3. 找出当前代码入口
4. 明确输入/输出
5. 先写最小验证
6. 实现
7. 编译/测试
8. 记录 benchmark
9. 更新 TODO / DECISIONS
10. 再进行下一步
```

不要一次完成跨越多个 Phase 的工作。

---

# 19. 当前最优先 TODO

优先级从高到低：

## P0
- [ ] 建立项目仓库
- [ ] 建立 CORE_SPEC.md
- [ ] 安装 Android 开发环境
- [ ] 找到可用 Android RAW/ARW 解码路径
- [ ] 用 A6700 ARW 做最小读取实验
- [ ] 输出 Bayer 数据与 metadata

## P1
- [ ] 建立 A6700 RAW dataset 目录
- [ ] 采集 ISO 3200/6400/12800 数据
- [ ] 建立多帧参考实验
- [ ] 建立 Python preprocessing
- [ ] 建立 baseline denoise

## P2
- [ ] 第一版小型 RAW denoise model
- [ ] Mac M1 本地训练
- [ ] A/B 图像质量评估
- [ ] 模型转换
- [ ] Android 小图推理

## P3
- [ ] Tile inference
- [ ] Full-resolution processing
- [ ] Before/After UI
- [ ] TIFF/JPEG export

## P4
- [ ] 真实用户测试
- [ ] 收集失败案例
- [ ] 继续训练/优化
- [ ] 判断是否进入 V2

---

# 20. 当前明确的“不要做”清单

当开发过程中出现以下想法时，默认推迟：

- “顺便把曲线也做了”
- “顺便做一个完整 RAW 编辑器”
- “顺便支持 Canon/Nikon”
- “顺便做 iPhone”
- “顺便做云端”
- “顺便支持批量”
- “顺便做一个照片管理器”
- “顺便加入 AI 超分”

理由只有一个：

> 当前最大未知数不是功能多少，而是 RAW AI 降噪本身能否形成明显价值。

---

# 21. 成功标准

MVP 不以“代码完成”为成功。

真正的成功标准是：

### 技术成功

```text
A6700 ARW
    ↓
Android
    ↓
AI Denoise
    ↓
Full Resolution
    ↓
TIFF/JPEG
```

全流程稳定运行。

### 画质成功

在 ISO 6400 / 12800 等典型高 ISO 样本上，经过盲测，用户能够明显偏好 AI 结果，并且没有严重的纹理幻觉。

### 产品成功

真实摄影用户愿意：

> 把自己的 RAW 导入手机 → 使用降噪 → 导出结果 → 再次使用。

### 商业成功

存在一批用户明确认为：

> “这个效果值得我付钱。”

只有在这些条件至少部分成立以后，才值得继续投资多相机、多平台、完整 RAW 编辑等方向。

---

# 22. 当前项目的核心思想

最终不要忘记项目真正要解决的问题：

> **不是让照片“看起来更锐”，而是让相机 RAW 里的有效信号从高 ISO 噪声中被更好地恢复出来。**

> **不是做一个 AI 图片增强器，而是做一个摄影师可以信任的 RAW 降噪工具。**

> **不是一开始做成 DxO，而是先用最小产品证明“移动端 RAW AI 降噪”这个核心价值成立。**

---

# 23. 后续演进路线（非 MVP）

```text
A6700 + Android
       ↓
验证 AI 降噪价值
       ↓
更多 Sony
       ↓
Camera Profiles
       ↓
Canon / Nikon / Fuji
       ↓
更成熟 RAW workflow
       ↓
iOS
       ↓
真正的移动端 RAW AI Processing Platform
```

这部分只有在 MVP 被验证后才进入开发。

---

# 24. AI 助手开始编码前的确认模板

每次 AI 助手开始一个新任务时，可以先输出：

```text
当前 Phase：
本次任务：
输入：
输出：
是否属于 MVP：是/否
依赖的新库：
验证方法：
完成标准：
```

完成后输出：

```text
已完成：
测试结果：
Benchmark：
已知问题：
下一步：
```

这样可以避免 AI coding agent 在长时间开发中逐渐偏离最初产品目标。

---

# 25. 最终原则

**先证明画质，再优化性能；先证明价值，再扩展兼容性；先完成闭环，再增加功能。**
