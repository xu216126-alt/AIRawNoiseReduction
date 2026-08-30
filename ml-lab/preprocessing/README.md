# preprocessing

Phase 1：Bayer 域 normalize、偶数对齐平移、平均、patch。

**不要**把 Bayer 先 demosaic 成 RGB 再当 RAW 输入。

对齐用 OpenCV 相位相关 / ECC，位移限制为偶数像素。失败则 skip，不输出错位平均。
