"""Realistic smartphone & community-clinic acoustic degradation utilities."""

from __future__ import annotations

import math

import numpy as np

from .config import NoiseProfileConfig
from .preprocess import bandpass_filter


def _add_at_snr(signal: np.ndarray, noise: np.ndarray, snr_db: float) -> np.ndarray:
    sig_pow = float(np.mean(signal**2) + 1e-12)
    noi_pow = float(np.mean(noise**2) + 1e-12)
    target_noi_pow = sig_pow / (10.0 ** (snr_db / 10.0))
    scaled_noise = noise * np.sqrt(target_noi_pow / noi_pow)
    return signal + scaled_noise


def _clinic_hum_noise(n: int, sr: int, rng: np.random.Generator) -> np.ndarray:
    t = np.arange(n, dtype=np.float64) / sr
    # 50 Hz Nigeria mains hum + harmonics + pink-like fan airflow noise
    hum = (
        0.55 * np.sin(2 * np.pi * 50.0 * t)
        + 0.30 * np.sin(2 * np.pi * 100.0 * t + rng.uniform(0, 2 * np.pi))
        + 0.15 * np.sin(2 * np.pi * 150.0 * t + rng.uniform(0, 2 * np.pi))
    )
    white = rng.standard_normal(n)
    fan = bandpass_filter(white, sr, 80.0, 900.0, order=2)
    fan /= np.std(fan) + 1e-12
    return 0.45 * hum + 0.55 * fan


def _babble_noise(n: int, sr: int, rng: np.random.Generator) -> np.ndarray:
    white = rng.standard_normal(n)
    babble = bandpass_filter(white, sr, 250.0, 3200.0, order=3)
    # Amplitude modulation simulating distant waiting-room chatter
    t = np.arange(n, dtype=np.float64) / sr
    env = 0.55 + 0.25 * np.sin(2 * np.pi * 2.7 * t) + 0.20 * np.sin(2 * np.pi * 4.1 * t + 1.2)
    return babble * env


def simulate_smartphone_environment(
    signal: np.ndarray,
    sr: int,
    snr_db: float,
    noise_type: str = "clinic_hum",
    seed: int = 42,
    cfg: NoiseProfileConfig = NoiseProfileConfig(),
) -> np.ndarray:
    """Inject realistic clinic hum, waiting-room babble, or GSM band-limiting."""
    if isinstance(sr, bool) or not isinstance(sr, (int, np.integer)) or int(sr) <= 0:
        raise ValueError(f"sr must be a positive integer, got {sr!r}.")
    if (
        isinstance(snr_db, bool)
        or not isinstance(snr_db, (int, float, np.integer, np.floating))
        or not math.isfinite(float(snr_db))
    ):
        raise ValueError(f"snr_db must be finite, got {snr_db!r}.")

    sr_int = int(sr)
    snr_val = float(snr_db)
    out = np.asarray(signal, dtype=np.float64).copy()
    if out.ndim != 1:
        raise ValueError(f"Expected 1-D mono signal, got {out.ndim}-D.")
    if not np.isfinite(out).all():
        raise ValueError("Input signal contains non-finite (NaN/Inf) samples.")

    rng = np.random.default_rng(seed)
    n = out.size
    if n == 0:
        return out

    if noise_type == "clinic_hum":
        noise = _clinic_hum_noise(n, sr_int, rng)
        out = _add_at_snr(out, noise, snr_val)
    elif noise_type == "babble":
        noise = _babble_noise(n, sr_int, rng)
        out = _add_at_snr(out, noise, snr_val)
    elif noise_type == "gsm_bandlimit":
        out = bandpass_filter(out, sr_int, cfg.telephony_low_hz, cfg.telephony_high_hz, order=4)
        noise = _clinic_hum_noise(n, sr_int, rng)
        out = _add_at_snr(out, noise, snr_val)
    else:
        raise ValueError(f"Unsupported noise_type: {noise_type!r}")

    if not np.isfinite(out).all():
        raise ValueError("Noise augmentation produced non-finite (NaN/Inf) samples.")
    return np.clip(out, -1.0, 1.0)
