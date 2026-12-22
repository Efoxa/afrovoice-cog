"""Cross-validation, permutation importance, SNR robustness, and IDEA risk fusion."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import StratifiedKFold

from .augmentation import simulate_smartphone_environment
from .config import AudioConfig, IDEAScreenConfig, NoiseProfileConfig
from .features import FEATURE_NAMES, extract_features
from .loaders import SpeechRecord
from .models import build_models
from .preprocess import preprocess_audio


@dataclass
class CVResult:
    """Summary metrics and curves for one classifier across stratified folds."""

    name: str
    auc: float
    accuracy: float
    sensitivity: float
    specificity: float
    f1: float
    fpr: np.ndarray
    tpr: np.ndarray
    y_true: np.ndarray
    y_prob: np.ndarray


def build_feature_table(
    records: list[SpeechRecord],
    cfg: AudioConfig = AudioConfig(),
    denoise: bool = True,
) -> pd.DataFrame:
    """Extract the 36-biomarker DataFrame plus metadata for all records."""
    rows: list[dict[str, float | int | str]] = []
    for rec in records:
        clean, sr = preprocess_audio(rec.signal, rec.sr, cfg=cfg, denoise=denoise)
        feats = extract_features(clean, sr, cfg=cfg)
        row: dict[str, float | int | str] = {
            "participant_id": rec.participant_id,
            "label": rec.label,
            "language": rec.language,
            "idea_score": -1 if rec.idea_score is None else rec.idea_score,
        }
        row.update(feats)
        rows.append(row)
    return pd.DataFrame(rows)


def _validate_binary_labels(labels: np.ndarray, n_splits: int) -> None:
    if labels.size == 0:
        raise ValueError("Dataset contains no rows.")
    unique_labels = set(int(v) for v in np.unique(labels))
    if not unique_labels.issubset({0, 1}) or len(unique_labels) < 2:
        raise ValueError(f"Expected binary labels {{0, 1}} with both classes present, got {sorted(unique_labels)}.")
    counts = np.bincount(labels, minlength=2)
    min_class_count = int(counts.min())
    if min_class_count < n_splits:
        raise ValueError(
            f"Minimum class count ({min_class_count}) is smaller than n_splits ({n_splits})."
        )
    min_train_per_class = min_class_count - math.ceil(min_class_count / n_splits)
    if min_train_per_class < 5:
        raise ValueError(
            f"Insufficient samples per class ({min_class_count}) for {n_splits}-fold CV with "
            f"5-fold probability calibration: need at least 5 training samples per class in every "
            f"fold (minimum 7 per class when n_splits=5)."
        )


def evaluate_models_cv(
    df: pd.DataFrame,
    n_splits: int = 5,
    random_state: int = 42,
) -> tuple[list[CVResult], pd.DataFrame]:
    """Run stratified k-fold CV across SVM and XGBoost and compute permutation importance."""
    if isinstance(n_splits, bool) or not isinstance(n_splits, (int, np.integer)) or int(n_splits) < 2:
        raise ValueError(f"n_splits must be an integer >= 2, got {n_splits!r}.")
    n_splits = int(n_splits)

    required_cols = {"label", *FEATURE_NAMES}
    missing = required_cols - set(df.columns)
    if missing:
        raise ValueError(f"Feature DataFrame is missing required columns: {sorted(missing)[:5]}...")
    if df.empty:
        raise ValueError("Feature DataFrame is empty.")
    if df["label"].isna().any():
        raise ValueError("Feature DataFrame contains missing labels.")

    y_series = pd.to_numeric(df["label"], errors="coerce")
    if y_series.isna().any() or not np.all(y_series == y_series.astype(int)):
        raise ValueError("Labels must be integers in {0, 1}.")
    y = y_series.to_numpy(dtype=int)
    _validate_binary_labels(y, n_splits=n_splits)

    X = df[list(FEATURE_NAMES)].to_numpy(dtype=np.float64)
    X = np.nan_to_num(X, nan=0.0, posinf=0.0, neginf=0.0)

    skf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=random_state)
    models = build_models(random_state=random_state)
    results: list[CVResult] = []
    importance_accum = np.zeros(len(FEATURE_NAMES), dtype=np.float64)
    best_name = ""
    best_auc = -1.0

    for name, pipe in models.items():
        oof_prob = np.zeros(len(y), dtype=np.float64)
        for train_idx, test_idx in skf.split(X, y):
            pipe.fit(X[train_idx], y[train_idx])
            oof_prob[test_idx] = pipe.predict_proba(X[test_idx])[:, 1]

        y_pred = (oof_prob >= 0.5).astype(int)
        tn, fp, fn, tp = confusion_matrix(y, y_pred, labels=[0, 1]).ravel()
        sens = float(tp / max(tp + fn, 1))
        spec = float(tn / max(tn + fp, 1))
        auc = float(roc_auc_score(y, oof_prob))
        fpr, tpr, _ = roc_curve(y, oof_prob)
        results.append(
            CVResult(
                name=name,
                auc=auc,
                accuracy=float(accuracy_score(y, y_pred)),
                sensitivity=sens,
                specificity=spec,
                f1=float(f1_score(y, y_pred, zero_division=0)),
                fpr=fpr,
                tpr=tpr,
                y_true=y,
                y_prob=oof_prob,
            )
        )
        if auc > best_auc:
            best_auc = auc
            best_name = name

    # Compute permutation importance on the highest-AUC model (5-fold averaged)
    best_pipe = build_models(random_state=random_state)[best_name]
    for train_idx, test_idx in skf.split(X, y):
        best_pipe.fit(X[train_idx], y[train_idx])
        perm = permutation_importance(
            best_pipe,
            X[test_idx],
            y[test_idx],
            n_repeats=5,
            scoring="roc_auc",
            random_state=random_state,
        )
        importance_accum += perm.importances_mean / n_splits

    imp_df = (
        pd.DataFrame({"feature": list(FEATURE_NAMES), "importance": importance_accum})
        .sort_values("importance", ascending=False)
        .reset_index(drop=True)
    )
    return results, imp_df


def evaluate_snr_robustness(
    records: list[SpeechRecord],
    noise_cfg: NoiseProfileConfig = NoiseProfileConfig(),
    audio_cfg: AudioConfig = AudioConfig(),
    model_name: str = "SVM (RBF)",
    random_state: int = 42,
) -> pd.DataFrame:
    """Compare raw noisy audio vs. AfroVoice-Cog denoised audio across SNR levels."""
    if not records:
        raise ValueError("Cannot evaluate SNR robustness on an empty record list.")
    available_models = build_models(random_state=random_state)
    if model_name not in available_models:
        raise ValueError(f"Unknown model_name {model_name!r}; expected one of {sorted(available_models)}.")

    labels = np.asarray([r.label for r in records], dtype=int)
    _validate_binary_labels(labels, n_splits=5)

    # Train reference model on clean preprocessed features
    clean_df = build_feature_table(records, cfg=audio_cfg, denoise=True)
    X_clean = np.nan_to_num(clean_df[list(FEATURE_NAMES)].to_numpy(dtype=np.float64))
    y = clean_df["label"].to_numpy(dtype=int)

    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=random_state)
    rows: list[dict[str, float | str | bool]] = []

    for snr in noise_cfg.snr_levels_db:
        for denoise in (False, True):
            noisy_records = [
                SpeechRecord(
                    participant_id=r.participant_id,
                    signal=simulate_smartphone_environment(
                        r.signal,
                        r.sr,
                        snr_db=snr,
                        noise_type="clinic_hum",
                        seed=random_state + idx,
                        cfg=noise_cfg,
                    ),
                    sr=r.sr,
                    label=r.label,
                    language=r.language,
                    idea_score=r.idea_score,
                    is_synthetic=r.is_synthetic,
                )
                for idx, r in enumerate(records)
            ]
            noisy_df = build_feature_table(noisy_records, cfg=audio_cfg, denoise=denoise)
            X_noisy = np.nan_to_num(noisy_df[list(FEATURE_NAMES)].to_numpy(dtype=np.float64))

            oof_prob = np.zeros(len(y), dtype=np.float64)
            for train_idx, test_idx in skf.split(X_clean, y):
                pipe = build_models(random_state=random_state)[model_name]
                pipe.fit(X_clean[train_idx], y[train_idx])
                oof_prob[test_idx] = pipe.predict_proba(X_noisy[test_idx])[:, 1]

            auc = float(roc_auc_score(y, oof_prob))
            f1 = float(f1_score(y, (oof_prob >= 0.5).astype(int), zero_division=0))
            rows.append(
                {
                    "snr_db": snr,
                    "denoised": denoise,
                    "pipeline": "AfroVoice-Cog Denoised" if denoise else "Raw Noisy",
                    "roc_auc": round(auc, 4),
                    "f1": round(f1, 4),
                }
            )
    return pd.DataFrame(rows)


def compute_zscore_profile(
    sample_feats: dict[str, float],
    control_df: pd.DataFrame,
    top_n: int = 8,
) -> pd.DataFrame:
    """Rank a recording's acoustic biomarkers by deviation from healthy-control norm."""
    if control_df.empty:
        raise ValueError("control_df must contain at least one healthy-control row.")
    if isinstance(top_n, bool) or not isinstance(top_n, (int, np.integer)) or int(top_n) < 1:
        raise ValueError(f"top_n must be an integer >= 1, got {top_n!r}.")
    missing_cols = set(FEATURE_NAMES) - set(control_df.columns)
    if missing_cols:
        raise ValueError(f"control_df is missing required feature columns: {sorted(missing_cols)[:5]}...")
    missing_feats = set(FEATURE_NAMES) - set(sample_feats.keys())
    if missing_feats:
        raise ValueError(f"sample_feats is missing required feature keys: {sorted(missing_feats)[:5]}...")

    rows = []
    for name in FEATURE_NAMES:
        mu = float(control_df[name].mean())
        sd_raw = float(control_df[name].std())
        sd = (0.0 if not math.isfinite(sd_raw) else sd_raw) + 1e-9
        val = float(sample_feats[name])
        z = (val - mu) / sd
        rows.append({"feature": name, "value": val, "control_mean": mu, "z_score": z, "abs_z": abs(z)})
    return pd.DataFrame(rows).sort_values("abs_z", ascending=False).head(int(top_n)).drop(columns=["abs_z"])


def fuse_with_idea_screen(
    acoustic_prob: float,
    idea_score: int | None,
    idea_cfg: IDEAScreenConfig = IDEAScreenConfig(),
) -> dict[str, str | float | int | None]:
    """Combine acoustic risk probability with the optional Nigeria-validated IDEA screen."""
    if (
        isinstance(acoustic_prob, bool)
        or not isinstance(acoustic_prob, (int, float, np.integer, np.floating))
        or not math.isfinite(float(acoustic_prob))
        or not (0.0 <= float(acoustic_prob) <= 1.0)
    ):
        raise ValueError(f"acoustic_prob must be a finite float in [0.0, 1.0], got {acoustic_prob!r}.")
    prob = float(acoustic_prob)

    if idea_score is None:
        tier = "high_priority" if prob >= 0.70 else ("monitor" if prob >= 0.45 else "low_risk")
        return {"acoustic_prob": round(prob, 3), "idea_score": None, "idea_band": None, "triage_tier": tier}

    band = idea_cfg.classify(idea_score)
    if band == "high_risk" and prob >= 0.50:
        tier = "urgent_clinical_referral"
    elif band == "high_risk" or (band == "borderline" and prob >= 0.60):
        tier = "priority_clinical_review"
    elif band == "borderline" or prob >= 0.50:
        tier = "follow_up_rescreen"
    else:
        tier = "low_risk"
    return {
        "acoustic_prob": round(prob, 3),
        "idea_score": int(idea_score),
        "idea_band": band,
        "triage_tier": tier,
    }
