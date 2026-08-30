"""Discover A6700 ARW files named sceneXX_fYY_isoZZZZ."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

FILENAME_RE = re.compile(
    r"^(?P<scene>scene\d+)_f(?P<frame>\d+)_iso(?P<iso>\d+)\.arw$",
    re.IGNORECASE,
)

USAGE_HINT = """用法:
  python scripts/list_raw_dataset.py <test-data/a6700>

扫描该目录下 **/*.ARW / **/*.arw，按 scene + iso 分组并打印帧数。

命名（已确认）:
  scene01_f01_iso3200.ARW  →  {scene}_f{frame}_iso{iso}.ARW

示例:
  python scripts/list_raw_dataset.py test-data/a6700
  python scripts/list_raw_dataset.py /Users/a1-6/AIRawNoiseReduction/test-data/a6700

没有 ARW 时以非 0 退出，不会假装成功。
"""


@dataclass(frozen=True)
class RawFrame:
    path: str
    scene: str
    frame: str
    frame_index: int
    iso: int
    filename: str


@dataclass(frozen=True)
class RawGroup:
    scene: str
    iso: int
    frames: list[RawFrame]

    @property
    def n(self) -> int:
        return len(self.frames)


@dataclass
class DatasetIndex:
    root: str
    groups: list[RawGroup]
    unmatched: list[str]

    @property
    def frame_count(self) -> int:
        return sum(g.n for g in self.groups)


def parse_raw_filename(name: str) -> RawFrame | None:
    """Parse scene01_f01_iso3200.ARW. Returns None if the name does not match."""
    match = FILENAME_RE.match(name)
    if match is None:
        return None
    scene = match.group("scene").lower()
    frame_digits = match.group("frame")
    iso = int(match.group("iso"))
    frame = f"f{frame_digits}"
    return RawFrame(
        path="",
        scene=scene,
        frame=frame,
        frame_index=int(frame_digits),
        iso=iso,
        filename=name,
    )


def iter_arw_files(root: Path) -> list[Path]:
    found = {p.resolve(): p for p in root.rglob("*.ARW")}
    for path in root.rglob("*.arw"):
        found[path.resolve()] = path
    return sorted(found.values(), key=lambda p: str(p).lower())


def scan_arw(root: Path) -> DatasetIndex:
    groups: dict[tuple[str, int], list[RawFrame]] = {}
    unmatched: list[str] = []
    for path in iter_arw_files(root):
        parsed = parse_raw_filename(path.name)
        if parsed is None:
            unmatched.append(str(path))
            continue
        frame = RawFrame(
            path=str(path),
            scene=parsed.scene,
            frame=parsed.frame,
            frame_index=parsed.frame_index,
            iso=parsed.iso,
            filename=path.name,
        )
        groups.setdefault((frame.scene, frame.iso), []).append(frame)

    raw_groups: list[RawGroup] = []
    for (scene, iso) in sorted(groups, key=lambda k: (k[0], k[1])):
        frames = sorted(groups[(scene, iso)], key=lambda f: (f.frame_index, f.filename))
        raw_groups.append(RawGroup(scene=scene, iso=iso, frames=frames))
    return DatasetIndex(root=str(root), groups=raw_groups, unmatched=sorted(unmatched))


def index_to_dict(index: DatasetIndex) -> dict:
    return {
        "root": index.root,
        "groups": [
            {
                "scene": g.scene,
                "iso": g.iso,
                "n": g.n,
                "frames": [asdict(f) for f in g.frames],
            }
            for g in index.groups
        ],
        "unmatched": index.unmatched,
        "group_count": len(index.groups),
        "frame_count": index.frame_count,
    }


def format_index(index: DatasetIndex) -> str:
    lines = [
        f"root: {index.root}",
        f"{'scene':<10} {'iso':<8} {'N':<4} files",
    ]
    for group in index.groups:
        names = ", ".join(f.filename for f in group.frames)
        lines.append(f"{group.scene:<10} {group.iso:<8} {group.n:<4} {names}")
    if index.unmatched:
        lines.append("unmatched:")
        lines.extend(f"  {p}" for p in index.unmatched)
    lines.append(f"groups: {len(index.groups)}  frames: {index.frame_count}")
    n1 = [g for g in index.groups if g.n < 2]
    if n1:
        isos = ", ".join(f"{g.scene}/iso{g.iso}" for g in n1)
        lines.append(f"note: N=1 不能做多帧平均，将跳过对齐/平均: {isos}")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="list_raw_dataset.py",
        description="Phase 1: 扫描 A6700 ARW，按 scene + iso 列出帧数。",
        epilog=USAGE_HINT,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("root", nargs="?", help="含 ARW 的根目录，例如 test-data/a6700")
    parser.add_argument("--json", action="store_true", help="以 JSON 打印")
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
        if index.unmatched:
            print("存在未匹配文件名的 ARW（需要 sceneXX_fYY_isoZZZZ.ARW）：", file=sys.stderr)
            for path in index.unmatched:
                print(f"  {path}", file=sys.stderr)
        else:
            print(USAGE_HINT, file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(index_to_dict(index), ensure_ascii=False, indent=2))
    else:
        print(format_index(index))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
