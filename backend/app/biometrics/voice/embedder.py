from pathlib import Path

import numpy as np

from .preprocess import load_audio, normalize_peak, trim_silence
from .quality import AcquisitionError, check_quality

SAVEDIR = Path(__file__).resolve().parents[4] / "pretrained_models" / "ecapa"
MODEL_VERSION = "ecapa-voxceleb-v1"
_clf = None


def _get_model():
    global _clf
    if _clf is None:
        from speechbrain.inference.speaker import EncoderClassifier
        from speechbrain.utils.fetching import LocalStrategy

        _clf = EncoderClassifier.from_hparams(
            source="speechbrain/spkrec-ecapa-voxceleb",
            savedir=str(SAVEDIR),
            local_strategy=LocalStrategy.COPY,
        )
    return _clf


def extract(source):
    x = load_audio(source)
    report = check_quality(x)
    if not report.ok:
        raise AcquisitionError(",".join(report.reasons))
    x = normalize_peak(trim_silence(x))
    import torch

    with torch.no_grad():
        emb = _get_model().encode_batch(torch.from_numpy(x).unsqueeze(0))
    v = emb.squeeze().cpu().numpy().astype("float32")
    return v / np.linalg.norm(v)

def extraire_voix(chemin_audio):
    """Adaptateur pour api/routes_enrollment.py (P3).

    Renvoie l'empreinte vocale ECAPA sous forme de liste (sérialisable en JSON avant le
    chiffrement Fernet de security/crypto.py), ou None si l'audio est inexploitable
    (trop court, trop faible, saturé).
    """
    try:
        return extract(chemin_audio).tolist()
    except AcquisitionError:
        return None
