# RAW AI Mobile — 可执行 TODO

> 来源：`docs/CORE_SPEC.md` §14 / §19。本文只做清单，不替代 CORE_SPEC。
> **当前只做 Phase 1 — Dataset Pipeline。禁止跨 Phase 做训练 / Android App / 复杂 UI。**

---

## 当前焦点

- 阶段：Phase 1 — Dataset Pipeline
- 目标：按已确认的 `scene01_f01_iso3200.ARW` 命名，落地最小可重复的多帧组织 / 对齐 / 平均 / patch 入口
- 入口：
  - `python scripts/list_raw_dataset.py test-data/a6700`
  - `python scripts/build_pairs.py test-data/a6700 --out ml-lab/datasets/generated`
  - `python scripts/build_patches.py ml-lab/datasets/generated --size 256 --out ml-lab/datasets/generated/patches`
- 不做：训练、模型、Android UI、自写 ARW decoder、完整编辑器

---

## P0 — Phase 0（已完成读取验证）

- [x] 建立项目仓库（GitHub: `xu216126-alt/AIRawNoiseReduction`）
- [x] 建立 `docs/CORE_SPEC.md` 与 AI Coding Agent 指导
- [x] 建立开发安排文档（`TODO.md` / `DECISIONS.md` / `BENCHMARKS.md`）
- [x] 按 CORE_SPEC §13 建立目录骨架（仅占位，无假实现）
- [x] 选定 Mac 侧 RAW 解码路径：Python + rawpy（LibRaw），禁止自写 ARW decoder
- [x] 提供最小可测试 RAW 读取入口（`scripts/read_arw.py` / `ml-lab/raw_io/read_arw.py`）
- [x] 用真实 A6700 ARW 做最小读取实验（用户 Mac，`scene01`；Cloud 无样张）
- [x] 确认 Bayer pattern / ISO / 尺寸 / black / white level（见 `docs/BENCHMARKS.md`）
- [x] 用真实文件填写 `docs/BENCHMARKS.md`（读取结果；耗时/峰值内存待用户本机补）
- [ ] 安装 Android 开发环境（**推迟到 Phase 3**）
- [ ] 找到可用 Android RAW/ARW 解码路径（**推迟到 Phase 3**）

## P1 — Phase 1 Dataset Pipeline（进行中）

- [x] 建立 A6700 RAW 组织方式（`sceneXX/` + `sceneXX_fYY_isoZZZZ.ARW`，不再强迫 `iso3200/` 子目录）
- [x] 用户已采集 scene01：ISO 100 / 200 / 640 / 1600 / 3200 / 6400 / 10000（12800 未拍）
- [x] 多帧发现 / 分组 CLI（`scripts/list_raw_dataset.py`）
- [x] 同一 ISO 多帧：Bayer 域对齐 + 平均（N>=2；N=1 跳过并说明）
- [x] 配对：leave-one-out + cross-ISO（平均图当 weak clean；noisy 用其他 ISO 单帧）
- [x] Bayer patch 切片入口（256/512，偶数对齐）
- [ ] 用户在 Mac 上对真实 `scene01` 跑通 pairs / patches（Cloud 无 ARW）
- [ ] 补拍连拍到 **8+ 帧**（当前 ISO 3200/6400 大约只有 2 帧）
- [ ] 建立传统降噪 baseline（属后续对比，本轮不做）
- [ ] dataset 用真实 ARW 在本机完整 regenerate 一次并填 benchmark

## P2 — Phase 2 AI Baseline（未开始）

- [ ] 第一版小型 RAW denoise model
- [ ] Mac M1 本地训练
- [ ] A/B 图像质量评估（含传统 baseline）
- [ ] 模型转换（部署格式待 Phase 3 实测再定）
- [ ] Android 小图推理（属 Phase 3 前置，此处仅作后续衔接）

## P3 — Phase 3 Android Inference + Phase 4 App（未开始）

- [ ] Tile inference
- [ ] Full-resolution processing
- [ ] Before/After UI
- [ ] TIFF / JPEG export

## P4 — Phase 5 用户验证（未开始）

- [ ] 真实用户测试
- [ ] 收集失败案例
- [ ] 继续训练/优化
- [ ] 判断是否进入 V2

---

## 本轮明确不做

- 训练模型、Android、UI、自写 decoder、多品牌、云端
- 一次做完 Phase 2
- 把 2 帧平均吹成高质量 GT
- 完整编辑器 / iOS / 社交 / 批处理 / 超分
