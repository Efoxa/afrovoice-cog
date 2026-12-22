"""Black-box hardening, validation, warning-free, and empirical preservation tests."""

from __future__ import annotations

import math
import sys
import warnings
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from scipy.io import wavfile

from afrovoice_cog.augmentation import simulate_smartphone_environment
from afrovoice_cog.config import AudioConfig, IDEAScreenConfig, NoiseProfileConfig
from afrovoice_cog.evaluate import (
    build_feature_table,
    compute_zscore_profile,
    evaluate_models_cv,
    evaluate_snr_robustness,
    fuse_with_idea_screen,
)
from afrovoice_cog.features import (
    FEATURE_NAMES,
    extract_features,
    extract_opensmile_egemaps,
)
from afrovoice_cog.loaders import (
    SpeechRecord,
    load_adresso_cohort,
    load_benin_field_cohort,
)
from afrovoice_cog.models import build_models
from afrovoice_cog.plots import (
    plot_feature_importance,
    plot_roc_comparison,
    plot_snr_robustness,
    plot_waveform_vad,
)
from afrovoice_cog.preprocess import (
    detect_voice_activity,
    load_wav,
    preprocess_audio,
    save_wav,
)
from afrovoice_cog.synthetic import generate_synthetic_cohort


# ---------------------------------------------------------------------------
# 1. Warning-free models & N=120 empirical preservation
# ---------------------------------------------------------------------------


def test_models_cv_and_snr_zero_warnings() -> None:
    """CV and SNR evaluation must emit zero FutureWarning or RuntimeWarning."""
    records = generate_synthetic_cohort(n_subjects=20, duration_s=6.0, seed=11)
    df = build_feature_table(records, denoise=True)

    with warnings.catch_warnings():
        warnings.simplefilter("error", FutureWarning)
        warnings.simplefilter("error", RuntimeWarning)
        warnings.simplefilter("error", DeprecationWarning)
        models = build_models(random_state=11)
        assert "SVM (RBF)" in models
        assert "SVM (Linear)" in models
        results, imp_df = evaluate_models_cv(df, n_splits=5, random_state=11)
        assert len(results) >= 3
        assert len(imp_df) == 36
        snr_df = evaluate_snr_robustness(
            records,
            noise_cfg=NoiseProfileConfig(snr_levels_db=(20.0, 5.0)),
            random_state=11,
        )
        assert len(snr_df) == 4


def test_empirical_preservation_n120_cohort() -> None:
    """Verify N=120 synthetic CV=1.0, perm_imp=0.0, and SNR ~0.63 -> 0.50 drop."""
    records = generate_synthetic_cohort(n_subjects=120, sr=16000, duration_s=16.0, seed=42)
    assert len(records) == 120
    assert sum(r.label == 0 for r in records) == 60
    assert sum(r.label == 1 for r in records) == 60

    with warnings.catch_warnings():
        warnings.simplefilter("error", FutureWarning)
        warnings.simplefilter("error", RuntimeWarning)
        df = build_feature_table(records, denoise=True)
        results, imp_df = evaluate_models_cv(df, n_splits=5, random_state=42)

        by_name = {r.name: r for r in results}
        assert by_name["SVM (RBF)"].auc == pytest.approx(1.0, abs=1e-6)
        assert by_name["SVM (RBF)"].f1 == pytest.approx(1.0, abs=1e-6)
        assert by_name["SVM (Linear)"].auc == pytest.approx(1.0, abs=1e-6)
        assert by_name["SVM (Linear)"].f1 == pytest.approx(1.0, abs=1e-6)
        third = by_name.get("XGBoost") or by_name.get("GradientBoosting")
        assert third is not None
        assert third.auc >= 0.99

        # Separable synthetic cohort feature redundancy yields 0.0 permutation importance
        assert float(imp_df["importance"].max()) == pytest.approx(0.0, abs=1e-6)

        snr_df = evaluate_snr_robustness(
            records,
            noise_cfg=NoiseProfileConfig(),
            audio_cfg=AudioConfig(),
            random_state=42,
        )

    for pipeline in ("Raw Noisy", "AfroVoice-Cog Denoised"):
        sub = snr_df[snr_df["pipeline"] == pipeline].set_index("snr_db")
        assert 0.55 < float(sub.loc[20.0, "roc_auc"]) < 0.75
        assert float(sub.loc[10.0, "roc_auc"]) == pytest.approx(0.50, abs=0.02)
        assert float(sub.loc[5.0, "roc_auc"]) == pytest.approx(0.50, abs=0.02)


# ---------------------------------------------------------------------------
# 2. Config validation
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "kwargs",
    [
        {"sample_rate": 0},
        {"sample_rate": -16000},
        {"bandpass_low_hz": 0.0},
        {"bandpass_low_hz": 8000.0, "bandpass_high_hz": 7500.0},
        {"frame_ms": 0.0},
        {"hop_ms": 0.0},
        {"frame_ms": 20.0, "hop_ms": 25.0},
        {"vad_energy_ratio": 0.0},
        {"vad_energy_ratio": 1.0},
        {"vad_zcr_max": 0.0},
        {"vad_zcr_max": 1.2},
        {"min_pause_s": 0.0},
        {"min_voiced_s": -0.1},
        {"spectral_gate_strength": -0.5},
        {"spectral_gate_floor": -0.01},
        {"spectral_gate_floor": 1.01},
    ],
)
def test_audio_config_rejects_invalid_values(kwargs: dict) -> None:
    with pytest.raises(ValueError):
        AudioConfig(**kwargs)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"snr_levels_db": ()},
        {"snr_levels_db": (float("nan"),)},
        {"snr_levels_db": (float("inf"),)},
        {"telephony_low_hz": 0.0},
        {"telephony_low_hz": 4000.0, "telephony_high_hz": 3400.0},
        {"noise_types": ()},
        {"noise_types": ("clinic_hum", "unknown_noise")},
    ],
)
def test_noise_profile_config_rejects_invalid_values(kwargs: dict) -> None:
    with pytest.raises(ValueError):
        NoiseProfileConfig(**kwargs)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"max_score": 0},
        {"high_risk_max": -1},
        {"high_risk_max": 9, "borderline_max": 9},
        {"borderline_max": 15, "max_score": 15},
        {"prompts": ()},
    ],
)
def test_idea_screen_config_rejects_invalid_values(kwargs: dict) -> None:
    with pytest.raises(ValueError):
        IDEAScreenConfig(**kwargs)


def test_idea_screen_classify_validation() -> None:
    cfg = IDEAScreenConfig()
    assert cfg.classify(np.int64(7)) == "high_risk"
    assert cfg.classify(8) == "borderline"
    assert cfg.classify(10) == "normal"

    for bad_type in (True, False, 7.0, "7", None):
        with pytest.raises(TypeError):
            cfg.classify(bad_type)  # type: ignore[arg-type]

    for bad_range in (-1, 16, 99):
        with pytest.raises(ValueError):
            cfg.classify(bad_range)


# ---------------------------------------------------------------------------
# 3. Preprocess & augmentation hardening
# ---------------------------------------------------------------------------


def test_load_wav_hardening_and_uint8_centering(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        load_wav(tmp_path / "does_not_exist.wav")

    with pytest.raises(ValueError):
        load_wav(tmp_path / "x.wav", target_sr=0)

    corrupt = tmp_path / "corrupt.wav"
    corrupt.write_bytes(b"NOT_A_RIFF_WAV_FILE")
    with pytest.raises(ValueError):
        load_wav(corrupt)

    empty_wav = tmp_path / "empty.wav"
    wavfile.write(str(empty_wav), 16000, np.array([], dtype=np.int16))
    with pytest.raises(ValueError):
        load_wav(empty_wav)

    # 8-bit unsigned PCM WAV silence is 128; centering must yield ~0.0, not +0.5
    uint8_silence = tmp_path / "u8_silence.wav"
    wavfile.write(str(uint8_silence), 16000, np.full(1600, 128, dtype=np.uint8))
    sig_u8, sr_u8 = load_wav(uint8_silence, target_sr=16000)
    assert sr_u8 == 16000
    assert abs(float(np.mean(sig_u8))) < 1e-3

    # Stereo int16 WAV downmixes to 1-D mono
    stereo = tmp_path / "stereo.wav"
    t = np.linspace(0, 0.2, 3200, endpoint=False)
    ch = (0.2 * np.sin(2 * np.pi * 220 * t) * 32767).astype(np.int16)
    wavfile.write(str(stereo), 16000, np.column_stack([ch, ch]))
    mono, _ = load_wav(stereo, target_sr=16000)
    assert mono.ndim == 1
    assert mono.size == 3200


def test_save_wav_and_preprocess_audio_validation(tmp_path: Path) -> None:
    sig = np.zeros(1600, dtype=np.float64)
    with pytest.raises(ValueError):
        save_wav(tmp_path / "bad_sr.wav", sig, sr=0)
    with pytest.raises(ValueError):
        save_wav(tmp_path / "empty.wav", np.array([]), sr=16000)
    with pytest.raises(ValueError):
        save_wav(tmp_path / "2d.wav", np.zeros((10, 2)), sr=16000)
    with pytest.raises(ValueError):
        save_wav(tmp_path / "nan.wav", np.array([0.0, float("nan")]), sr=16000)

    with pytest.raises(ValueError):
        preprocess_audio(sig, sr=0)
    with pytest.raises(ValueError):
        preprocess_audio(np.zeros((100, 2)), sr=16000)
    with pytest.raises(ValueError):
        preprocess_audio(np.array([0.1, float("inf"), 0.2]), sr=16000)

    empty_out, out_sr = preprocess_audio(np.array([], dtype=np.float64), sr=16000)
    assert empty_out.size == 0
    assert out_sr == 16000


def test_detect_voice_activity_empty_and_bad_sr() -> None:
    with pytest.raises(ValueError):
        detect_voice_activity(np.zeros(100), sr=0)

    with warnings.catch_warnings():
        warnings.simplefilter("error", RuntimeWarning)
        segs = detect_voice_activity(np.array([], dtype=np.float64), sr=16000)
    assert segs == []


def test_augmentation_validation() -> None:
    sig = 0.2 * np.sin(2 * np.pi * 150.0 * np.linspace(0, 1.0, 16000, endpoint=False))
    with pytest.raises(ValueError):
        simulate_smartphone_environment(sig, sr=0, snr_db=10.0)
    with pytest.raises(ValueError):
        simulate_smartphone_environment(sig, sr=16000, snr_db=float("nan"))
    with pytest.raises(ValueError):
        simulate_smartphone_environment(np.array([0.0, float("nan")]), sr=16000, snr_db=10.0)
    with pytest.raises(ValueError):
        simulate_smartphone_environment(sig, sr=16000, snr_db=10.0, noise_type="invalid")


# ---------------------------------------------------------------------------
# 4. Features, synthetic & loaders hardening
# ---------------------------------------------------------------------------


def test_extract_features_validation_and_zero_slope_no_rankwarning() -> None:
    with pytest.raises(ValueError):
        extract_features(np.zeros(1600), sr=0)
    with pytest.raises(ValueError):
        extract_features(np.array([]), sr=16000)
    with pytest.raises(ValueError):
        extract_features(np.zeros((100, 2)), sr=16000)
    with pytest.raises(ValueError):
        extract_features(np.array([0.0, float("nan"), 0.1]), sr=16000)

    # Pure constant-frequency sine burst where f0_st is flat / short
    sr = 16000
    t = np.linspace(0, 0.2, int(0.2 * sr), endpoint=False)
    tone = 0.3 * np.sin(2 * np.pi * 150.0 * t)
    with warnings.catch_warnings():
        warnings.simplefilter("error", RuntimeWarning)
        warnings.simplefilter("error", UserWarning)
        feats = extract_features(tone, sr)
    assert len(feats) == 36
    assert all(math.isfinite(v) for v in feats.values())


def test_opensmile_absent_returns_none(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, "opensmile", None)
    assert extract_opensmile_egemaps(np.zeros(1600, dtype=np.float32), 16000) is None


def test_generate_synthetic_cohort_validation() -> None:
    with pytest.raises(ValueError):
        generate_synthetic_cohort(n_subjects=1)
    with pytest.raises(ValueError):
        generate_synthetic_cohort(n_subjects=4, sr=0)
    with pytest.raises(ValueError):
        generate_synthetic_cohort(n_subjects=4, duration_s=0.2)


def test_load_adresso_cohort_hardening(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        load_adresso_cohort(tmp_path / "missing_dir")

    root = tmp_path / "adresso"
    (root / "ad").mkdir(parents=True)
    (root / "cn").mkdir(parents=True)

    # Empty folders -> error
    with pytest.raises((RuntimeError, ValueError)):
        load_adresso_cohort(root)

    # Populate valid WAVs
    t = np.linspace(0, 1.0, 16000, endpoint=False)
    sig = 0.2 * np.sin(2 * np.pi * 180.0 * t)
    save_wav(root / "ad" / "S01.wav", sig, 16000)
    save_wav(root / "cn" / "S02.wav", sig, 16000)

    # Explicit missing metadata_csv must raise FileNotFoundError, never silently ignore
    with pytest.raises(FileNotFoundError):
        load_adresso_cohort(root, metadata_csv=tmp_path / "nonexistent_meta.csv")

    meta = tmp_path / "meta.csv"
    meta.write_text("ID,mmse\nS01,19\nS02,29\n", encoding="utf-8")
    recs = load_adresso_cohort(root, metadata_csv=meta)
    assert len(recs) == 2
    by_id = {r.participant_id: r for r in recs}
    assert by_id["S01"].label == 1 and by_id["S01"].mmse == 19.0
    assert by_id["S02"].label == 0 and by_id["S02"].mmse == 29.0


def test_load_benin_field_cohort_hardening(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        load_benin_field_cohort(tmp_path / "missing.csv")

    empty_csv = tmp_path / "empty.csv"
    empty_csv.write_text("participant_id,audio_path,idea_score\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_benin_field_cohort(empty_csv)

    bad_cols = tmp_path / "bad_cols.csv"
    bad_cols.write_text("participant_id,audio_path\nP1,a.wav\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_benin_field_cohort(bad_cols)

    t = np.linspace(0, 1.0, 16000, endpoint=False)
    save_wav(tmp_path / "p1.wav", 0.2 * np.sin(2 * np.pi * 170 * t), 16000)

    missing_wav = tmp_path / "missing_wav.csv"
    missing_wav.write_text("participant_id,audio_path,idea_score\nP1,no_such.wav,6\n", encoding="utf-8")
    with pytest.raises(FileNotFoundError):
        load_benin_field_cohort(missing_wav)

    bad_idea = tmp_path / "bad_idea.csv"
    bad_idea.write_text("participant_id,audio_path,idea_score\nP1,p1.wav,18\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_benin_field_cohort(bad_idea)

    bad_label = tmp_path / "bad_label.csv"
    bad_label.write_text("participant_id,audio_path,idea_score,label\nP1,p1.wav,6,2\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_benin_field_cohort(bad_label)

    # Valid manifest with empty/NaN language must fall back to "en-NG", never "nan"
    good_csv = tmp_path / "good.csv"
    good_csv.write_text("participant_id,audio_path,idea_score,language\nP1,p1.wav,6,\n", encoding="utf-8")
    recs = load_benin_field_cohort(good_csv)
    assert len(recs) == 1
    assert recs[0].language == "en-NG"
    assert recs[0].label == 1
    assert recs[0].idea_score == 6


# ---------------------------------------------------------------------------
# 5. Evaluate & Plots hardening
# ---------------------------------------------------------------------------


def test_evaluate_validation() -> None:
    # Small cohort < 7 per class for cv=5 + 5-fold calibration
    records_small = generate_synthetic_cohort(n_subjects=12, duration_s=4.0, seed=5)
    df_small = build_feature_table(records_small, denoise=True)
    with pytest.raises(ValueError):
        evaluate_models_cv(df_small, n_splits=5)

    with pytest.raises(ValueError):
        evaluate_models_cv(df_small, n_splits=1)

    with pytest.raises(ValueError):
        evaluate_models_cv(df_small.drop(columns=["duration_s"]), n_splits=2)

    df_one_class = df_small.copy()
    df_one_class["label"] = 0
    with pytest.raises(ValueError):
        evaluate_models_cv(df_one_class, n_splits=2)

    with pytest.raises(ValueError):
        evaluate_snr_robustness([])
    with pytest.raises(ValueError):
        evaluate_snr_robustness(records_small)
    records_ok = generate_synthetic_cohort(n_subjects=14, duration_s=4.0, seed=5)
    with pytest.raises(ValueError):
        evaluate_snr_robustness(records_ok, model_name="NonExistentModel")

    with pytest.raises(ValueError):
        compute_zscore_profile({k: 0.0 for k in FEATURE_NAMES}, df_small.iloc[0:0])
    with pytest.raises(ValueError):
        compute_zscore_profile({k: 0.0 for k in FEATURE_NAMES}, df_small[df_small["label"] == 0], top_n=0)

    for bad_prob in (-0.1, 1.1, float("nan"), float("inf")):
        with pytest.raises(ValueError):
            fuse_with_idea_screen(bad_prob, 10)
    with pytest.raises(TypeError):
        fuse_with_idea_screen(0.5, True)  # type: ignore[arg-type]


def test_plots_validation_title_and_no_figure_leaks(tmp_path: Path) -> None:
    plt.close("all")
    with pytest.raises(ValueError):
        plot_roc_comparison([], tmp_path / "roc.png")
    with pytest.raises(ValueError):
        plot_feature_importance(pd.DataFrame(columns=["feature", "importance"]), tmp_path / "imp.png")
    with pytest.raises(ValueError):
        plot_snr_robustness(pd.DataFrame(columns=["snr_db", "pipeline", "roc_auc"]), tmp_path / "snr.png")
    with pytest.raises(ValueError):
        plot_waveform_vad(np.array([]), 16000, "empty", tmp_path / "vad.png")

    records = generate_synthetic_cohort(n_subjects=16, duration_s=4.0, seed=3)
    df = build_feature_table(records, denoise=True)
    res, imp = evaluate_models_cv(df, n_splits=5, random_state=3)
    roc_path = plot_roc_comparison(res, tmp_path / "roc_custom.png", title="Custom ADReSSo Title")
    imp_path = plot_feature_importance(imp, tmp_path / "imp.png")
    vad_path = plot_waveform_vad(records[0].signal, records[0].sr, "Sample", tmp_path / "vad.png")
    assert roc_path.is_file() and imp_path.is_file() and vad_path.is_file()
    assert len(plt.get_fignums()) == 0
