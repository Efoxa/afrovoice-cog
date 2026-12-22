"""Language-independent prosodic and eGeMAPS-aligned spectral biomarker extraction."""

from __future__ import annotations

import math

import numpy as np
from scipy.fftpack import dct
from scipy.signal import find_peaks

from .config import AudioConfig
from .preprocess import detect_voice_activity

FEATURE_NAMES: tuple[str, ...] = (
    # Prosodic & speech timing (10)
    "duration_s",
    "phonation_ratio",
    "pause_to_speech_ratio",
    "pause_count_per_min",
    "pause_mean_s",
    "pause_sd_s",
    "pause_max_s",
    "voiced_seg_mean_s",
    "syllable_nucleus_rate",
    "speaking_rate",
    # Pitch F0 in semitones re 27.5 Hz (4)
    "f0_st_mean",
    "f0_st_sd",
    "f0_st_iqr",
    "f0_st_slope",
    # Perturbation & voice quality (3)
    "jitter_local",
    "shimmer_local",
    "hnr_db",
    # Spectral & LPC formant balance (9)
    "spectral_flux_mean",
    "hammarberg_index_db",
    "alpha_ratio_db",
    "formant_f1_hz",
    "formant_f2_hz",
    "formant_f3_hz",
    "formant_f1_bw_hz",
    "formant_f2_bw_hz",
    "formant_f3_bw_hz",
    # MFCC 1-5 summary (10)
    "mfcc1_mean",
    "mfcc1_sd",
    "mfcc2_mean",
    "mfcc2_sd",
    "mfcc3_mean",
    "mfcc3_sd",
    "mfcc4_mean",
    "mfcc4_sd",
    "mfcc5_mean",
    "mfcc5_sd",
)


def _frame_signal(signal: np.ndarray, frame_len: int, hop_len: int) -> np.ndarray:
    if signal.size < frame_len:
        pad = np.pad(signal, (0, frame_len - signal.size))
        return pad[None, :]
    n_frames = 1 + (signal.size - frame_len) // hop_len
    idx = np.arange(frame_len)[None, :] + (np.arange(n_frames) * hop_len)[:, None]
    return signal[idx]


def _hz_to_semitones(hz: np.ndarray, ref_hz: float = 27.5) -> np.ndarray:
    return 12.0 * np.log2(np.maximum(hz, 1e-6) / ref_hz)


def _estimate_f0_and_hnr(
    frames: np.ndarray,
    sr: int,
    voiced_flags: np.ndarray,
    fmin: float = 65.0,
    fmax: float = 350.0,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Autocorrelation-based F0 (Hz), HNR (dB), and peak amplitudes on voiced frames."""
    min_lag = max(2, int(sr / fmax))
    max_lag = min(frames.shape[1] - 2, int(sr / fmin))
    f0s: list[float] = []
    hnrs: list[float] = []
    amps: list[float] = []
    win = np.hanning(frames.shape[1])

    for frame, is_v in zip(frames, voiced_flags):
        if not is_v:
            continue
        x = (frame - np.mean(frame)) * win
        energy = float(np.dot(x, x))
        if energy < 1e-10:
            continue
        ac = np.correlate(x, x, mode="full")[x.size - 1 :]
        if ac[0] <= 1e-12:
            continue
        search = ac[min_lag:max_lag]
        if search.size == 0:
            continue
        peak_offset = int(np.argmax(search))
        lag = min_lag + peak_offset
        r_max = float(np.clip(ac[lag] / ac[0], 1e-4, 0.9999))
        f0s.append(sr / lag)
        hnrs.append(10.0 * np.log10(r_max / (1.0 - r_max)))
        amps.append(float(np.max(np.abs(frame))))

    return np.asarray(f0s), np.asarray(hnrs), np.asarray(amps)


def _estimate_lpc_formants(signal: np.ndarray, sr: int, order: int = 12) -> tuple[list[float], list[float]]:
    """Estimate F1-F3 frequencies and bandwidths via Levinson/Toeplitz LPC roots."""
    default_f = [500.0, 1500.0, 2500.0]
    default_bw = [80.0, 120.0, 160.0]
    if signal.size < 256:
        return default_f, default_bw
    # Pre-emphasis and centered 40 ms analysis chunks
    x = np.append(signal[0], signal[1:] - 0.97 * signal[:-1])
    chunk_len = min(int(0.04 * sr), x.size)
    if chunk_len <= order + 2:
        return default_f, default_bw
    hop = max(chunk_len, x.size // 8)
    f_lists: list[list[float]] = [[], [], []]
    bw_lists: list[list[float]] = [[], [], []]
    win = np.hanning(chunk_len)

    for start in range(0, x.size - chunk_len + 1, hop):
        seg = x[start : start + chunk_len] * win
        if np.sqrt(np.mean(seg**2)) < 1e-4:
            continue
        ac = np.correlate(seg, seg, mode="full")[chunk_len - 1 : chunk_len + order]
        if ac.size < order + 1 or ac[0] <= 1e-12:
            continue
        R = np.empty((order, order), dtype=np.float64)
        for i in range(order):
            for j in range(order):
                R[i, j] = ac[abs(i - j)]
        R += np.eye(order) * (1e-6 * ac[0])
        try:
            a = np.linalg.solve(R, -ac[1 : order + 1])
        except np.linalg.LinAlgError:
            continue
        poly = np.concatenate(([1.0], a))
        roots = np.roots(poly)
        roots = roots[np.imag(roots) > 0.01]
        if roots.size == 0:
            continue
        ang = np.arctan2(np.imag(roots), np.real(roots))
        freqs = ang * (sr / (2.0 * np.pi))
        bws = -0.5 * (sr / np.pi) * np.log(np.clip(np.abs(roots), 1e-6, 0.9999))
        valid = (freqs > 90.0) & (freqs < sr * 0.45) & (bws < 600.0)
        freqs = freqs[valid]
        bws = bws[valid]
        idx = np.argsort(freqs)
        freqs = freqs[idx]
        bws = bws[idx]
        if freqs.size >= 3:
            for k in range(3):
                f_lists[k].append(float(freqs[k]))
                bw_lists[k].append(float(bws[k]))

    out_f = [float(np.median(f_lists[k])) if f_lists[k] else default_f[k] for k in range(3)]
    out_bw = [float(np.median(bw_lists[k])) if bw_lists[k] else default_bw[k] for k in range(3)]
    return out_f, out_bw


def _mel_filterbank(n_filters: int, n_fft: int, sr: int, fmin: float = 40.0, fmax: float = 7600.0) -> np.ndarray:
    def hz_to_mel(hz: float) -> float:
        return 2595.0 * np.log10(1.0 + hz / 700.0)

    def mel_to_hz(mel: float) -> float:
        return 700.0 * (10.0 ** (mel / 2595.0) - 1.0)

    mels = np.linspace(hz_to_mel(fmin), hz_to_mel(min(fmax, sr * 0.49)), n_filters + 2)
    hz_pts = np.array([mel_to_hz(m) for m in mels])
    bins = np.floor((n_fft + 1) * hz_pts / sr).astype(int)
    fbank = np.zeros((n_filters, n_fft // 2 + 1), dtype=np.float64)
    for m in range(1, n_filters + 1):
        left, center, right = bins[m - 1], bins[m], bins[m + 1]
        if center <= left:
            center = left + 1
        if right <= center:
            right = center + 1
        for k in range(left, min(center, fbank.shape[1])):
            fbank[m - 1, k] = (k - left) / max(1, center - left)
        for k in range(center, min(right, fbank.shape[1])):
            fbank[m - 1, k] = (right - k) / max(1, right - center)
    return fbank


def extract_opensmile_egemaps(signal: np.ndarray, sr: int) -> dict[str, float] | None:
    """Optional adapter to extract full eGeMAPSv02 features if ``opensmile`` is installed."""
    try:
        import opensmile  # type: ignore
    except ImportError:
        return None

    if isinstance(sr, bool) or not isinstance(sr, (int, np.integer)) or int(sr) <= 0:
        raise ValueError(f"sr must be a positive integer, got {sr!r}.")
    x = np.asarray(signal, dtype=np.float32)
    if x.ndim != 1:
        raise ValueError(f"Expected 1-D mono signal, got {x.ndim}-D.")
    if x.size == 0:
        raise ValueError("Cannot extract eGeMAPS features from an empty signal.")
    if not np.isfinite(x).all():
        raise ValueError("Audio signal contains non-finite (NaN/Inf) samples.")

    smile = opensmile.Smile(
        feature_set=opensmile.FeatureSet.eGeMAPSv02,
        feature_level=opensmile.FeatureLevel.Functionals,
    )
    df = smile.process_signal(x, int(sr))
    return {str(k): float(v) for k, v in df.iloc[0].to_dict().items()}


def extract_features(
    signal: np.ndarray,
    sr: int,
    cfg: AudioConfig = AudioConfig(),
    include_mfcc13: bool = False,
) -> dict[str, float]:
    """Extract 36 language-independent acoustic biomarkers from a preprocessed signal."""
    if isinstance(sr, bool) or not isinstance(sr, (int, np.integer)) or int(sr) <= 0:
        raise ValueError(f"sr must be a positive integer, got {sr!r}.")
    sr_int = int(sr)
    x = np.asarray(signal, dtype=np.float64)
    if x.ndim != 1:
        raise ValueError(f"Expected 1-D mono audio signal, got {x.ndim}-D.")
    if x.size == 0:
        raise ValueError("Cannot extract features from an empty audio signal.")
    if not np.isfinite(x).all():
        raise ValueError("Audio signal contains non-finite (NaN/Inf) samples.")

    duration_s = float(x.size / sr_int)
    segments = detect_voice_activity(x, sr_int, cfg=cfg)

    voiced_durs = [e - s for s, e, is_v in segments if is_v and (e - s) > 0]
    pause_durs = [
        e - s
        for idx, (s, e, is_v) in enumerate(segments)
        if not is_v and 0 < idx < len(segments) - 1 and (e - s) >= cfg.min_pause_s
    ]
    total_voiced = float(sum(voiced_durs))
    total_pause = float(sum(pause_durs))
    phonation_ratio = float(total_voiced / max(duration_s, 1e-6))
    pause_to_speech_ratio = float(total_pause / max(total_voiced, 1e-6))
    pause_count_per_min = float(len(pause_durs) / max(duration_s / 60.0, 1e-6))
    pause_mean_s = float(np.mean(pause_durs)) if pause_durs else 0.0
    pause_sd_s = float(np.std(pause_durs)) if pause_durs else 0.0
    pause_max_s = float(np.max(pause_durs)) if pause_durs else 0.0
    voiced_seg_mean_s = float(np.mean(voiced_durs)) if voiced_durs else 0.0

    # Syllable-nucleus articulatory rate via smoothed RMS envelope peaks
    frame_len = max(16, int(round(cfg.frame_ms * sr_int / 1000.0)))
    hop_len = max(8, int(round(cfg.hop_ms * sr_int / 1000.0)))
    frames = _frame_signal(x, frame_len, hop_len)
    hop_s = hop_len / sr_int
    env = np.sqrt(np.mean(frames**2, axis=1) + 1e-12)
    kernel = np.ones(5) / 5.0
    env_smooth = np.convolve(env, kernel, mode="same")
    prom = max(0.05 * float(np.max(env_smooth)), 0.005)
    min_dist = max(1, int(round(0.11 / hop_s)))
    peaks, _ = find_peaks(env_smooth, prominence=prom, distance=min_dist)
    syllable_nucleus_rate = float(len(peaks) / max(total_voiced, 1e-6))
    speaking_rate = float(len(peaks) / max(duration_s, 1e-6))

    # Build frame-level voiced mask aligned with VAD segments
    times = (np.arange(frames.shape[0]) * hop_len + 0.5 * frame_len) / sr_int
    voiced_mask = np.zeros(frames.shape[0], dtype=bool)
    for s, e, is_v in segments:
        if is_v:
            voiced_mask |= (times >= s) & (times <= e)

    f0_hz, hnrs, amps = _estimate_f0_and_hnr(frames, sr_int, voiced_mask)
    if f0_hz.size >= 2:
        f0_st = _hz_to_semitones(f0_hz)
        f0_st_mean = float(np.mean(f0_st))
        f0_st_sd = float(np.std(f0_st))
        f0_st_iqr = float(np.percentile(f0_st, 75) - np.percentile(f0_st, 25))
        t_idx = np.linspace(0.0, max(total_voiced, 1e-3), f0_st.size)
        if np.ptp(t_idx) > 0:
            f0_st_slope = float(np.polyfit(t_idx, f0_st, 1)[0])
        else:
            f0_st_slope = 0.0
        periods = 1.0 / np.maximum(f0_hz, 1.0)
        jitter_local = float(np.mean(np.abs(np.diff(periods))) / (np.mean(periods) + 1e-12))
    else:
        f0_st_mean = f0_st_sd = f0_st_iqr = f0_st_slope = jitter_local = 0.0

    if amps.size >= 2:
        shimmer_local = float(np.mean(np.abs(np.diff(amps))) / (np.mean(amps) + 1e-12))
    else:
        shimmer_local = 0.0
    hnr_db = float(np.mean(hnrs)) if hnrs.size > 0 else 0.0

    # Spectral magnitude, flux, Hammarberg index, alpha ratio, and MFCCs
    n_fft = 512
    win = np.hanning(frame_len)
    mags = np.abs(np.fft.rfft(frames * win[None, :], n=n_fft, axis=1))
    freqs = np.fft.rfftfreq(n_fft, d=1.0 / sr_int)
    mag_norm = mags / (np.sum(mags, axis=1, keepdims=True) + 1e-12)
    spectral_flux_mean = float(np.mean(np.sqrt(np.sum(np.diff(mag_norm, axis=0) ** 2, axis=1)))) if mags.shape[0] > 1 else 0.0

    pow_spec = np.mean(mags**2, axis=0) + 1e-12
    low_band = (freqs >= 50.0) & (freqs <= 1000.0)
    high_band = (freqs > 1000.0) & (freqs <= 5000.0)
    ham_low = (freqs >= 0.0) & (freqs <= 2000.0)
    ham_high = (freqs > 2000.0) & (freqs <= 5000.0)
    low_sum = float(np.sum(pow_spec[low_band])) if np.any(low_band) else 1e-12
    high_sum = float(np.sum(pow_spec[high_band])) if np.any(high_band) else 1e-12
    ham_low_max = float(np.max(pow_spec[ham_low])) if np.any(ham_low) else 1e-12
    ham_high_max = float(np.max(pow_spec[ham_high])) if np.any(ham_high) else 1e-12
    alpha_ratio_db = float(10.0 * np.log10(max(low_sum, 1e-12) / (high_sum + 1e-12)))
    hammarberg_index_db = float(10.0 * np.log10(max(ham_low_max, 1e-12) / (ham_high_max + 1e-12)))

    voiced_samples = (
        np.concatenate(
            [x[int(s * sr_int) : int(e * sr_int)] for s, e, is_v in segments if is_v and int(e * sr_int) > int(s * sr_int)]
        )
        if voiced_durs
        else x
    )
    if voiced_samples.size == 0:
        voiced_samples = x
    f_vals, bw_vals = _estimate_lpc_formants(voiced_samples, sr_int)

    fbank = _mel_filterbank(26, n_fft, sr_int)
    mel_energy = np.log(np.maximum(mags**2 @ fbank.T, 1e-10))
    n_mfcc = 13 if include_mfcc13 else 5
    mfcc = dct(mel_energy, type=2, axis=1, norm="ortho")[:, 1 : n_mfcc + 1]

    feats: dict[str, float] = {
        "duration_s": duration_s,
        "phonation_ratio": phonation_ratio,
        "pause_to_speech_ratio": pause_to_speech_ratio,
        "pause_count_per_min": pause_count_per_min,
        "pause_mean_s": pause_mean_s,
        "pause_sd_s": pause_sd_s,
        "pause_max_s": pause_max_s,
        "voiced_seg_mean_s": voiced_seg_mean_s,
        "syllable_nucleus_rate": syllable_nucleus_rate,
        "speaking_rate": speaking_rate,
        "f0_st_mean": f0_st_mean,
        "f0_st_sd": f0_st_sd,
        "f0_st_iqr": f0_st_iqr,
        "f0_st_slope": f0_st_slope,
        "jitter_local": jitter_local,
        "shimmer_local": shimmer_local,
        "hnr_db": hnr_db,
        "spectral_flux_mean": spectral_flux_mean,
        "hammarberg_index_db": hammarberg_index_db,
        "alpha_ratio_db": alpha_ratio_db,
        "formant_f1_hz": f_vals[0],
        "formant_f2_hz": f_vals[1],
        "formant_f3_hz": f_vals[2],
        "formant_f1_bw_hz": bw_vals[0],
        "formant_f2_bw_hz": bw_vals[1],
        "formant_f3_bw_hz": bw_vals[2],
    }
    for k in range(5):
        feats[f"mfcc{k + 1}_mean"] = float(np.mean(mfcc[:, k]))
        feats[f"mfcc{k + 1}_sd"] = float(np.std(mfcc[:, k]))
    if include_mfcc13:
        for k in range(5, 13):
            feats[f"mfcc{k + 1}_mean"] = float(np.mean(mfcc[:, k]))
            feats[f"mfcc{k + 1}_sd"] = float(np.std(mfcc[:, k]))

    for k, v in list(feats.items()):
        if not math.isfinite(v):
            feats[k] = 0.0
    return feats
