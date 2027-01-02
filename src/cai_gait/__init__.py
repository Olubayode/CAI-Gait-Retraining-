"""CAI gait retraining research prototype.

Research only: outputs are not clinical measurements until validated against a
laboratory reference standard on the same strides.
"""
from .agreement import AgreementReport, agreement_report
from .convention import Convention, load_convention
from .comparison import ComparisonResult, compare_baseline_cue
from .geometry import frontal_plane_angle_deg, relative_euler_deg

__all__ = ["AgreementReport", "agreement_report", "Convention",
           "load_convention", "ComparisonResult",
           "compare_baseline_cue", "frontal_plane_angle_deg", "relative_euler_deg"]
__version__ = "0.1.0"
