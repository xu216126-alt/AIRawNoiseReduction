"""Patch-level Bayer inference. Not Android tile productization."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np

from training.constants import DEFAULT_DEPTH, DEFAULT_WIDTH
from training.dataset import collect_patch_refs
from training.device import pick_device
from training.pack import pack_rggb, unpack_rggb
from training.preview import save_preview_row

USAGE_HINT = """用法:
  python scripts/infer_patch.py --ckpt models/a6700/model-v001/weights.pt --input 0000_noisy.npy
  python scripts/infer_patch.py --ckpt <weights.pt> --input <noisy.npy> --out denoised.npy --preview preview.jpg

最小可测入口，只做单个 Bayer patch（或 packed 4 通道）。
旧模型目录保留；默认不要覆盖 model-v001，新产品请写到 model-v002。
没有权重 / 输入时以非 0 退出。
"""


def _require_torch():
    try:
        import torch
    except ImportError:
        print("错误：未安装 torch。请运行: pip install -r ml-lab/requirements.txt", file=sys.stderr)
        return None
    return torch


def load_checkpoint(ckpt: Path, device: str | None = None):
    from training.model import build_model

    torch = _require_torch()
    if torch is None:
        raise RuntimeError("torch 未安装")
    try:
        payload = torch.load(str(ckpt), map_location="cpu", weights_only=False)
    except TypeError:
        payload = torch.load(str(ckpt), map_location="cpu")
    if isinstance(payload, dict) and "state_dict" in payload:
        config = payload.get("config") or {}
        state = payload["state_dict"]
    else:
        config = {}
        state = payload
    width = int(config.get("width", DEFAULT_WIDTH))
    depth = int(config.get("depth", DEFAULT_DEPTH))
    model = build_model(width=width, depth=depth)
    model.load_state_dict(state)
    resolved = device or pick_device(torch)
    model.to(resolved)
    model.eval()
    return model, resolved, config


def infer_bayer(model: Any, noisy: np.ndarray, device: str) -> np.ndarray:
    torch = _require_torch()
    if torch is None:
        raise RuntimeError("torch 未安装")
    mosaic = np.asarray(noisy, dtype=np.float32)
    if mosaic.ndim == 3 and mosaic.shape[0] == 4:
        packed = mosaic
        unpack = False
    else:
        packed = pack_rggb(mosaic)
        unpack = True
    tensor = torch.from_numpy(packed).unsqueeze(0).to(device)
    with torch.no_grad():
        pred = model(tensor).squeeze(0).cpu().numpy()
    if unpack:
        return unpack_rggb(pred)
    return np.asarray(pred, dtype=np.float32)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="infer_patch.py",
        description="Phase 2: 单个 Bayer patch 推理。",
        epilog=USAGE_HINT,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--ckpt", required=False, help="weights.pt（含 state_dict + config）")
    parser.add_argument("--input", required=False, help="noisy Bayer npy，或含 *_noisy.npy 的 loo 目录")
    parser.add_argument("--out", default=None, help="写出 denoised.npy")
    parser.add_argument("--preview", default=None, help="可选 verification-only JPEG")
    parser.add_argument("--device", default=None, help="mps / cpu / cuda；默认自动选")
    return parser


def _resolve_input(path: Path) -> np.ndarray:
    if path.is_file():
        return np.asarray(np.load(str(path)), dtype=np.float32)
    if path.is_dir():
        refs = collect_patch_refs(path, limit=1)
        if not refs:
            raise FileNotFoundError(f"目录下没有 *_loo_* noisy patch: {path}")
        return np.asarray(np.load(str(refs[0].noisy_npy)), dtype=np.float32)
    raise FileNotFoundError(str(path))


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.ckpt or not args.input:
        parser.print_help(sys.stderr)
        print("\n错误：需要 --ckpt 与 --input。没有权重/输入时不会假装推理成功。", file=sys.stderr)
        return 2

    ckpt = Path(args.ckpt)
    source = Path(args.input)
    if not ckpt.is_file():
        print(f"错误：权重不存在: {ckpt}", file=sys.stderr)
        print(USAGE_HINT, file=sys.stderr)
        return 1

    torch = _require_torch()
    if torch is None:
        return 2

    try:
        noisy = _resolve_input(source)
    except (FileNotFoundError, OSError, ValueError) as exc:
        print(f"错误：无法读取输入: {exc}", file=sys.stderr)
        return 1

    try:
        model, device, config = load_checkpoint(ckpt, device=args.device)
        pred = infer_bayer(model, noisy, device)
    except Exception as exc:
        print(f"错误：推理失败: {exc}", file=sys.stderr)
        return 1

    out = Path(args.out) if args.out else source.with_name(source.stem + "_denoised.npy")
    if source.is_dir():
        out = Path(args.out) if args.out else source / "denoised.npy"
    out.parent.mkdir(parents=True, exist_ok=True)
    np.save(str(out), np.asarray(pred, dtype=np.float32))
    print(f"device={device} in={tuple(np.asarray(noisy).shape)} out={tuple(pred.shape)} -> {out}")
    print(f"config={json.dumps({k: config.get(k) for k in ('version', 'architecture', 'width', 'depth')}, ensure_ascii=False)}")

    if args.preview:
        try:
            save_preview_row(Path(args.preview), [noisy if np.asarray(noisy).ndim == 2 else pred, pred])
            print(f"preview (verification-only): {args.preview}")
        except Exception as exc:
            print(f"警告：预览写出失败（不影响 npy）: {exc}", file=sys.stderr)
    return 0
