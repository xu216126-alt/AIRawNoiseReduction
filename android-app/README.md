# android-app

Android 客户端目录。

**当前 Phase 是 Phase 0（Mac 侧 RAW 读取验证）。本目录暂不实现。**

按 `docs/CORE_SPEC.md` §14：

- Phase 3 才做设备本地推理
- Phase 4 才做导入 / Before-After / 导出 MVP App

不要在本阶段创建 Activity、JNI、相机、或假 UI。解码策略见 `docs/DECISIONS.md`（桌面 rawpy ≠ Android 最终方案）。
