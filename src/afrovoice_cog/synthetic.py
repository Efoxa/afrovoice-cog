"""Physiologically grounded synthetic prosody cohort for reproducible PoC benchmarking."""

from __future__ import annotations

import math

import numpy as np

from .loaders import SpeechRecord


def _synthesize_utterance(
    rng: np.random.Generator,
    sr: int,
    duration_s: float,
    base_f0_hz: float,
    impaired: bool,
) -> np.ndarray:
    """Create a voiced-prosody + pause waveform modeling ADReSSo timing/quality trends.

    Effect directions mirror published spontaneous-speech dementia literature:
    - Elevated pause-to-speech ratio and longer hesitations in impaired speakers
    - Slower syllable-nucleus rate
    - Slightly flatter F0 variability and modest jitter/shimmer elevation
    """
    n = int(round(duration_s * sr))
    t = np.arange(n, dtype=np.float64) / sr
    signal = np.zeros(n, dtype=np.float64)

    # Generate alternating voiced phrases and silent hesitations
    cursor = 0.25
    phase = 0.0
    while cursor < duration_s - 0.35:
        seg_dur = float(rng.uniform(0.95, 1.85) if impaired else rng.uniform(1.55, 2.75))
        pause_dur = float(rng.uniform(0.50, 1.25) if impaired else rng.uniform(0.28, 0.56))
        start = int(cursor * sr)
        end = min(n, int((cursor + seg_dur) * sr))
        if end - start < 400:
            break
        seg_len = end - start
        lt = np.arange(seg_len, dtype=np.float64) / sr

        # Pitch contour with natural declination & subtle perturbation
        f0_sd = rng.uniform(6.0, 12.0) if impaired else rng.uniform(12.0, 21.0)
        pitch_mod = f0_sd * np.sin(2 * np.pi * rng.uniform(0.7, 1.4) * lt + rng.uniform(0, 6.28))
        jitter_amp = rng.uniform(1.8, 3.8) if impaired else rng.uniform(0.4, 1.4)
        jitter = rng.normal(0.0, jitter_amp, size=seg_len)
        inst_f0 = np.clip(base_f0_hz + pitch_mod + jitter, 75.0, 310.0)
        inst_phase = phase + 2 * np.pi * np.cumsum(inst_f0) / sr
        phase = float(inst_phase[-1])

        # Harmonic glottal source shaped by syllable-rate envelope
        syll_rate = float(rng.uniform(2.5, 3.6) if impaired else rng.uniform(3.9, 5.1))
        syll_env = 0.55 + 0.45 * np.sin(2 * np.pi * syll_rate * lt - np.pi / 2)
        syll_env = np.clip(syll_env, 0.08, 1.0) ** 1.35

        # Shimmer amplitude perturbation
        shimmer_sd = 0.06 if impaired else 0.02
        amp_jit = 1.0 + rng.normal(0.0, shimmer_sd, size=seg_len)
        # Smooth onset/offset ramps
        fade = min(int(0.03 * sr), seg_len // 4)
        win = np.ones(seg_len, dtype=np.float64)
        if fade > 1:
            win[:fade] = np.linspace(0.0, 1.0, fade)
            win[-fade:] = np.linspace(1.0, 0.0, fade)

        # Formant-like harmonic weighting (gentle spectral tilt differences)
        tilt = 0.62 if impaired else 0.48
        voiced = (
            1.0 * np.sin(inst_phase)
            + 0.72 * np.sin(2 * inst_phase)
            + 0.45 * np.sin(3 * inst_phase)
            + tilt * 0.28 * np.sin(4 * inst_phase)
            + 0.16 * np.sin(6 * inst_phase)
        )
        aspiration_sd = 0.055 if impaired else 0.025
        aspiration = rng.normal(0.0, aspiration_sd, size=seg_len)
        signal[start:end] = (voiced * syll_env * amp_jit + aspiration) * win
        cursor += seg_dur + pause_dur

    # Mild baseline recording noise floor (typical clean smartphone mic)
    signal += rng.normal(0.0, 0.008, size=n)
    rms = float(np.sqrt(np.mean(signal**2) + 1e-12))
    if rms > 1e-6:
        signal = signal * (0.10 / rms)
    return np.clip(signal, -0.98, 0.98)


def generate_synthetic_cohort(
    n_subjects: int = 120,
    sr: int = 16000,
    duration_s: float = 16.0,
    seed: int = 42,
) -> list[SpeechRecord]:
    """Generate a balanced synthetic cohort (50% Control, 50% Early Cognitive Impairment)."""
    if isinstance(n_subjects, bool) or not isinstance(n_subjects, (int, np.integer)) or int(n_subjects) < 2:
        raise ValueError(f"n_subjects must be an integer >= 2, got {n_subjects!r}.")
    if isinstance(sr, bool) or not isinstance(sr, (int, np.integer)) or int(sr) <= 0:
        raise ValueError(f"sr must be a positive integer, got {sr!r}.")
    if (
        isinstance(duration_s, bool)
        or not isinstance(duration_s, (int, float, np.integer, np.floating))
        or not math.isfinite(float(duration_s))
        or float(duration_s) <= 0.5
    ):
        raise ValueError(f"duration_s must be finite and > 0.5, got {duration_s!r}.")

    n_subjects = int(n_subjects)
    sr = int(sr)
    duration_s = float(duration_s)

    rng = np.random.default_rng(seed)
    n_half = n_subjects // 2
    records: list[SpeechRecord] = []
    languages = ("en-NG", "pcm", "bin")

    for i in range(n_subjects):
        impaired = int(i >= n_half)
        # Mix male & female vocal-tract pitch baselines
        is_female = bool(rng.random() < 0.5)
        base_f0 = float(rng.uniform(175.0, 225.0) if is_female else rng.uniform(100.0, 145.0))
        sig = _synthesize_utterance(rng, sr=sr, duration_s=duration_s, base_f0_hz=base_f0, impaired=bool(impaired))
        idea = int(np.clip(rng.normal(6.3, 1.5) if impaired else rng.normal(12.2, 1.6), 0, 15))
        mmse = float(np.clip(rng.normal(19.5, 3.2) if impaired else rng.normal(28.1, 1.4), 5.0, 30.0))
        lang = languages[i % len(languages)]
        pid = f"{'CI' if impaired else 'CN'}_{i + 1:03d}"
        records.append(
            SpeechRecord(
                participant_id=pid,
                signal=sig,
                sr=sr,
                label=impaired,
                language=lang,
                mmse=round(mmse, 1),
                idea_score=idea,
                is_synthetic=True,
            )
        )
    return records
