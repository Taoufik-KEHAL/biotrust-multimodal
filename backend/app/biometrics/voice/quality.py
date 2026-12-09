from dataclasses import dataclass, field

import numpy as np

from ..interfaces import QualityResult
from .preprocess import TARGET_SR, trim_silence

MIN_VOICED_SEC = 2.0
MAX_SATURATION = 0.01
MIN_PEAK = 0.01


class AcquisitionError(Exception):
    pass


@dataclass(frozen=True)
class QualityReport:
    ok: bool
    score: float
    reasons: list = field(default_factory=list)


def check_quality(x):
    reasons = []
    if len(x) == 0 or float(np.max(np.abs(x))) < MIN_PEAK:
        return QualityReport(False, 0.0, ["audio_trop_faible"])
    dur = len(trim_silence(x)) / TARGET_SR
    if dur < MIN_VOICED_SEC:
        reasons.append("audio_trop_court")
    if float(np.mean(np.abs(x) >= 0.99)) > MAX_SATURATION:
        reasons.append("audio_sature")
    score = min(1.0, dur / MIN_VOICED_SEC) * (0.5 if "audio_sature" in reasons else 1.0)
    return QualityReport(not reasons, round(score, 3), reasons)


def check_quality_result(x):
    """Version conforme au contrat commun (interfaces.QualityResult)."""
    r = check_quality(x)
    return QualityResult(ok=r.ok, raison=",".join(r.reasons) or None)