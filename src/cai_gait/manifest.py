"""Reproducible run manifests.

Every run records its convention version, adapter, inputs and software
version so outputs can be re-derived and compared after convention
alignment or model changes.
"""
from __future__ import annotations

import hashlib
import json
import platform
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import __version__
from .convention import Convention


def convention_hash(convention: Convention) -> str:
    payload = json.dumps(convention.to_dict(), sort_keys=True).encode()
    return hashlib.sha256(payload).hexdigest()[:16]


def build_manifest(
    convention: Convention,
    adapter_name: str,
    inputs: dict[str, Any],
    outputs: dict[str, Any] | None = None,
    research_only: bool = True,
) -> dict[str, Any]:
    return {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "package_version": __version__,
        "python_version": platform.python_version(),
        "research_only": research_only,
        "adapter": adapter_name,
        "convention": convention.to_dict(),
        "convention_hash": convention_hash(convention),
        "inputs": inputs,
        "outputs": outputs or {},
    }


def write_manifest(path: str | Path, manifest: dict[str, Any]) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return path
