"""Pick a desktop training device. Mac M1 prefers MPS; no CUDA → CPU."""

from __future__ import annotations


def pick_device(torch_module: object | None = None) -> str:
    """Return 'mps', 'cuda', or 'cpu'."""
    torch = torch_module
    if torch is None:
        import torch as torch_imported

        torch = torch_imported

    backends = getattr(torch, "backends", None)
    mps = getattr(backends, "mps", None) if backends is not None else None
    if mps is not None and callable(getattr(mps, "is_available", None)) and mps.is_available():
        return "mps"

    cuda = getattr(torch, "cuda", None)
    if cuda is not None and callable(getattr(cuda, "is_available", None)) and cuda.is_available():
        return "cuda"
    return "cpu"
