"""Late-reverberation suppression (Lebart et al., 2001): the late reverb in each band is estimated from the power
D seconds earlier, decayed by the room's reverberation time T60, and removed by a spectral gain."""

import numpy as np
from scipy.signal import istft, stft


def dereverb(x, sr, t60=0.5, delay=0.05, alpha=1.0, floor_db=-15.0, n=1024, hop=256):
    f, t, X = stft(x, sr, nperseg=n, noverlap=n - hop)
    P = np.abs(X) ** 2
    P = np.apply_along_axis(lambda r: np.convolve(r, np.ones(3) / 3, mode="same"), 1, P)  # light time smoothing
    d = max(1, int(round(delay * sr / hop)))
    decay = np.exp(-2 * 3 * np.log(10) / t60 * delay)   # energy decay over `delay` (60 dB in t60)
    late = np.zeros_like(P)
    late[:, d:] = decay * P[:, :-d]
    g = np.maximum(1 - alpha * late / (P + 1e-12), 10 ** (floor_db / 20))
    # smooth the gain over time to avoid musical noise
    g = np.apply_along_axis(lambda r: np.convolve(r, np.ones(3) / 3, mode="same"), 1, g)
    _, y = istft(X * g, sr, nperseg=n, noverlap=n - hop)
    return y[: len(x)].astype(np.float32)
