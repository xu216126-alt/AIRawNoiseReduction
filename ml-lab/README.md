# ml-lab

Mac / 本地实验区。Phase 0 只包含 RAW 读取，不包含训练。

## Phase 0 入口

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r ml-lab/requirements.txt
python scripts/read_arw.py --help
python scripts/read_arw.py /path/to/A6700.ARW --json
python scripts/read_arw.py /path/to/A6700.ARW --save-bayer bayer.npy --preview preview.jpg
```

无 ARW 时脚本以非 0 退出，并打印用法。这是预期行为。

单元测试（不依赖真实 RAW）：

```bash
python -m unittest discover -s ml-lab -p "test_*.py"
```

## 子目录

| 路径 | 何时实现 |
|---|---|
| `raw_io/` | Phase 0（当前） |
| `datasets/` `preprocessing/` `training/` `evaluation/` `conversion/` `benchmarks/` | Phase 1+ 占位，禁止现在做训练 |

不要把实验代码混进 `android-app/`。
