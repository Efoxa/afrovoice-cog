"""Unit and integration tests for AfroVoice-Cog."""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from afrovoice_cog.augmentation import simulate_smartphone_environment
from afrovoice_cog.config import AudioConfig, IDEAScreenConfig
from afrovoice_cog.demo_app import build_offline_html_demo
from afrovoice_cog.evaluate import (
    build_feature_table,
    compute_zscore_profile,
    evaluate_models_cv,
    fuse_with_idea_screen,
)
from afrovoice_cog.features import FEATURE_NAMES, extract_features
from afrovoice_cog.preprocess import detect_voice_activity, preprocess_audio, save_wav, preprocess_recording
from afrovoice_cog.synthetic import generate_synthetic_cohort


def test_preprocess_and_wav_roundtrip(tmp_path: Path) -> None:
    sr = 16000
    t = np.linspace(0, 2.0, 2 * sr, endpoint=False)
    sig = 0.25 * np.sin(2 * np.pi * 180.0 * t) + 0.05
    wav_path = tmp_path / "sample.wav"
    save_wav(wav_path, sig, sr=sr)

    loaded, out_sr = preprocess_recording(wav_path, cfg=AudioConfig(), denoise=True)
    assert out_sr == sr
    assert loaded.shape == sig.shape
    assert np.isfinite(loaded).all()
    assert abs(float(np.mean(loaded))) < 0.01


def test_vad_detects_inserted_pause() -> None:
    sr = 16000
    t = np.linspace(0, 1.0, sr, endpoint=False)
    speech = 0.25 * np.sin(2 * np.pi * 160.0 * t)
    silence = np.zeros(int(0.8 * sr))
    sig = np.concatenate([speech, silence, speech])
    clean, _ = preprocess_audio(sig, sr, denoise=False)
    segs = detect_voice_activity(clean, sr)
    assert any(not is_v and (e - s) >= 0.4 for s, e, is_v in segs)
    assert any(is_v for _, _, is_v in segs)


def test_extract_features_36_finite() -> None:
    records = generate_synthetic_cohort(n_subjects=4, duration_s=8.0, seed=7)
    clean, sr = preprocess_audio(records[0].signal, records[0].sr, denoise=True)
    feats = extract_features(clean, sr)
    assert len(feats) == 36
    assert tuple(feats.keys()) == FEATURE_NAMES
    for k, v in feats.items():
        assert math.isfinite(v), f"Non-finite feature: {k}={v}"


def test_smartphone_augmentation_preserves_shape() -> None:
    sr = 16000
    t = np.linspace(0, 2.0, 2 * sr, endpoint=False)
    sig = 0.2 * np.sin(2 * np.pi * 200.0 * t)
    for ntype in ("clinic_hum", "babble", "gsm_bandlimit"):
        noisy = simulate_smartphone_environment(sig, sr, snr_db=10.0, noise_type=ntype, seed=1)
        assert noisy.shape == sig.shape
        assert np.all(np.abs(noisy) <= 1.0)


def test_idea_screen_fusion() -> None:
    cfg = IDEAScreenConfig()
    assert cfg.classify(5) == "high_risk"
    assert cfg.classify(8) == "borderline"
    assert cfg.classify(12) == "normal"
    out = fuse_with_idea_screen(0.75, 6, cfg)
    assert out["triage_tier"] == "urgent_clinical_referral"
    low = fuse_with_idea_screen(0.20, 13, cfg)
    assert low["triage_tier"] == "low_risk"


def test_end_to_end_cv_and_html_demo(tmp_path: Path) -> None:
    records = generate_synthetic_cohort(n_subjects=20, duration_s=8.0, seed=99)
    df = build_feature_table(records, denoise=True)
    results, imp_df = evaluate_models_cv(df, n_splits=5, random_state=99)
    assert len(results) >= 2
    assert all(0.5 <= r.auc <= 1.0 for r in results)
    assert len(imp_df) == 36

    z_df = compute_zscore_profile(df.iloc[-1].to_dict(), df[df["label"] == 0], top_n=5)
    assert len(z_df) == 5

    dummy = tmp_path / "dummy.png"
    dummy.write_bytes(b"\x89PNG\r\n\x1a\n")
    html_out = build_offline_html_demo(
        tmp_path / "demo.html",
        results=results,
        snr_rows=[],
        roc_png=dummy,
        imp_png=dummy,
        snr_png=dummy,
        vad_png=dummy,
    )
    assert html_out.is_file()
    assert "AfroVoice-Cog" in html_out.read_text(encoding="utf-8")
