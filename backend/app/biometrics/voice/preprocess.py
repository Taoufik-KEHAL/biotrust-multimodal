import io
from math import gcd

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

TARGET_SR = 16000


def load_audio(source):
    src = io.BytesIO(source) if isinstance(source, (bytes, bytearray)) else source
    data, sr = sf.read(src, dtype="float32")
    if data.ndim > 1:
        data = data.mean(axis=1)
    if sr != TARGET_SR:
        g = gcd(int(sr), TARGET_SR)
        data = resample_poly(data, TARGET_SR // g, int(sr) // g).astype("float32")
    return data


def trim_silence(x, frame=400, ratio=0.1):
    n = len(x) // frame
    if n == 0:
        return x[:0]
    frames = x[: n * frame].reshape(n, frame)
    rms = np.sqrt((frames ** 2).mean(axis=1))
    if rms.max() == 0:
        return x[:0]
    return frames[rms > ratio * rms.max()].reshape(-1)


def normalize_peak(x, target=0.95):
    peak = float(np.max(np.abs(x))) if len(x) else 0.0
    return x if peak == 0 else (x * (target / peak)).astype("float32")
