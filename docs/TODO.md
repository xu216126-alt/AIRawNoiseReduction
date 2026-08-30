# RAW AI Mobile — 可执行 TODO

> 来源：`docs/CORE_SPEC.md` §14 / §19。本文只做清单，不替代 CORE_SPEC。
> **当前只做 Phase 0 — RAW 技术验证。禁止跨 Phase 做训练 / Android App / 复杂 UI。**

---

## 当前焦点

- 阶段：Phase 0
- 目标：在 Mac 上读取 Sony A6700 ARW，得到 Bayer RAW + 结构化 metadata
- 入口：`python scripts/read_arw.py <file.ARW>`
- 不做：Android UI、JNI、训练、demosaic 产品化、多品牌、iOS、云端

---

## P0 — Phase 0（当前）

- [x] 建立项目仓库（GitHub: `xu216126-alt/AIRawNoiseReduction`）
- [x] 建立 `docs/CORE_SPEC.md` 与 AI Coding Agent 指导
- [x] 建立开发安排文档（`TODO.md` / `DECISIONS.md` / `BENCHMARKS.md`）
- [x] 按 CORE_SPEC §13 建立目录骨架（仅占位，无假实现）
- [x] 选定 Mac 侧 RAW 解码路径：Python + rawpy（LibRaw），禁止自写 ARW decoder
- [x] 提供最小可测试 RAW 读取入口（`scripts/read_arw.py` / `ml-lab/raw_io/read_arw.py`）
- [ ] 用真实 A6700 ARW 做最小读取实验（需用户放入 `test-data/a6700/`）
- [ ] 确认 Bayer pattern / ISO / 尺寸 / black / white level / orientation
- [ ] 用真实文件填写 `docs/BENCHMARKS.md`
- [ ] 安装 Android 开发环境（**推迟到 Phase 3**，Phase 0 不需要）
- [ ] 找到可用 Android RAW/ARW 解码路径（**推迟到 Phase 3**）

## P1 — Phase 1 Dataset Pipeline（未开始）

- [ ] 采集 A6700 ISO 3200 / 6400 / 12800 数据并放入 `test-data/a6700/`
- [ ] 建立多帧参考实验
- [ ] 建立 Python preprocessing（normalize / crop / Bayer patch）
- [ ] 建立传统降噪 baseline
- [ ] dataset 可重复 regenerate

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

- Android 原生相机、iOS、多品牌、完整编辑器、云端、社交、批处理、超分
- Phase 1+ 的训练 / dataset pipeline 实现
- 复杂 UI
- 自写 ARW decoder
