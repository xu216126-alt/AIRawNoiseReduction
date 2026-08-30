"""Build weak-clean / noisy pairs from a discovered A6700 scene tree."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

import numpy as np

from datasets.discover import DatasetIndex, RawGroup, scan_arw
from preprocessing.align import AlignError, AlignShift, align_stack, crop_with_shift, estimate_even_translation
from preprocessing.bayer import even_trim, to_linear
from preprocessing.pairs import cross_iso_specs, is_aux_low_iso, leave_one_out_pairs

USAGE_HINT = """用法:
  python scripts/build_pairs.py <test-data/a6700> --out ml-lab/datasets/generated

同一 ISO、N>=2：Bayer/线性域对齐后平均（weak clean）。
N=1：跳过平均并写明原因。
默认配对：
  1) leave-one-out（N=2 即 f01 vs f02；clean 仍很吵）
  2) cross-ISO：该 ISO 平均图当 weak clean，noisy 用同一场景其他 ISO 的单帧

不要把参与平均的帧再当 noisy 去配这张平均图（会泄漏）。
2 帧平均只降噪约 1.4x，不是高质量 GT。请补拍到 8+ 帧。

没有 ARW 时以非 0 退出，不会假装成功。
"""

Loader = Callable[[Path], tuple[Any, dict[str, Any]]]

N2_WARNING = (
    "N=2 平均噪声大约只降 1.4x；leave-one-out 的 clean 仍是单帧，很吵。"
    "这是最小实验，用户应补拍到 8+ 帧。低 ISO 100/200 只作辅助参考，不是绝对 GT。"
)


def _default_loader(path: Path) -> tuple[Any, dict[str, Any]]:
    from raw_io.read_arw import load_bayer_and_metadata

    return load_bayer_and_metadata(path)


def _save_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _linear_from_frame(bayer: Any, meta: dict[str, Any]) -> np.ndarray:
    return to_linear(bayer, meta.get("black_level"), meta.get("white_level"))


def _group_dir(out_root: Path, scene: str, iso: int) -> Path:
    return out_root / scene / f"iso{iso}"


def process_group(
    group: RawGroup,
    out_root: Path,
    loader: Loader,
) -> dict[str, Any]:
    record: dict[str, Any] = {
        "scene": group.scene,
        "iso": group.iso,
        "n_frames": group.n,
        "frames": [{"id": f.frame, "path": f.path, "filename": f.filename} for f in group.frames],
        "status": "ok",
        "skip_reason": None,
        "warning": None,
        "value_range": "float32 linear [0,1] after (raw - black) / (white - black)",
        "bayer_phase": "rawpy raw_image_visible; even crop only",
    }
    dest = _group_dir(out_root, group.scene, group.iso)
    dest.mkdir(parents=True, exist_ok=True)

    if group.n < 2:
        record["status"] = "skipped"
        record["skip_reason"] = "n_lt_2"
        record["warning"] = "N=1，不能对齐/平均。该帧仍可用于 cross-ISO noisy。"
        _save_json(dest / "group.json", record)
        print(f"skip {group.scene} iso{group.iso}: N=1，不能平均")
        return record

    linears: list[np.ndarray] = []
    metas: list[dict[str, Any]] = []
    try:
        for frame in group.frames:
            bayer, meta = loader(Path(frame.path))
            linears.append(_linear_from_frame(bayer, meta))
            metas.append(meta)
    except Exception as exc:  # loader / rawpy / bad file
        record["status"] = "skipped"
        record["skip_reason"] = f"load_failed: {exc}"
        _save_json(dest / "group.json", record)
        print(f"skip {group.scene} iso{group.iso}: 读取失败: {exc}")
        return record

    record["cfa_pattern"] = metas[0].get("cfa_pattern")
    record["black_level"] = metas[0].get("black_level")
    record["white_level"] = metas[0].get("white_level")
    record["width"] = metas[0].get("width")
    record["height"] = metas[0].get("height")
    if group.n == 2:
        record["warning"] = N2_WARNING

    try:
        cropped, shifts, box = align_stack(linears)
    except AlignError as exc:
        record["status"] = "skipped"
        record["skip_reason"] = f"align_failed: {exc}"
        _save_json(dest / "group.json", record)
        print(f"skip {group.scene} iso{group.iso}: 对齐失败: {exc}")
        return record

    record["align"] = [_shift_dict(s) for s in shifts]
    record["overlap_box_yx"] = list(box)
    record["aligned_shape"] = [int(cropped[0].shape[0]), int(cropped[0].shape[1])]

    ref_full = even_trim(linears[0])
    np.save(str(dest / "ref.npy"), np.asarray(ref_full, dtype=np.float32))
    record["ref_npy"] = "ref.npy"
    record["ref_shape"] = [int(ref_full.shape[0]), int(ref_full.shape[1])]

    average = np.mean(np.stack(cropped, axis=0), axis=0).astype(np.float32)
    np.save(str(dest / "average.npy"), average)
    record["average_npy"] = "average.npy"

    pair_records = _write_loo_pairs(dest, group, cropped, metas)
    record["pairs"] = pair_records
    _save_json(dest / "group.json", record)
    print(f"ok   {group.scene} iso{group.iso}: N={group.n}  pairs={len(pair_records)}")
    return record


def _shift_dict(shift: AlignShift) -> dict[str, Any]:
    return {
        "ok": shift.ok,
        "dy": shift.dy,
        "dx": shift.dx,
        "method": shift.method,
        "response": shift.response,
        "reason": shift.reason,
    }


def _write_loo_pairs(
    dest: Path,
    group: RawGroup,
    cropped: list[np.ndarray],
    metas: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    written: list[dict[str, Any]] = []
    for spec in leave_one_out_pairs(len(cropped)):
        noisy = cropped[spec.noisy_index]
        clean_stack = [cropped[i] for i in spec.clean_indices]
        clean = (
            clean_stack[0]
            if len(clean_stack) == 1
            else np.mean(np.stack(clean_stack, axis=0), axis=0).astype(np.float32)
        )
        noisy_id = group.frames[spec.noisy_index].frame
        clean_ids = [group.frames[i].frame for i in spec.clean_indices]
        pair_id = f"{group.scene}_iso{group.iso}_loo_{noisy_id}"
        pair_dir = dest / "pairs" / f"loo_{noisy_id}"
        pair_dir.mkdir(parents=True, exist_ok=True)
        np.save(str(pair_dir / "noisy.npy"), np.asarray(noisy, dtype=np.float32))
        np.save(str(pair_dir / "clean.npy"), np.asarray(clean, dtype=np.float32))
        clean_kind = "single_other_frame" if len(clean_ids) == 1 else "leave_one_out_average"
        payload = {
            "pair_id": pair_id,
            "strategy": "leave_one_out",
            "scene": group.scene,
            "noisy_npy": "noisy.npy",
            "clean_npy": "clean.npy",
            "noisy": {"iso": group.iso, "frame": noisy_id, "included_in_clean": False},
            "clean": {"iso": group.iso, "frames": clean_ids, "kind": clean_kind},
            "warning": N2_WARNING if len(cropped) == 2 else None,
            "cfa_pattern": metas[0].get("cfa_pattern"),
            "value_range": "float32 linear [0,1]",
        }
        _save_json(pair_dir / "pair.json", payload)
        written.append({"pair_id": pair_id, "dir": str(pair_dir)})
    return written


def _load_group_artifacts(out_root: Path, scene: str, iso: int) -> dict[str, Any] | None:
    dest = _group_dir(out_root, scene, iso)
    avg_path = dest / "average.npy"
    ref_path = dest / "ref.npy"
    meta_path = dest / "group.json"
    if not avg_path.is_file() or not ref_path.is_file() or not meta_path.is_file():
        return None
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    if meta.get("status") != "ok":
        return None
    return {
        "average": np.load(str(avg_path)),
        "ref": np.load(str(ref_path)),
        "meta": meta,
        "box": tuple(meta["overlap_box_yx"]),
    }


def process_cross_iso(
    index: DatasetIndex,
    out_root: Path,
    loader: Loader,
) -> list[dict[str, Any]]:
    written: list[dict[str, Any]] = []
    by_scene: dict[str, list[RawGroup]] = {}
    for group in index.groups:
        by_scene.setdefault(group.scene, []).append(group)

    for scene, groups in by_scene.items():
        clean_groups = [g for g in groups if _load_group_artifacts(out_root, g.scene, g.iso)]
        if not clean_groups:
            continue
        for noisy_group in groups:
            if is_aux_low_iso(noisy_group.iso):
                continue
            for clean_group in clean_groups:
                if noisy_group.iso == clean_group.iso:
                    continue
                artifacts = _load_group_artifacts(out_root, clean_group.scene, clean_group.iso)
                if artifacts is None:
                    continue
                specs = cross_iso_specs(
                    scene,
                    noisy_group.iso,
                    [f.frame for f in noisy_group.frames],
                    clean_group.iso,
                )
                for spec, frame in zip(specs, noisy_group.frames):
                    pair = _write_cross_iso_pair(out_root, spec, frame.path, artifacts, loader)
                    if pair is not None:
                        written.append(pair)
    return written


def _crop_in_bounds(arr: np.ndarray, dy: int, dx: int, box: tuple[int, int, int, int]) -> bool:
    y0, y1, x0, x1 = box
    ys, ye = y0 - dy, y1 - dy
    xs, xe = x0 - dx, x1 - dx
    return ys >= 0 and xs >= 0 and ye <= arr.shape[0] and xe <= arr.shape[1] and ye - ys >= 2 and xe - xs >= 2


def _write_cross_iso_pair(
    out_root: Path,
    spec,
    noisy_path: str,
    artifacts: dict[str, Any],
    loader: Loader,
) -> dict[str, Any] | None:
    clean_meta = artifacts["meta"]
    try:
        bayer, meta = loader(Path(noisy_path))
        noisy_lin = even_trim(_linear_from_frame(bayer, meta))
        ref = even_trim(artifacts["ref"])
        if noisy_lin.shape != ref.shape:
            print(
                f"skip cross-iso {spec.noisy_frame} iso{spec.noisy_iso}->iso{spec.clean_iso}: "
                f"shape {noisy_lin.shape} vs ref {ref.shape}"
            )
            return None
        shift = estimate_even_translation(ref, noisy_lin)
        if not shift.ok:
            print(f"skip cross-iso {spec.noisy_frame} iso{spec.noisy_iso}->iso{spec.clean_iso}: {shift.reason}")
            return None
        box = tuple(int(v) for v in artifacts["box"])
        if not _crop_in_bounds(noisy_lin, shift.dy, shift.dx, box):
            print(f"skip cross-iso {spec.noisy_frame} iso{spec.noisy_iso}: shift 后超出 clean overlap")
            return None
        y0, y1, x0, x1 = box
        noisy_c = crop_with_shift(noisy_lin, shift.dy, shift.dx, y0, y1, x0, x1)
        clean_c = np.asarray(artifacts["average"], dtype=np.float32)
        if noisy_c.shape != clean_c.shape:
            print(
                f"skip cross-iso {spec.noisy_frame} iso{spec.noisy_iso}: "
                f"cropped {noisy_c.shape} vs average {clean_c.shape}"
            )
            return None
    except Exception as exc:
        print(f"skip cross-iso {spec.noisy_frame} iso{spec.noisy_iso}: {exc}")
        return None

    pair_id = f"{spec.noisy_scene}_noisy_iso{spec.noisy_iso}_{spec.noisy_frame}__clean_iso{spec.clean_iso}_avg"
    pair_dir = out_root / spec.noisy_scene / "cross_iso" / pair_id
    pair_dir.mkdir(parents=True, exist_ok=True)
    np.save(str(pair_dir / "noisy.npy"), np.asarray(noisy_c, dtype=np.float32))
    np.save(str(pair_dir / "clean.npy"), np.asarray(clean_c, dtype=np.float32))
    aux_note = None
    if is_aux_low_iso(spec.clean_iso):
        aux_note = "clean 来自低 ISO，仅辅助参考，不是绝对 GT"
    payload = {
        "pair_id": pair_id,
        "strategy": "cross_iso_average",
        "scene": spec.noisy_scene,
        "noisy_npy": "noisy.npy",
        "clean_npy": "clean.npy",
        "noisy": {"iso": spec.noisy_iso, "frame": spec.noisy_frame, "path": noisy_path},
        "clean": {
            "iso": spec.clean_iso,
            "kind": "other_iso_average",
            "note": aux_note or "weak clean; 2-frame average is not high-quality GT",
        },
        "align": _shift_dict(shift),
        "warning": N2_WARNING,
        "cfa_pattern": meta.get("cfa_pattern") or clean_meta.get("cfa_pattern"),
        "value_range": "float32 linear [0,1]",
    }
    _save_json(pair_dir / "pair.json", payload)
    print(f"ok   cross-iso {pair_id}")
    return {"pair_id": pair_id, "dir": str(pair_dir), "strategy": "cross_iso_average"}


def build_dataset(
    root: Path,
    out_root: Path,
    loader: Loader | None = None,
    cross_iso: bool = True,
) -> dict[str, Any]:
    loader = loader or _default_loader
    index = scan_arw(root)
    group_records = [process_group(group, out_root, loader) for group in index.groups]
    pair_records: list[dict[str, Any]] = []
    for rec in group_records:
        pair_records.extend(rec.get("pairs") or [])
    if cross_iso:
        pair_records.extend(process_cross_iso(index, out_root, loader))

    manifest = {
        "phase": 1,
        "source_root": str(root),
        "out_root": str(out_root),
        "created": datetime.now(timezone.utc).isoformat(),
        "pairing_strategy": ["leave_one_out", "cross_iso_average"] if cross_iso else ["leave_one_out"],
        "groups": group_records,
        "pairs": pair_records,
        "warnings": [N2_WARNING],
        "notes": {
            "low_iso": "ISO 100/200 只作辅助参考，不是绝对 GT",
            "iso_10000": "当前拍摄可能只有单帧，不能平均",
            "n2": "ISO 3200/6400 若只有 2 帧，leave-one-out clean 仍很吵",
        },
    }
    _save_json(out_root / "manifest.json", manifest)
    return manifest


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="build_pairs.py",
        description="Phase 1: 多帧对齐/平均，并写出 leave-one-out 与 cross-ISO pair。",
        epilog=USAGE_HINT,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("root", nargs="?", help="含 ARW 的根目录，例如 test-data/a6700")
    parser.add_argument("--out", default="ml-lab/datasets/generated", help="可复现输出目录")
    parser.add_argument("--no-cross-iso", action="store_true", help="只做同 ISO leave-one-out")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.root:
        parser.print_help(sys.stderr)
        print("\n错误：未提供数据目录。没有 ARW 时不会假装成功。", file=sys.stderr)
        return 2

    root = Path(args.root)
    if not root.is_dir():
        print(f"错误：目录不存在: {root}", file=sys.stderr)
        print(USAGE_HINT, file=sys.stderr)
        return 1

    index = scan_arw(root)
    if index.frame_count == 0:
        print(f"错误：在 {root} 下没有找到可解析的 ARW。", file=sys.stderr)
        print(USAGE_HINT, file=sys.stderr)
        return 1

    out_root = Path(args.out)
    out_root.mkdir(parents=True, exist_ok=True)
    try:
        manifest = build_dataset(root, out_root, cross_iso=not args.no_cross_iso)
    except RuntimeError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 1

    n_ok = sum(1 for g in manifest["groups"] if g.get("status") == "ok")
    n_skip = sum(1 for g in manifest["groups"] if g.get("status") != "ok")
    print(f"manifest: {out_root / 'manifest.json'}")
    print(f"groups ok={n_ok} skipped={n_skip} pairs={len(manifest['pairs'])}")
    print(N2_WARNING)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
