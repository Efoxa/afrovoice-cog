"""Audio loading, smartphone denoising, normalization, and Voice Activity Detection."""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, istft, resample_poly, sosfiltfilt, stft

from .config import AudioConfig


def _validate_sr(sr: int, name: str = "sr") -> int:
    if isinstance(sr, bool) or not isinstance(sr, (int, np.integer)) or int(sr) <= 0:
        raise ValueError(f"{name} must be a positive integer, got {sr!r}.")
    return int(sr)


def _to_float_mono(raw: np.ndarray) -> np.ndarray:
    if raw.ndim == 0 or raw.ndim > 2:
        raise ValueError(f"Expected 1-D mono or 2-D multi-channel audio array, got {raw.ndim}-D.")
    if raw.ndim == 2 and raw.shape[1] == 0:
        raise ValueError("Audio array has zero channels.")

    if np.issubdtype(raw.dtype, np.unsignedinteger):
        bits = np.iinfo(raw.dtype).bits
        midpoint = float(1 << (bits - 1))
        signal = (raw.astype(np.float64) - midpoint) / midpoint
    elif np.issubdtype(raw.dtype, np.signedinteger):
        max_val = float(max(abs(np.iinfo(raw.dtype).min), np.iinfo(raw.dtype).max))
        signal = raw.astype(np.float64) / max_val
    else:
        signal = raw.astype(np.float64)

    if signal.ndim == 2:
        signal = signal.mean(axis=1)

    if not np.isfinite(signal).all():
        raise ValueError("Audio contains non-finite (NaN/Inf) samples.")
    return signal


def load_wav(wav_path: Path | str, target_sr: int = 16000) -> tuple[np.ndarray, int]:
    """Load a mono float64 WAV signal resampled to ``target_sr``."""
    target_sr_int = _validate_sr(target_sr, name="target_sr")
    path = Path(wav_path)
    if not path.is_file():
        raise FileNotFoundError(f"WAV file not found: {path}")

    try:
        sr, data = wavfile.read(str(path))
    except Exception as exc:
        raise ValueError(f"Failed to read WAV file '{path}': {exc}") from exc

    if int(sr) <= 0:
        raise ValueError(f"WAV file '{path}' has invalid sample rate: {sr}.")
    if data.size == 0:
        raise ValueError(f"WAV file '{path}' contains no audio samples.")

    signal = _to_float_mono(data)
    if sr != target_sr_int and signal.size > 0:
        g = math.gcd(int(sr), target_sr_int)
        signal = resample_poly(signal, target_sr_int // g, int(sr) // g)
        if not np.isfinite(signal).all():
            raise ValueError(f"Resampling produced non-finite samples for '{path}'.")
        sr = target_sr_int
    return signal, int(sr)


def save_wav(wav_path: Path | str, signal: np.ndarray, sr: int = 16000) -> None:
    """Save a float signal clipped to [-1, 1] as 16-bit PCM WAV."""
    sr_int = _validate_sr(sr)
    arr = np.asarray(signal, dtype=np.float64)
    if arr.ndim != 1:
        raise ValueError(f"Expected 1-D mono signal for save_wav, got {arr.ndim}-D.")
    if arr.size == 0:
        raise ValueError("Cannot save an empty audio signal.")
    if not np.isfinite(arr).all():
        raise ValueError("Cannot save audio containing non-finite (NaN/Inf) samples.")

    out = Path(wav_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    pcm = np.clip(arr, -1.0, 1.0)
    wavfile.write(str(out), sr_int, (pcm * 32767.0).astype(np.int16))


def bandpass_filter(
    signal: np.ndarray,
    sr: int,
    low_hz: float,
    high_hz: float,
    order: int = 4,
) -> np.ndarray:
    """Apply zero-phase Butterworth bandpass filter safe for short/Nyquist edges."""
    nyq = 0.5 * sr
    low = max(10.0, low_hz) / nyq
    high = min(nyq * 0.96, high_hz) / nyq
    if low >= high or signal.size < 32:
        return signal.copy()
    sos = butter(order, [low, high], btype="bandpass", output="sos")
    padlen = min(3 * (2 * sos.shape[0]), signal.size - 1)
    return sosfiltfilt(sos, signal, padlen=padlen)


def spectral_gate(
    signal: np.ndarray,
    sr: int,
    strength: float = 1.35,
    floor: float = 0.12,
) -> np.ndarray:
    """Suppress stationary background noise (e.g., clinic fan/hum) via STFT gating."""
    if signal.size < 512:
        return signal.copy()
    nperseg = min(512, signal.size)
    noverlap = nperseg // 2
    _, _, spec = stft(signal, fs=sr, nperseg=nperseg, noverlap=noverlap)
    mag = np.abs(spec)
    frame_energy = np.mean(mag**2, axis=0)
    n_quiet = max(1, int(np.ceil(0.20 * len(frame_energy))))
    quiet_idx = np.argsort(frame_energy)[:n_quiet]
    noise_profile = np.median(mag[:, quiet_idx], axis=1, keepdims=True)
    threshold = strength * noise_profile
    gain = np.where(mag >= threshold, 1.0, np.maximum(floor, mag / (threshold + 1e-12)))
    _, recon = istft(spec * gain, fs=sr, nperseg=nperseg, noverlap=noverlap)
    if recon.size >= signal.size:
        return recon[: signal.size]
    return np.pad(recon, (0, signal.size - recon.size))


def normalize_rms(signal: np.ndarray, target_dbfs: float = -20.0) -> np.ndarray:
    """Scale signal to target RMS loudness while preventing clipping."""
    rms = float(np.sqrt(np.mean(signal**2) + 1e-12))
    if rms < 1e-8:
        return signal.copy()
    target_rms = 10.0 ** (target_dbfs / 20.0)
    scaled = signal * (target_rms / rms)
    peak = float(np.max(np.abs(scaled)) + 1e-12)
    if peak > 0.98:
        scaled = scaled * (0.98 / peak)
    return scaled


def preprocess_audio(
    signal: np.ndarray,
    sr: int,
    cfg: AudioConfig = AudioConfig(),
    denoise: bool = True,
) -> tuple[np.ndarray, int]:
    """Preprocess an in-memory waveform: DC removal, bandpass, optional denoising, RMS norm."""
    sr_int = _validate_sr(sr)
    clean = np.asarray(signal, dtype=np.float64)
    if clean.ndim != 1:
        raise ValueError("Expected 1-D mono audio signal.")
    if clean.size == 0:
        return clean, sr_int
    if not np.isfinite(clean).all():
        raise ValueError("Audio contains non-finite (NaN/Inf) samples.")

    clean = clean - float(np.mean(clean))
    clean = bandpass_filter(clean, sr_int, cfg.bandpass_low_hz, cfg.bandpass_high_hz)
    if denoise:
        clean = spectral_gate(clean, sr_int, strength=cfg.spectral_gate_strength, floor=cfg.spectral_gate_floor)
    clean = normalize_rms(clean, target_dbfs=cfg.target_rms_dbfs)
    return clean, sr_int


def preprocess_recording(
    wav_path: Path | str,
    cfg: AudioConfig = AudioConfig(),
    denoise: bool = True,
) -> tuple[np.ndarray, int]:
    """Load mono 16 kHz audio, DC-remove, bandpass, spectral gate, and RMS normalize."""
    signal, sr = load_wav(wav_path, target_sr=cfg.sample_rate)
    return preprocess_audio(signal, sr, cfg=cfg, denoise=denoise)


def detect_voice_activity(
    signal: np.ndarray,
    sr: int,
    cfg: AudioConfig = AudioConfig(),
) -> list[tuple[float, float, bool]]:
    """Return ``(start_s, end_s, is_speech)`` segments using frame RMS energy and ZCR."""
    sr_int = _validate_sr(sr)
    sig = np.asarray(signal, dtype=np.float64)
    if sig.ndim != 1:
        raise ValueError("Expected 1-D mono audio signal.")
    if sig.size == 0:
        return []
    if not np.isfinite(sig).all():
        raise ValueError("Audio contains non-finite (NaN/Inf) samples.")

    frame_len = max(16, int(round(cfg.frame_ms * sr_int / 1000.0)))
    hop_len = max(8, int(round(cfg.hop_ms * sr_int / 1000.0)))
    if sig.size < frame_len:
        dur = sig.size / sr_int
        return [(0.0, dur, bool(np.sqrt(np.mean(sig**2)) > 0.01))]

    n_frames = 1 + (sig.size - frame_len) // hop_len
    energies = np.empty(n_frames, dtype=np.float64)
    zcrs = np.empty(n_frames, dtype=np.float64)
    for i in range(n_frames):
        frame = sig[i * hop_len : i * hop_len + frame_len]
        energies[i] = np.sqrt(np.mean(frame**2) + 1e-12)
        zcrs[i] = float(np.mean(np.abs(np.diff(np.signbit(frame)))))

    noise_floor = float(np.percentile(energies, 15))
    peak_energy = float(np.percentile(energies, 95))
    thr = max(noise_floor * 2.2, noise_floor + cfg.vad_energy_ratio * (peak_energy - noise_floor))
    speech_mask = (energies >= thr) & (zcrs <= cfg.vad_zcr_max)

    # Smooth isolated spikes smaller than min_voiced_s or gaps smaller than min_pause_s
    hop_s = hop_len / sr_int
    min_pause_frames = max(1, int(round(cfg.min_pause_s / hop_s)))
    min_voiced_frames = max(1, int(round(cfg.min_voiced_s / hop_s)))

    # Fill short pauses
    mask = speech_mask.copy()
    i = 0
    while i < n_frames:
        if not mask[i]:
            j = i
            while j < n_frames and not mask[j]:
                j += 1
            if i > 0 and j < n_frames and (j - i) < min_pause_frames:
                mask[i:j] = True
            i = j
        else:
            i += 1

    # Drop short voiced bursts
    i = 0
    while i < n_frames:
        if mask[i]:
            j = i
            while j < n_frames and mask[j]:
                j += 1
            if (j - i) < min_voiced_frames:
                mask[i:j] = False
            i = j
        else:
            i += 1

    segments: list[tuple[float, float, bool]] = []
    i = 0
    total_dur = sig.size / sr_int
    while i < n_frames:
        state = bool(mask[i])
        j = i
        while j < n_frames and bool(mask[j]) == state:
            j += 1
        start_s = i * hop_s
        end_s = min(total_dur, j * hop_s if j < n_frames else total_dur)
        segments.append((start_s, end_s, state))
        i = j
    return segments
