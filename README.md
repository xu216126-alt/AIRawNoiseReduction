# RAW AI Mobile — Cursor 启动说明

这是一个由单人开发的移动端相机 RAW AI 降噪 MVP。

当前真实设备：
- Sony A6700
- Android 手机
- MacBook Air M1

核心产品：

> 将 Sony A6700 的 ARW RAW 导入 Android 手机，在本地进行 AI RAW 降噪，保留高质量工作空间，并导出 TIFF/JPEG。

第一阶段只做：

`A6700 ARW -> RAW Decode -> Bayer RAW -> AI Denoise -> Demosaic -> TIFF/JPEG`

不要做完整 Lightroom，不要同时支持多品牌，不要做 iOS，不要做云端。

开始任何代码任务前必须读取：

`docs/CORE_SPEC.md`

并遵循：

`docs/AI_CODING_AGENT_INSTRUCTIONS.md`

项目开发原则：

**先证明画质，再优化性能；先证明价值，再扩展兼容性；先完成闭环，再增加功能。**
