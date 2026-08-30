"""Pairing strategies: leave-one-out and cross-ISO. No leakage into clean."""

from __future__ import annotations

from dataclasses import dataclass

# Low ISO is an auxiliary reference only, never treated as absolute GT.
AUX_LOW_ISO = frozenset({100, 200})
# High-ISO singles are the intended noisy inputs for early experiments.
HIGH_ISO = frozenset({1600, 3200, 6400, 10000, 12800})


@dataclass(frozen=True)
class LoOPair:
    noisy_index: int
    clean_indices: tuple[int, ...]
    strategy: str = "leave_one_out"


@dataclass(frozen=True)
class CrossIsoSpec:
    noisy_scene: str
    noisy_iso: int
    noisy_frame: str
    clean_scene: str
    clean_iso: int
    strategy: str = "cross_iso_average"


def leave_one_out_pairs(n: int) -> list[LoOPair]:
    """Each frame as noisy; clean is the other frames only (no self-average).

    N=2 → f01 vs f02 (clean is still a single noisy frame). This is a
    minimal experiment, not high-quality GT.
    """
    if n < 2:
        return []
    pairs: list[LoOPair] = []
    for i in range(n):
        clean = tuple(j for j in range(n) if j != i)
        pairs.append(LoOPair(noisy_index=i, clean_indices=clean))
    return pairs


def is_aux_low_iso(iso: int) -> bool:
    return iso in AUX_LOW_ISO


def is_high_iso(iso: int) -> bool:
    return iso in HIGH_ISO


def cross_iso_specs(
    scene: str,
    noisy_iso: int,
    noisy_frames: list[str],
    clean_iso: int,
) -> list[CrossIsoSpec]:
    """Use another ISO's average as weak clean; noisy is a different-ISO frame."""
    if noisy_iso == clean_iso:
        return []
    return [
        CrossIsoSpec(
            noisy_scene=scene,
            noisy_iso=noisy_iso,
            noisy_frame=frame,
            clean_scene=scene,
            clean_iso=clean_iso,
        )
        for frame in noisy_frames
    ]
