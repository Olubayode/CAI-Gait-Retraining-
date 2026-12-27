"""Command-line interface.

``demo`` runs a fully synthetic baseline-vs-cue example (no patient data,
no validation claims) and writes report.json, strides.csv and
manifest.json.  Real video analysis plugs in through pose adapters.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import random
from pathlib import Path

from .comparison import compare_baseline_cue
from .convention import Convention, load_convention
from .events import force_events
from .geometry import frontal_plane_angle_deg
from .manifest import build_manifest, write_manifest


def _synthetic_strides(rng: random.Random, mean_deg: float, n: int = 10) -> list[float]:
    return [rng.gauss(mean_deg, 1.2) for _ in range(n)]


def run_demo(output_dir: Path, convention: Convention, seed: int = 42) -> dict:
    """Synthetic demo: geometry check + force events + MDC comparison."""
    rng = random.Random(seed)
    # Geometry sanity example: vertical shank, medial border raised 8 deg.
    tilt = math.radians(8.0)
    example_angle = frontal_plane_angle_deg(
        shank_proximal=(0.0, 1.0), shank_distal=(0.0, 0.0),
        foot_lateral=(0.10, 0.0),
        foot_medial=(-0.10, 0.20 * math.tan(tilt)),
        convention=convention,
    )
    # Synthetic force trace: two stance phases crossing the threshold.
    timestamps = [i / 100.0 for i in range(300)]
    force = []
    for t in timestamps:
        stance = (0.5 <= t < 1.1) or (1.6 <= t < 2.2)
        force.append(600.0 if stance else 0.0)
    events = force_events(timestamps, force, convention.force_threshold_n)

    baseline = _synthetic_strides(rng, mean_deg=9.0)
    cue = _synthetic_strides(rng, mean_deg=4.0)
    result = compare_baseline_cue(baseline, cue)

    output_dir.mkdir(parents=True, exist_ok=True)
    report = {
        "synthetic": True,
        "research_only": True,
        "note": "Synthetic demonstration data only; not validation results.",
        "geometry_example_deg": round(example_angle, 3),
        "force_events": [
            {"kind": e.kind, "timestamp_s": round(e.timestamp_s, 3),
             "source": e.source} for e in events
        ],
        "comparison": {
            "baseline_mean_deg": round(result.baseline_mean_deg, 3),
            "cue_mean_deg": round(result.cue_mean_deg, 3),
            "difference_deg": round(result.difference_deg, 3),
            "mdc95_deg": round(result.mdc95_deg, 3),
            "verdict": result.verdict,
            "n_baseline": result.n_baseline,
            "n_cue": result.n_cue,
        },
    }
    (output_dir / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    with (output_dir / "strides.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["condition", "stride", "angle_at_initial_contact_deg"])
        for condition, values in (("baseline", baseline), ("cue", cue)):
            for i, v in enumerate(values, start=1):
                writer.writerow([condition, i, f"{v:.3f}"])
    manifest = build_manifest(
        convention, adapter_name="synthetic_demo",
        inputs={"seed": seed, "synthetic": True},
        outputs={"report": "report.json", "strides": "strides.csv"},
    )
    write_manifest(output_dir / "manifest.json", manifest)
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="cai-gait", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    demo = sub.add_parser("demo", help="run the synthetic baseline-vs-cue demo")
    demo.add_argument("--output-dir", default="demo_output")
    demo.add_argument("--convention", default=None,
                      help="path to convention JSON (default: provisional)")
    demo.add_argument("--seed", type=int, default=42)
    conv = sub.add_parser("convention", help="print the active convention")
    conv.add_argument("--convention", default=None)
    args = parser.parse_args(argv)

    convention = load_convention(args.convention)
    if args.command == "convention":
        print(json.dumps(convention.to_dict(), indent=2))
        return 0
    report = run_demo(Path(args.output_dir), convention, seed=args.seed)
    print(json.dumps(report, indent=2))
    print(f"Wrote report.json, strides.csv, manifest.json to {args.output_dir}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
