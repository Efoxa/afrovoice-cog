"""Publication-grade diagnostic figures for AfroVoice-Cog."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .config import AudioConfig
from .evaluate import CVResult
from .preprocess import detect_voice_activity

PALETTE = {
    "navy": "#1B365D",
    "teal": "#0D7C7B",
    "amber": "#D97706",
    "coral": "#C2410C",
    "slate": "#475569",
    "light": "#E2E8F0",
}

DEFAULT_ROC_TITLE = "AfroVoice-Cog: Stratified 5-Fold ROC Comparison\n(Synthetic Prosody Benchmark, N = 120)"


def plot_roc_comparison(
    results: list[CVResult],
    out_path: Path,
    title: str | None = None,
) -> Path:
    """Save stratified 5-fold ROC curve comparison across classifiers."""
    if not results:
        raise ValueError("Cannot plot ROC comparison with empty results.")

    fig, ax = plt.subplots(figsize=(6.4, 4.8), dpi=200)
    try:
        colors = [PALETTE["navy"], PALETTE["teal"], PALETTE["amber"]]
        for idx, res in enumerate(results):
            col = colors[idx % len(colors)]
            ax.plot(res.fpr, res.tpr, lw=2.3, color=col, label=f"{res.name} (AUC = {res.auc:.3f}, F1 = {res.f1:.2f})")
        ax.plot([0, 1], [0, 1], "--", lw=1.2, color=PALETTE["slate"], alpha=0.65, label="Chance (AUC = 0.500)")
        ax.set_xlabel("False Positive Rate (1 − Specificity)", fontsize=10)
        ax.set_ylabel("True Positive Rate (Sensitivity)", fontsize=10)
        ax.set_title(title if title is not None else DEFAULT_ROC_TITLE, fontsize=11, fontweight="bold")
        ax.legend(loc="lower right", frameon=True, fontsize=8.5)
        ax.grid(alpha=0.25)
        fig.tight_layout()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(out_path, bbox_inches="tight")
    finally:
        plt.close(fig)
    return out_path


def plot_feature_importance(imp_df: pd.DataFrame, out_path: Path, top_k: int = 12) -> Path:
    """Save horizontal bar chart of top permutation feature importances."""
    if imp_df.empty:
        raise ValueError("Cannot plot feature importance from an empty DataFrame.")
    if not {"feature", "importance"}.issubset(imp_df.columns):
        raise ValueError("imp_df must contain 'feature' and 'importance' columns.")
    if isinstance(top_k, bool) or not isinstance(top_k, (int, np.integer)) or int(top_k) < 1:
        raise ValueError(f"top_k must be an integer >= 1, got {top_k!r}.")

    top = imp_df.head(int(top_k)).iloc[::-1]
    fig, ax = plt.subplots(figsize=(6.8, 4.8), dpi=200)
    try:
        bars = ax.barh(top["feature"], top["importance"], color=PALETTE["teal"], edgecolor="none", height=0.68)
        ax.axvline(0.0, color=PALETTE["slate"], lw=0.8)
        for bar, val in zip(bars, top["importance"]):
            ax.text(max(val, 0.0) + 0.002, bar.get_y() + bar.get_height() / 2, f"{val:.3f}", va="center", fontsize=8)
        ax.set_xlabel("Mean Decrease in ROC-AUC (Permutation Importance)", fontsize=10)
        ax.set_title("Top Language-Independent Acoustic Biomarkers", fontsize=11, fontweight="bold")
        ax.grid(axis="x", alpha=0.25)
        fig.tight_layout()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(out_path, bbox_inches="tight")
    finally:
        plt.close(fig)
    return out_path


def plot_snr_robustness(snr_df: pd.DataFrame, out_path: Path) -> Path:
    """Save SNR noise robustness comparison: raw noisy vs. AfroVoice-Cog denoised."""
    if snr_df.empty:
        raise ValueError("Cannot plot SNR robustness from an empty DataFrame.")
    if not {"pipeline", "snr_db", "roc_auc"}.issubset(snr_df.columns):
        raise ValueError("snr_df must contain 'pipeline', 'snr_db', and 'roc_auc' columns.")

    fig, ax = plt.subplots(figsize=(6.4, 4.4), dpi=200)
    try:
        for label, color, marker in (
            ("Raw Noisy", PALETTE["coral"], "o"),
            ("AfroVoice-Cog Denoised", PALETTE["navy"], "s"),
        ):
            sub = snr_df[snr_df["pipeline"] == label].sort_values("snr_db")
            ax.plot(sub["snr_db"], sub["roc_auc"], marker=marker, lw=2.3, ms=7, color=color, label=label)
            for _, r in sub.iterrows():
                ax.annotate(f"{r['roc_auc']:.2f}", (r["snr_db"], r["roc_auc"]), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=8)
        ax.set_ylim(0.45, 1.05)
        ax.set_xticks(sorted(snr_df["snr_db"].unique()))
        ax.set_xlabel("Clinic Ambient Noise Level — SNR (dB)", fontsize=10)
        ax.set_ylabel("ROC-AUC (Cross-Validated)", fontsize=10)
        ax.set_title("Smartphone Noise Robustness: Before vs. After Spectral Gating", fontsize=11, fontweight="bold")
        ax.legend(frameon=True, fontsize=9)
        ax.grid(alpha=0.25)
        fig.tight_layout()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(out_path, bbox_inches="tight")
    finally:
        plt.close(fig)
    return out_path


def plot_waveform_vad(signal: np.ndarray, sr: int, title: str, out_path: Path, cfg: AudioConfig = AudioConfig()) -> Path:
    """Save sample waveform overlaid with detected voiced vs. pause segments."""
    if isinstance(sr, bool) or not isinstance(sr, (int, np.integer)) or int(sr) <= 0:
        raise ValueError(f"sr must be a positive integer, got {sr!r}.")
    sig = np.asarray(signal, dtype=np.float64)
    if sig.ndim != 1 or sig.size == 0 or not np.isfinite(sig).all():
        raise ValueError("Cannot plot waveform VAD for empty, non-1D, or non-finite signal.")

    sr_int = int(sr)
    t = np.arange(sig.size) / sr_int
    segments = detect_voice_activity(sig, sr_int, cfg=cfg)
    fig, ax = plt.subplots(figsize=(7.6, 3.0), dpi=200)
    try:
        for s, e, is_v in segments:
            ax.axvspan(s, e, color=PALETTE["teal"] if is_v else PALETTE["amber"], alpha=0.18 if is_v else 0.14, lw=0)
        ax.plot(t, sig, lw=0.45, color=PALETTE["navy"])
        ax.set_xlim(0, t[-1] if t.size else 1.0)
        ax.set_xlabel("Time (seconds)", fontsize=9.5)
        ax.set_ylabel("Normalized Amp.", fontsize=9.5)
        ax.set_title(f"{title}  (Teal = Voiced Speech · Amber = Pause)", fontsize=10.5, fontweight="bold")
        ax.grid(alpha=0.2)
        fig.tight_layout()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(out_path, bbox_inches="tight")
    finally:
        plt.close(fig)
    return out_path
