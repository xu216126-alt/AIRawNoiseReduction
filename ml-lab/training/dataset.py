"""Collect leave-one-out Bayer patches only. Exclude cross-ISO and scene01."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from training.pack import pack_rggb

LOO_MARKER = "_loo_"
EXCLUDE_NAME_PARTS = ("cross-iso", "cross_iso", "__clean_iso")
DEFAULT_EXCLUDE_SCENES = frozenset({"scene01"})


@dataclass(frozen=True)
class PatchRef:
    pair_dir: Path
    pair_id: str
    index: int
    noisy_npy: Path
    clean_npy: Path
    size: int | None = None


def is_loo_pair_dir_name(name: str, exclude_scenes: frozenset[str] | None = DEFAULT_EXCLUDE_SCENES) -> bool:
    """Directory name must look like scene02_iso3200_loo_f01.

    Excludes any *cross-iso* / *__clean_iso* name and scene01 by default
    (N=2 clean is too noisy; CORE_SPEC / user split).
    """
    lowered = name.lower()
    if any(part in lowered for part in EXCLUDE_NAME_PARTS):
        return False
    if LOO_MARKER not in name:
        return False
    if exclude_scenes:
        for scene in exclude_scenes:
            if name.startswith(f"{scene}_") or name == scene:
                return False
    return True


def find_loo_patch_dirs(
    root: Path,
    exclude_scenes: frozenset[str] | None = DEFAULT_EXCLUDE_SCENES,
) -> list[Path]:
    """Return pair-patch directories under root whose names match *_loo_*."""
    if not root.is_dir():
        return []
    found: list[Path] = []
    seen: set[Path] = set()

    candidates = [root] if is_loo_pair_dir_name(root.name, exclude_scenes) else []
    candidates.extend(p.parent for p in root.rglob("index.json"))
    candidates.extend(p.parent for p in root.rglob("*_noisy.npy"))

    for dest in candidates:
        dest = dest.resolve() if dest.exists() else dest
        if dest in seen:
            continue
        if not dest.is_dir():
            continue
        if not is_loo_pair_dir_name(dest.name, exclude_scenes):
            continue
        if not _dir_has_patches(dest):
            continue
        seen.add(dest)
        found.append(dest)
    return sorted(found, key=lambda p: str(p))


def _dir_has_patches(dest: Path) -> bool:
    if (dest / "index.json").is_file():
        return True
    return any(dest.glob("*_noisy.npy"))


def refs_from_dir(dest: Path) -> list[PatchRef]:
    pair_id = dest.name
    index_path = dest / "index.json"
    if index_path.is_file():
        payload = json.loads(index_path.read_text(encoding="utf-8"))
        pair_id = str(payload.get("pair_id") or dest.name)
        refs: list[PatchRef] = []
        for item in payload.get("patches") or []:
            noisy_name = item.get("noisy_npy")
            clean_name = item.get("clean_npy")
            if not noisy_name or not clean_name:
                continue
            noisy_path = dest / noisy_name
            clean_path = dest / clean_name
            if not noisy_path.is_file() or not clean_path.is_file():
                continue
            refs.append(
                PatchRef(
                    pair_dir=dest,
                    pair_id=pair_id,
                    index=int(item.get("index", len(refs))),
                    noisy_npy=noisy_path,
                    clean_npy=clean_path,
                    size=item.get("size"),
                )
            )
        return refs

    refs = []
    for noisy_path in sorted(dest.glob("*_noisy.npy")):
        stem = noisy_path.name[: -len("_noisy.npy")]
        clean_path = dest / f"{stem}_clean.npy"
        if not clean_path.is_file():
            continue
        try:
            index = int(stem)
        except ValueError:
            index = len(refs)
        refs.append(
            PatchRef(
                pair_dir=dest,
                pair_id=pair_id,
                index=index,
                noisy_npy=noisy_path,
                clean_npy=clean_path,
            )
        )
    return refs


def collect_patch_refs(
    root: Path,
    limit: int | None = None,
    exclude_scenes: frozenset[str] | None = DEFAULT_EXCLUDE_SCENES,
) -> list[PatchRef]:
    """Deterministic loo-only patch list. ``limit`` takes the first N after sort."""
    refs: list[PatchRef] = []
    for dest in find_loo_patch_dirs(root, exclude_scenes=exclude_scenes):
        refs.extend(refs_from_dir(dest))
    refs.sort(key=lambda r: (str(r.pair_dir), r.index, r.noisy_npy.name))
    if limit is not None:
        if limit < 0:
            raise ValueError(f"limit must be >= 0, got {limit}")
        refs = refs[:limit]
    return refs


def load_bayer_pair(ref: PatchRef) -> tuple[np.ndarray, np.ndarray]:
    noisy = np.asarray(np.load(str(ref.noisy_npy)), dtype=np.float32)
    clean = np.asarray(np.load(str(ref.clean_npy)), dtype=np.float32)
    if noisy.shape != clean.shape:
        raise ValueError(f"shape mismatch {ref.noisy_npy}: {noisy.shape} vs {clean.shape}")
    if noisy.ndim != 2:
        raise ValueError(f"expected 2D Bayer mosaic, got {noisy.shape} in {ref.noisy_npy}")
    return noisy, clean


def load_packed_pair(ref: PatchRef) -> tuple[np.ndarray, np.ndarray]:
    noisy, clean = load_bayer_pair(ref)
    return pack_rggb(noisy), pack_rggb(clean)


def summarize_refs(refs: list[PatchRef]) -> dict[str, Any]:
    pair_ids = sorted({r.pair_id for r in refs})
    return {
        "n_patches": len(refs),
        "n_pairs": len(pair_ids),
        "pair_ids": pair_ids,
    }
