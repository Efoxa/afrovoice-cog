"""Configuration dataclasses for AfroVoice-Cog."""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np


def _is_real_int(value: object) -> bool:
    return isinstance(value, (int, np.integer)) and not isinstance(value, bool)


def _is_finite_number(value: object) -> bool:
    return (
        isinstance(value, (int, float, np.integer, np.floating))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
    )


@dataclass(frozen=True)
class AudioConfig:
    """Parameters governing speech resampling, filtering, denoising, and VAD."""

    sample_rate: int = 16000
    bandpass_low_hz: float = 70.0
    bandpass_high_hz: float = 7500.0
    frame_ms: float = 25.0
    hop_ms: float = 10.0
    target_rms_dbfs: float = -20.0
    vad_energy_ratio: float = 0.08
    vad_zcr_max: float = 0.35
    min_pause_s: float = 0.25
    min_voiced_s: float = 0.08
    spectral_gate_strength: float = 1.35
    spectral_gate_floor: float = 0.12

    def __post_init__(self) -> None:
        if not _is_real_int(self.sample_rate) or int(self.sample_rate) <= 0:
            raise ValueError(f"sample_rate must be a positive integer, got {self.sample_rate!r}.")
        if (
            not _is_finite_number(self.bandpass_low_hz)
            or not _is_finite_number(self.bandpass_high_hz)
            or not (0.0 < float(self.bandpass_low_hz) < float(self.bandpass_high_hz))
        ):
            raise ValueError(
                f"Expected 0 < bandpass_low_hz < bandpass_high_hz, got "
                f"({self.bandpass_low_hz!r}, {self.bandpass_high_hz!r})."
            )
        if not _is_finite_number(self.frame_ms) or float(self.frame_ms) <= 0.0:
            raise ValueError(f"frame_ms must be > 0, got {self.frame_ms!r}.")
        if (
            not _is_finite_number(self.hop_ms)
            or not (0.0 < float(self.hop_ms) <= float(self.frame_ms))
        ):
            raise ValueError(
                f"Expected 0 < hop_ms <= frame_ms ({self.frame_ms!r}), got {self.hop_ms!r}."
            )
        if not _is_finite_number(self.target_rms_dbfs):
            raise ValueError(f"target_rms_dbfs must be finite, got {self.target_rms_dbfs!r}.")
        if not _is_finite_number(self.vad_energy_ratio) or not (0.0 < float(self.vad_energy_ratio) < 1.0):
            raise ValueError(f"vad_energy_ratio must be in (0, 1), got {self.vad_energy_ratio!r}.")
        if not _is_finite_number(self.vad_zcr_max) or not (0.0 < float(self.vad_zcr_max) <= 1.0):
            raise ValueError(f"vad_zcr_max must be in (0, 1], got {self.vad_zcr_max!r}.")
        if not _is_finite_number(self.min_pause_s) or float(self.min_pause_s) <= 0.0:
            raise ValueError(f"min_pause_s must be > 0, got {self.min_pause_s!r}.")
        if not _is_finite_number(self.min_voiced_s) or float(self.min_voiced_s) <= 0.0:
            raise ValueError(f"min_voiced_s must be > 0, got {self.min_voiced_s!r}.")
        if not _is_finite_number(self.spectral_gate_strength) or float(self.spectral_gate_strength) < 0.0:
            raise ValueError(f"spectral_gate_strength must be >= 0, got {self.spectral_gate_strength!r}.")
        if not _is_finite_number(self.spectral_gate_floor) or not (0.0 <= float(self.spectral_gate_floor) <= 1.0):
            raise ValueError(f"spectral_gate_floor must be in [0, 1], got {self.spectral_gate_floor!r}.")


@dataclass(frozen=True)
class NoiseProfileConfig:
    """Parameters for realistic clinic and smartphone SNR stress-testing."""

    snr_levels_db: tuple[float, ...] = (20.0, 10.0, 5.0)
    telephony_low_hz: float = 300.0
    telephony_high_hz: float = 3400.0
    noise_types: tuple[str, ...] = ("clinic_hum", "babble", "gsm_bandlimit")

    def __post_init__(self) -> None:
        if len(self.snr_levels_db) < 1 or not all(_is_finite_number(x) for x in self.snr_levels_db):
            raise ValueError(f"snr_levels_db must be a non-empty tuple of finite numbers, got {self.snr_levels_db!r}.")
        if (
            not _is_finite_number(self.telephony_low_hz)
            or not _is_finite_number(self.telephony_high_hz)
            or not (0.0 < float(self.telephony_low_hz) < float(self.telephony_high_hz))
        ):
            raise ValueError(
                f"Expected 0 < telephony_low_hz < telephony_high_hz, got "
                f"({self.telephony_low_hz!r}, {self.telephony_high_hz!r})."
            )
        valid_types = {"clinic_hum", "babble", "gsm_bandlimit"}
        if len(self.noise_types) < 1 or not set(self.noise_types).issubset(valid_types):
            raise ValueError(
                f"noise_types must be a non-empty subset of {sorted(valid_types)}, got {self.noise_types!r}."
            )


@dataclass(frozen=True)
class IDEAScreenConfig:
    """Nigeria-validated IDEA (Identification and Intervention for Dementia in Elderly Africans) cutoffs."""

    max_score: int = 15
    high_risk_max: int = 7      # <= 7: Probable dementia / high risk
    borderline_max: int = 9     # 8-9: Borderline / possible MCI
    # >= 10: Normal cognitive range
    prompts: tuple[str, ...] = field(
        default_factory=lambda: (
            "market_scene_description",
            "verbal_fluency_animals_foods",
        )
    )

    def __post_init__(self) -> None:
        if not _is_real_int(self.max_score) or int(self.max_score) < 1:
            raise ValueError(f"max_score must be an integer >= 1, got {self.max_score!r}.")
        if not _is_real_int(self.high_risk_max) or not _is_real_int(self.borderline_max):
            raise ValueError("high_risk_max and borderline_max must be integers.")
        if not (0 <= int(self.high_risk_max) < int(self.borderline_max) < int(self.max_score)):
            raise ValueError(
                f"Expected 0 <= high_risk_max < borderline_max < max_score, got "
                f"({self.high_risk_max!r}, {self.borderline_max!r}, {self.max_score!r})."
            )
        if len(self.prompts) < 1:
            raise ValueError("prompts must contain at least one prompt identifier.")

    def classify(self, score: int) -> str:
        """Map an integer IDEA score (0-15) to a screening band."""
        if isinstance(score, bool) or not isinstance(score, (int, np.integer)):
            raise TypeError(f"IDEA score must be an integer, got {type(score).__name__}: {score!r}.")
        score_int = int(score)
        if not 0 <= score_int <= self.max_score:
            raise ValueError(f"IDEA score must be in [0, {self.max_score}], got {score_int}.")
        if score_int <= self.high_risk_max:
            return "high_risk"
        if score_int <= self.borderline_max:
            return "borderline"
        return "normal"
