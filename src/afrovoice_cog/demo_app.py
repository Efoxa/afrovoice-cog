"""Self-contained offline HTML dashboard implementing the Figma Make Acoustic Biomarker Dashboard UI."""

from __future__ import annotations

import base64
import html as html_lib
import json
from pathlib import Path

from .evaluate import CVResult

# Exact 2,410-byte favicon.png exported from the Figma Make project (QGTk66Au5M60DEPiYe1Qbj)
_FIGMA_FAVICON_B64 = (
    "iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAYAAADimHc4AAAACXBIWXMAAAAAAAAAAQCEeRdzAAAJHElEQVR4nO1dSUwUXRCeA3rD"
    "A+Q/MIBywYP7HpeD+4KCoheXqzsIqIlb1LgnelGJiYIg0T/x8qtxBX6XaKImatziCkiM+56YsKhRGN/fX8eZ8A/1erpnurume7qS"
    "SiYz7/VU1df9Xr2qeq99Pg3q0qVL99TU1KKsrKx/s7Oz63v16tXap08f4bGcYSPYCjZTbLdMsWGmlo1lhk/3+/3lvXv3budWyAUc"
    "yMzM/Kdr165ZuozfrVu3fAXFljgQ3FWs2LQ5OTl5uqbxlUemBIhxC+tiDig2Lpbe+Z7x7QGh05OgjPkZ3rBjH2M4SkpK8ocASE9P"
    "r+IWKtFYsXlF8O7v7nk79jNsjpEHE28xtzCJyikpKYU+ZcFQyy1IonKPHj2qfT179mzkFiRRGStmn+f98DFs7+MWwij37dtXrFq1"
    "Sty/f198//5dZXzGd/iNWz6j7CgARo0aJe7cuSNkhN/QhltOVwIwYsQI0dDQIDV+kNBm+PDh7PK6DoDq6uqIxg/SlStXHDMcOQKAl"
    "StX6jZ+kNCHW25XADBgwADx5s0bwwC8fftW7cstv+MBWLt2rdTIz549U1lG6Mstv+MBWLt0EWnc169fi8GDB4tBgwaJV69ekW0e"
    "P37MLr+jAZgyZYr07t6wYUOoHT7LKDc3l10PxwKwZ88e0qiYE/r37x9qh8+yeWLv3r3sejgWgKdPn5JG3b9/f6e2Bw4cINviGtx6"
    "OBKAyZMnS4eVmTNndmqP72SUk5PDro/jANi8eTNpzJcvX0r7PH/+nOyzbds2dn0cB8CpU6dIYx46dEjap6KiguxTU1PDro/jAJC5"
    "lgUFBdI+CxcuJPt8+vSJXR9HATBmzBjSkIFAQIwcOVLab+jQoeLXr1+d+uE7bp0cBUBRUREJQGNjY8S+VNDu/Pnz7Do5CgD47hQd"
    "P348Yl+Era9duxbqc/v2bTF27Fh2nRwFwJkzZ0gAdu7cqfsaMDpcWW5dHAkAYjgULVq0iF021wOAREpLSwsJwIQJE9jlcz0A48aN"
    "I43/7ds3x2S5HA3A3LlzSQDq6+vZZUsIAEpKSkgArl69yi5bQgCwfft2EoATJ06Q7ZF2LCsrUxM0TU1N4v3792pM6MmTJ+LGjRvi"
    "8uXL4uTJk2obXBtrDDxlGOq4dY1LAMrLy0kAYECq/cGDB8n2egiTPTJup0+fVnMPAGf06NHuAWDSpEliy5Yt4ty5c+LDhw+ivb1d"
    "XLp0SfPuw91K0datW8n2Hz9+jBoAGSHiimDgpk2bLF9LmA4A0oi7d++W+vIgVLDJ+qOmh6Li4mKy/efPn00HIJygC3SCbnEJAMbh"
    "NWvWiIcPH+pWSnZn3bp1i2w/f/58sv3hw4fNsrMugo6rV682reQlZgCWL18eVd2OLD4jq4LAxEm1R2XE0aNHpYs3qwiTPnRnAwD1"
    "l4gyRkNaLqUsqzVjxgxNefr166eGqjHv5Ofni3nz5okFCxaoFXLwfjCJY1xHoA5RVVRVm0GwQSy1qFEBgApkPYWy4dTW1ibOnj2r"
    "KbBsUjU7DIFVNcBavHix2LVrl+rmApjfv38b1guLRK08hakAQPC7d+/qFg4eBdKIS5YsEcOGDYt4/ebmZvI6CDObCYDWzVVYWKjK"
    "DNn1EsLe0YRKDAOACSgSoS4Tj/ysWbMMC4S+4fT161e2OBB0gC6UXOGETSKWA/DgwQOpAJiMN27cGJOHQCXWtRLxdjF0QgWelsOB"
    "nTqWA/Djxw/yz1EkC48kVkUHDhyoGhz+PRif8R03AEGGjpgrKMLEzgoACmW5DdQRyMrKSrUiAmwWkNBRVpGNkLnlAGgNQZi01q9f"
    "/7+6TS6uqqrqJB/iRtFeDzpBN62J2ZYhSM8kjHES9ZvwxzmMjwkbE3c4vXv3zvC1oAN00bPYhG0sB8CoG4qFFSZWuKF2bZ7D/1CE"
    "1XKkvkOGDFHDHnhaZItCimATW9xQMHxlrZ0pMkJhFSawY8eOqYsfJNknTpxoOgCytKZWhRzWGVgk/vz507BesEW022OjDkVA4IsX"
    "LxoWlqLW1lZVCYQosCJFqTnC2MiOIZwwe/ZsdaMFDIsVZ6Q7LS8vj/yfFy9eSPtcv349Ktlhg1gWiTEH4xBr0bNIMZMwlCAAJ3N7"
    "58yZQ/aTbVmSPTFaBJ2he6wLRFPC0XDv1q1bp6YB7aQjR46Q8mAMpwihbqo99g/oJegIXeMmHB3O06ZNE6WlpdLdLWbSly9fSBmQ"
    "vKEIyR6Z3FqORV1dnaoTdDPbXpamJHFnYXMEJjcrhinZpIr0JUVId8pkxTCEeQARW1y3trZW7NixQ0ydOtUy+1gOQDgjCYO7E8W3"
    "AAWPcyxxeUzW1P8geEYREv526ht3AFCMSQx3HxIoAAd3HXxwVCqgpOTmzZsqUFiBYsjBBIxs1L59+6QrbnhSFCExw61v3AFgBXcs"
    "T+9IssS+B4DJjAwVRXjKuGVzPQAY0hCVpChequFcDQBCGxTFa3W16wBAkp0ilLtwy+ZIAOCHGxk6EOSjCF4Vty6OAmD8+PHi3r17"
    "IQPCs9ETzsZGPori9dCOuAUApeXhhMVbpH6yfC0qn7l1cgwAmCwREggnbLjWqi1CqBo5B4rsLjt3NABglLNTpLVTElk3irBy5tbH"
    "cQDIjqlEpYOsj+ywDuw75tbHcQDIIprRHFeDo2+49XEcAEYPbEL1goy8A5uiZFmGjQpDe0eWWcDeoX3MrHVsJarUgu3wWUZWZ7Rc"
    "DQBY6+BW1GmCZeWC3sGtJjA2/8nIO7rYBo728G708Q7vNolXrFhhGAD04ZbbNQCAjezIvHDhAru8rgMA9Zd6CoK9V5hYyKhA1qpg"
    "w2/eS3wsZoSqsRECu1GwXQqFXUjcOPY1Vt6L3PhYsX2TLzs7u4FbkERlxfZ13ss8GVl9mWdqauoybkESlVNSUpbihc6Z3gud7WfF"
    "5m3qC53/vNK8klugRGO/318Weqe8gkQ6XjTPLVSiMLyfpKSkNF9HSk5OzvGGIls4oNg6z0fRn/fLB+JASLdyQLFxEWn8Dk/CdG84"
    "Mp8x7Ci2zdU0fpCU8emvtLS0UszU3IK7gAMZGRl/dxrz9RDcJMVXLVQWDDVYtXlhi8gMG8FWWGQptisIuZoS+g9zjcml02oFWgAA"
    "AABJRU5ErkJggg=="
)

_FEATURE_DOMAINS: dict[str, str] = {
    "duration_s": "Prosodic & Timing",
    "phonation_ratio": "Prosodic & Timing",
    "pause_to_speech_ratio": "Prosodic & Timing",
    "pause_count_per_min": "Prosodic & Timing",
    "pause_mean_s": "Prosodic & Timing",
    "pause_sd_s": "Prosodic & Timing",
    "pause_max_s": "Prosodic & Timing",
    "voiced_seg_mean_s": "Prosodic & Timing",
    "syllable_nucleus_rate": "Prosodic & Timing",
    "speaking_rate": "Prosodic & Timing",
    "f0_st_mean": "Pitch F0",
    "f0_st_sd": "Pitch F0",
    "f0_st_iqr": "Pitch F0",
    "f0_st_slope": "Pitch F0",
    "jitter_local": "Perturbation & Quality",
    "shimmer_local": "Perturbation & Quality",
    "hnr_db": "Perturbation & Quality",
    "spectral_flux_mean": "Spectral & Formants",
    "hammarberg_index_db": "Spectral & Formants",
    "alpha_ratio_db": "Spectral & Formants",
    "formant_f1_hz": "Spectral & Formants",
    "formant_f2_hz": "Spectral & Formants",
    "formant_f3_hz": "Spectral & Formants",
    "formant_f1_bw_hz": "Spectral & Formants",
    "formant_f2_bw_hz": "Spectral & Formants",
    "formant_f3_bw_hz": "Spectral & Formants",
    "mfcc1_mean": "MFCC",
    "mfcc1_sd": "MFCC",
    "mfcc2_mean": "MFCC",
    "mfcc2_sd": "MFCC",
    "mfcc3_mean": "MFCC",
    "mfcc3_sd": "MFCC",
    "mfcc4_mean": "MFCC",
    "mfcc4_sd": "MFCC",
    "mfcc5_mean": "MFCC",
    "mfcc5_sd": "MFCC",
}


def _img_to_data_uri(path: Path) -> str:
    if not path.is_file():
        return ""
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def _safe_json_dumps(data: object) -> str:
    """Serialize JSON safely for inline <script> blocks (escape HTML breakout chars)."""
    raw = json.dumps(data, ensure_ascii=False)
    return (
        raw.replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def _render_figure_card(
    fig_id: str,
    title: str,
    caption: str,
    data_uri: str,
    alt_text: str,
) -> str:
    safe_id = html_lib.escape(fig_id, quote=True)
    safe_title = html_lib.escape(title)
    safe_caption = html_lib.escape(caption)
    safe_alt = html_lib.escape(alt_text, quote=True)
    if data_uri:
        media_html = (
            f'<button type="button" class="fig-trigger" data-fig-id="{safe_id}" '
            f'aria-label="Inspect full-size figure: {safe_title}">'
            f'<span class="fig-frame">'
            f'<img class="chart" src="{data_uri}" alt="{safe_alt}" />'
            f"</span>"
            f'<span class="fig-action">Inspect full size &amp; download PNG</span>'
            f"</button>"
        )
    else:
        media_html = (
            '<div class="fig-placeholder" role="img" '
            f'aria-label="Missing figure placeholder for {safe_title}">'
            '<svg viewBox="0 0 320 160" width="320" height="160" aria-hidden="true">'
            '<rect x="4" y="4" width="312" height="152" rx="8" fill="none" '
            'stroke="currentColor" stroke-width="2" stroke-dasharray="6 4" opacity="0.45"/>'
            '<path d="M96 112 L138 70 L174 102 L202 80 L234 112" fill="none" '
            'stroke="currentColor" stroke-width="2.5" opacity="0.55"/>'
            '<circle cx="122" cy="52" r="10" fill="currentColor" opacity="0.45"/>'
            "</svg>"
            '<p class="fig-placeholder-text">Diagnostic PNG unavailable for this build.</p>'
            "</div>"
        )
    return (
        f'<article class="av-card fig-card">'
        f'<h3 class="fig-title">{safe_title}</h3>'
        f"{media_html}"
        f'<p class="fig-caption">{safe_caption}</p>'
        f"</article>"
    )


def build_offline_html_demo(
    out_path: Path,
    results: list[CVResult],
    snr_rows: list[dict],
    roc_png: Path,
    imp_png: Path,
    snr_png: Path,
    vad_png: Path,
    *,
    imp_rows: list[dict] | None = None,
    metadata: dict | None = None,
    feat_rows: list[dict] | None = None,
    waveform_payload: dict | None = None,
) -> Path:
    """Write a standalone, zero-server offline HTML dashboard implementing the Figma Make UI."""
    out_path = Path(out_path)

    metrics_payload = [
        {
            "name": str(r.name),
            "auc": round(float(r.auc), 4),
            "acc": round(float(r.accuracy), 4),
            "sens": round(float(r.sensitivity), 4),
            "spec": round(float(r.specificity), 4),
            "f1": round(float(r.f1), 4),
            "fpr": [round(float(x), 4) for x in r.fpr],
            "tpr": [round(float(x), 4) for x in r.tpr],
            "y_true": [int(x) for x in r.y_true],
            "y_prob": [round(float(x), 4) for x in r.y_prob],
        }
        for r in results
    ]

    snr_payload = [
        {
            "snr_db": float(row.get("snr_db", 0.0)),
            "denoised": bool(row.get("denoised", False)),
            "pipeline": str(
                row.get(
                    "pipeline",
                    "AfroVoice-Cog Denoised" if row.get("denoised") else "Raw Noisy",
                )
            ),
            "roc_auc": float(row.get("roc_auc", 0.0)),
            "f1": float(row.get("f1", 0.0)),
        }
        for row in (snr_rows or [])
    ]

    imp_payload = [
        {
            "feature": str(row.get("feature", "")),
            "importance": float(row.get("importance", 0.0)),
            "domain": _FEATURE_DOMAINS.get(str(row.get("feature", "")), "Other"),
        }
        for row in (imp_rows or [])
    ]

    meta_payload: dict[str, object] = {
        "dataset": "Synthetic prosody cohort (N=120)",
        "n_subjects": 120,
        "n_features": 36,
        "version": "0.1.0",
        "is_synthetic": True,
    }
    if metadata:
        for k, v in metadata.items():
            meta_payload[str(k)] = v

    roc_uri = _img_to_data_uri(Path(roc_png))
    imp_uri = _img_to_data_uri(Path(imp_png))
    snr_uri = _img_to_data_uri(Path(snr_png))
    vad_uri = _img_to_data_uri(Path(vad_png))

    figures_payload = [
        {
            "id": "roc",
            "title": "Stratified 5-Fold ROC Comparison",
            "caption": "Out-of-fold ROC curves across SVM (RBF), SVM (Linear), and XGBoost/GradientBoosting.",
            "src": roc_uri,
            "alt": "ROC comparison curve across evaluated classifiers",
        },
        {
            "id": "imp",
            "title": "Permutation Feature Importance (36 Biomarkers)",
            "caption": "5-fold averaged permutation AUC drop; 0.000 on separable synthetic cohort due to feature redundancy.",
            "src": imp_uri,
            "alt": "Permutation feature importance bar chart",
        },
        {
            "id": "snr",
            "title": "Smartphone Clinic-Hum SNR Robustness",
            "caption": "Clean-trained SVM (RBF) drops from ~0.63 AUC at 20 dB to 0.50 AUC at 10 dB and 5 dB SNR.",
            "src": snr_uri,
            "alt": "SNR robustness curve comparing Raw Noisy vs AfroVoice-Cog Denoised",
        },
        {
            "id": "vad",
            "title": "Waveform & Energy/ZCR Voice Activity Detection",
            "caption": "Sample denoised speech waveform highlighting detected voiced speech segments and inter-word pauses.",
            "src": vad_uri,
            "alt": "Waveform and Voice Activity Detection plot",
        },
    ]

    figures_grid_html = "\n".join(
        _render_figure_card(
            fig["id"],
            fig["title"],
            fig["caption"],
            fig["src"],
            fig["alt"],
        )
        for fig in figures_payload
    )

    clean_feat_rows: list[dict] = []
    for row in (feat_rows or []):
        item: dict[str, object] = {
            "participant_id": str(row.get("participant_id", "")),
            "label": int(row.get("label", 0)),
            "language": str(row.get("language", "en-NG")),
            "idea_score": int(row.get("idea_score", -1)),
        }
        for fname in _FEATURE_DOMAINS:
            val = row.get(fname)
            if val is not None:
                try:
                    fval = float(val)
                    item[fname] = round(fval, 4) if fval == fval else 0.0
                except (TypeError, ValueError):
                    item[fname] = 0.0
        clean_feat_rows.append(item)

    data_bundle = {
        "models": metrics_payload,
        "snrRows": snr_payload,
        "impRows": imp_payload,
        "metadata": meta_payload,
        "figures": figures_payload,
        "featureNames": list(_FEATURE_DOMAINS.keys()),
        "featRows": clean_feat_rows,
        "waveform": waveform_payload or None,
    }
    embedded_json = _safe_json_dumps(data_bundle)

    html = f"""<!doctype html>
<html lang="en" data-theme="light">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>AfroVoice-Cog — Cross-Cultural Acoustic Biomarker Hub</title>
<link rel="icon" type="image/png" href="data:image/png;base64,{_FIGMA_FAVICON_B64}" />
<style>
  :root {{
    color-scheme: light dark;
    --font-sans: 'Inter', ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    --font-mono: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    --bg: #f8fafc;
    --surface: #ffffff;
    --surface-subtle: #f8fafc;
    --surface-table-head: #f7f9fc;
    --surface-plot: #f6fbfb;
    --border-plot: #e3edee;
    --grid-plot: #dfebed;
    --mid-plot: #cddfe1;
    --line: #e2e8f0;
    --line-hover: #94a3b8;
    --text: #0f172a;
    --text-strong: #020617;
    --text-body: #334155;
    --text-muted: #475569;
    --brand: #087d73;
    --brand-cta: #08776e;
    --brand-cta-hover: #134e4a;
    --brand-active-bg: #e7f5f2;
    --brand-active-text: #086b63;
    --brand-chip-bg: #eaf6f4;
    --brand-info-bg: #eef8f7;
    --brand-text: #115e59;
    --brand-dot: #0f766e;
    --bar-auc: #0f8179;
    --bar-f1: #a6d6d0;
    --bar-track: #f1f5f6;
    --amber-bg: #fffbeb;
    --amber-pill: #fef3c7;
    --amber-text: #78350f;
    --teal-pill-bg: #f0fdfa;
    --teal-pill-text: #134e4a;
    --slate-pill-bg: #f1f5f9;
    --slate-pill-text: #334155;
    --pause-bg: rgba(251, 229, 187, 0.45);
    --pause-border: rgba(180, 83, 9, 0.5);
    --danger-bg: #fef2f2;
    --danger-text: #991b1b;
    --ok-bg: #dcfce7;
    --ok-text: #14532d;
  }}

  @media (prefers-color-scheme: dark) {{
    :root[data-theme="auto"] {{
      --bg: #0b1120;
      --surface: #111827;
      --surface-subtle: #1e293b;
      --surface-table-head: #172033;
      --surface-plot: #0d1f22;
      --border-plot: #1e3a3d;
      --grid-plot: #193236;
      --mid-plot: #23474c;
      --line: #283548;
      --line-hover: #475569;
      --text: #f1f5f9;
      --text-strong: #ffffff;
      --text-body: #cbd5e1;
      --text-muted: #94a3b8;
      --brand: #0d9488;
      --brand-cta: #0d9488;
      --brand-cta-hover: #0f766e;
      --brand-active-bg: rgba(20, 184, 166, 0.16);
      --brand-active-text: #5eead4;
      --brand-chip-bg: rgba(20, 184, 166, 0.16);
      --brand-info-bg: rgba(20, 184, 166, 0.14);
      --brand-text: #5eead4;
      --brand-dot: #2dd4bf;
      --bar-auc: #14b8a6;
      --bar-f1: #2dd4bf66;
      --bar-track: #1e293b;
      --amber-bg: rgba(245, 158, 11, 0.16);
      --amber-pill: rgba(245, 158, 11, 0.2);
      --amber-text: #fde68a;
      --teal-pill-bg: rgba(20, 184, 166, 0.18);
      --teal-pill-text: #99f6e4;
      --slate-pill-bg: #1e293b;
      --slate-pill-text: #cbd5e1;
      --pause-bg: rgba(245, 158, 11, 0.22);
      --pause-border: rgba(251, 191, 36, 0.55);
      --danger-bg: rgba(239, 68, 68, 0.18);
      --danger-text: #fca5a5;
      --ok-bg: rgba(34, 197, 94, 0.18);
      --ok-text: #86efac;
    }}
  }}

  :root[data-theme="dark"] {{
    --bg: #0b1120;
    --surface: #111827;
    --surface-subtle: #1e293b;
    --surface-table-head: #172033;
    --surface-plot: #0d1f22;
    --border-plot: #1e3a3d;
    --grid-plot: #193236;
    --mid-plot: #23474c;
    --line: #283548;
    --line-hover: #475569;
    --text: #f1f5f9;
    --text-strong: #ffffff;
    --text-body: #cbd5e1;
    --text-muted: #94a3b8;
    --brand: #0d9488;
    --brand-cta: #0d9488;
    --brand-cta-hover: #0f766e;
    --brand-active-bg: rgba(20, 184, 166, 0.16);
    --brand-active-text: #5eead4;
    --brand-chip-bg: rgba(20, 184, 166, 0.16);
    --brand-info-bg: rgba(20, 184, 166, 0.14);
    --brand-text: #5eead4;
    --brand-dot: #2dd4bf;
    --bar-auc: #14b8a6;
    --bar-f1: #2dd4bf66;
    --bar-track: #1e293b;
    --amber-bg: rgba(245, 158, 11, 0.16);
    --amber-pill: rgba(245, 158, 11, 0.2);
    --amber-text: #fde68a;
    --teal-pill-bg: rgba(20, 184, 166, 0.18);
    --teal-pill-text: #99f6e4;
    --slate-pill-bg: #1e293b;
    --slate-pill-text: #cbd5e1;
    --pause-bg: rgba(245, 158, 11, 0.22);
    --pause-border: rgba(251, 191, 36, 0.55);
    --danger-bg: rgba(239, 68, 68, 0.18);
    --danger-text: #fca5a5;
    --ok-bg: rgba(34, 197, 94, 0.18);
    --ok-text: #86efac;
  }}

  *, *::before, *::after {{ box-sizing: border-box; }}
  html {{
    -webkit-font-smoothing: antialiased;
    -moz-osx-font-smoothing: grayscale;
  }}
  body {{
    margin: 0;
    font-family: var(--font-sans);
    background: var(--bg);
    color: var(--text);
    line-height: 1.5;
  }}
  :where(a, button, input, select, textarea, summary, [role='button'], [role='tab']):focus-visible {{
    outline: 2px solid var(--brand-cta);
    outline-offset: 2px;
  }}
  button, select, input {{
    font-family: inherit;
  }}
  .font-mono {{ font-family: var(--font-mono); font-variant-numeric: tabular-nums; }}
  .skip-link {{
    position: absolute; left: -9999px; top: 8px; z-index: 100;
    background: var(--surface); color: var(--text); padding: 10px 14px;
    border-radius: 8px; border: 2px solid var(--brand-cta); font-weight: 600;
  }}
  .skip-link:focus {{ left: 12px; }}

  /* App Shell */
  .app-shell {{ min-height: 100vh; display: block; background: var(--bg); color: var(--text); }}
  aside.sidebar {{
    display: flex; flex-direction: column; flex-shrink: 0;
    background: var(--surface); border-bottom: 1px solid var(--line);
  }}
  .brand-row {{
    display: flex; align-items: center; gap: 10px; height: 69px;
    padding: 0 20px; border-bottom: 1px solid var(--line);
  }}
  .brand-logo-btn {{
    width: 44px; height: 44px; border-radius: 8px; border: none;
    background: var(--brand); color: #ffffff; cursor: pointer;
    display: grid; place-items: center; flex-shrink: 0;
    transition: background-color 0.15s ease;
  }}
  .brand-logo-btn:hover {{ background: #115e59; }}
  .brand-name {{ margin: 0; font-size: 17px; font-weight: 700; letter-spacing: -0.045em; line-height: 1.2; color: var(--text); }}
  .brand-sub {{ margin: 2px 0 0; font-size: 12px; font-weight: 500; color: var(--text-muted); }}

  nav.sidebar-nav {{
    display: flex; flex-wrap: wrap; gap: 4px; padding: 12px;
  }}
  .eyebrow-label {{
    font-size: 14px; font-weight: 600; letter-spacing: 0.12em; text-transform: uppercase;
    color: var(--text-muted); margin: 0;
  }}
  .sidebar-eyebrow {{ display: none; padding: 0 10px 12px; }}
  .nav-tablist {{ display: flex; flex-wrap: wrap; gap: 4px; width: 100%; }}
  .nav-tab {{
    display: flex; align-items: center; gap: 12px; min-height: 44px;
    padding: 0 10px; border-radius: 8px; border: none; background: transparent;
    color: var(--text-muted); font-size: 14px; font-weight: 500;
    cursor: pointer; text-align: left; transition: background-color 0.15s ease, color 0.15s ease;
  }}
  .nav-tab:hover {{ background: var(--surface-subtle); color: var(--text); }}
  .nav-tab[aria-selected="true"] {{
    background: var(--brand-active-bg);
    color: var(--brand-active-text);
    font-weight: 600;
  }}
  .nav-active-dot {{
    margin-left: auto; width: 6px; height: 6px; border-radius: 999px;
    background: var(--brand-dot); display: none;
  }}
  .sidebar-footer {{
    margin-top: auto; border-top: 1px solid var(--line); padding: 16px; display: none;
  }}
  .cohort-status-card {{
    display: flex; align-items: flex-start; gap: 8px;
    padding: 10px; border-radius: 8px; border: 1px solid var(--line);
    background: var(--surface-subtle);
  }}
  .cohort-dot {{ width: 8px; height: 8px; border-radius: 999px; background: #0d9488; margin-top: 5px; flex-shrink: 0; }}

  /* Collapsed Sidebar Modifiers */
  aside.sidebar.is-collapsed .brand-row {{ justify-content: center; padding: 0 8px; }}
  aside.sidebar.is-collapsed .brand-text-wrap,
  aside.sidebar.is-collapsed .sidebar-eyebrow,
  aside.sidebar.is-collapsed .nav-label,
  aside.sidebar.is-collapsed .nav-active-dot,
  aside.sidebar.is-collapsed .cohort-status-text {{ display: none !important; }}
  aside.sidebar.is-collapsed .nav-tab {{ justify-content: center; padding: 0 12px; }}
  aside.sidebar.is-collapsed .sidebar-footer {{ padding: 12px; }}
  aside.sidebar.is-collapsed .cohort-status-card {{ justify-content: center; padding: 10px; }}

  .content-col {{ min-width: 0; flex: 1; display: flex; flex-direction: column; }}

  /* Top Header */
  header.topbar {{
    min-height: 69px; background: var(--surface); border-bottom: 1px solid var(--line);
    padding: 8px 16px; display: flex; flex-wrap: wrap; align-items: center;
    justify-content: space-between; gap: 8px 16px;
  }}
  .topbar-left {{ display: flex; align-items: center; gap: 8px; min-width: 0; font-size: 14px; font-weight: 500; }}
  .icon-btn {{
    width: 44px; height: 44px; border-radius: 6px; border: none;
    background: transparent; color: var(--text-muted); cursor: pointer;
    display: grid; place-items: center; transition: background-color 0.15s ease, color 0.15s ease;
  }}
  .icon-btn:hover {{ background: var(--surface-subtle); color: var(--text); }}
  .crumb-muted {{ color: var(--text-muted); display: none; }}
  .crumb-sep {{ color: var(--text-muted); display: none; align-items: center; }}

  .topbar-right {{ display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }}
  .search-box {{
    display: flex; align-items: center; gap: 8px; height: 44px; width: 190px;
    padding: 0 12px; border-radius: 8px; border: 1px solid var(--line);
    background: var(--surface-subtle); color: var(--text-muted);
  }}
  .search-box:focus-within {{ border-color: var(--brand-dot); }}
  .search-box input {{
    min-width: 0; flex: 1; border: none; background: transparent;
    color: var(--text); font-size: 14px; outline: none;
  }}
  .search-box input::placeholder {{ color: var(--text-muted); }}
  .kbd-hint {{
    display: none; padding: 2px 6px; border-radius: 4px; border: 1px solid var(--line);
    background: var(--surface); font-family: var(--font-mono); font-size: 12px; color: var(--text-muted);
  }}
  .btn-cta {{
    display: inline-flex; align-items: center; justify-content: center; gap: 8px;
    min-height: 44px; padding: 0 14px; border-radius: 8px; border: none;
    background: var(--brand-cta); color: #ffffff; font-size: 14px; font-weight: 600;
    white-space: nowrap; cursor: pointer; transition: background-color 0.15s ease;
  }}
  .btn-cta:hover:not(:disabled) {{ background: var(--brand-cta-hover); }}
  .btn-cta:disabled {{ opacity: 0.6; cursor: wait; }}
  .btn-ghost {{
    display: inline-flex; align-items: center; justify-content: center; gap: 6px;
    min-height: 44px; padding: 0 12px; border-radius: 8px; border: 1px solid var(--line);
    background: var(--surface); color: var(--text-body); font-size: 13px; font-weight: 500;
    cursor: pointer; transition: border-color 0.15s ease, background-color 0.15s ease;
  }}
  .btn-ghost:hover:not(:disabled) {{ background: var(--surface-subtle); border-color: var(--line-hover); }}

  /* Main Container */
  main.workspace-main {{
    width: 100%; max-width: 1600px; margin: 0 auto;
    padding: 24px 16px 32px;
  }}
  .toast-bar {{
    margin-bottom: 16px; display: flex; align-items: center; justify-content: space-between;
    gap: 8px; border-radius: 8px; border: 1px solid var(--line); background: var(--surface);
    padding-left: 14px; font-size: 14px; color: var(--text-body);
  }}
  .toast-bar[hidden] {{ display: none; }}
  .toast-bar.is-error {{ background: var(--danger-bg); color: var(--danger-text); border-color: var(--danger-text); }}

  .page-head {{
    margin-bottom: 20px; display: flex; flex-wrap: wrap; align-items: flex-end;
    justify-content: space-between; gap: 12px 20px;
  }}
  .page-eyebrow {{
    display: flex; align-items: center; gap: 8px;
    font-size: 14px; font-weight: 600; letter-spacing: 0.12em; text-transform: uppercase;
    color: var(--brand-text); margin: 0;
  }}
  .page-eyebrow-line {{ width: 16px; height: 1px; background: var(--brand-dot); display: inline-block; }}
  .page-title {{
    margin: 8px 0 0; font-size: 26px; line-height: 1.15; font-weight: 700;
    letter-spacing: -0.04em; color: var(--text);
  }}
  .page-subtitle {{ margin: 8px 0 0; font-size: 14px; color: var(--text-muted); }}

  .cohort-select-wrap {{ position: relative; display: inline-block; }}
  .cohort-select-lead {{
    pointer-events: none; position: absolute; inset: 0 auto 0 12px;
    display: flex; align-items: center; color: var(--brand-text);
  }}
  .cohort-select-trail {{
    pointer-events: none; position: absolute; inset: 0 12px 0 auto;
    display: flex; align-items: center; color: var(--text-muted);
  }}
  select.cohort-select {{
    height: 44px; width: 193px; -webkit-appearance: none; -moz-appearance: none; appearance: none; border-radius: 8px;
    border: 1px solid var(--line); background: var(--surface); background-image: none;
    padding: 0 36px; font-size: 14px; font-weight: 500; color: var(--text);
    cursor: pointer;
  }}
  select.cohort-select:hover {{ border-color: var(--line-hover); }}

  /* Cards & KPI Grid */
  .av-card {{
    background: var(--surface); border: 1px solid var(--line);
    border-radius: 12px; min-width: 0;
  }}
  .kpi-grid {{
    display: grid; grid-template-columns: 1fr; gap: 12px; margin-bottom: 20px;
  }}
  .kpi-card {{ padding: 14px 16px; }}
  .kpi-top {{ display: flex; align-items: center; gap: 10px; }}
  .kpi-icon {{
    width: 32px; height: 32px; border-radius: 6px; background: var(--brand-chip-bg);
    color: var(--brand-text); display: grid; place-items: center; flex-shrink: 0;
  }}
  .kpi-label {{ margin: 0; font-size: 14px; font-weight: 500; color: var(--text-body); }}
  .kpi-value {{
    margin: 8px 0 0; font-family: var(--font-mono); font-size: 22px;
    line-height: 1.2; font-weight: 600; letter-spacing: -0.065em; color: var(--text-strong);
  }}
  .kpi-sub {{ margin: 4px 0 0; font-size: 14px; color: var(--text-muted); }}

  /* Overview Hero Grid (Visualizer + Comparison) */
  .overview-hero {{
    display: grid; grid-template-columns: 1fr; gap: 16px; margin-bottom: 20px;
  }}
  .card-pad {{ padding: 20px; }}
  .card-h2 {{ margin: 0; font-size: 17px; font-weight: 600; letter-spacing: -0.015em; color: var(--text); }}
  .card-sub {{ margin: 4px 0 0; font-size: 14px; color: var(--text-muted); }}
  .record-id-pill {{
    border-radius: 6px; border: 1px solid var(--line); background: var(--surface-subtle);
    padding: 4px 10px; font-family: var(--font-mono); font-size: 12px; color: var(--text-body);
  }}

  /* Visualizer Waveform & Spectrogram */
  .viz-head-row {{
    display: flex; flex-wrap: wrap; align-items: flex-start; justify-content: space-between; gap: 8px;
  }}
  .track-label-row {{
    margin: 16px 0 6px; padding-left: 40px; display: flex; flex-wrap: wrap;
    align-items: center; justify-content: space-between; gap: 8px;
    font-size: 14px; font-weight: 500; color: var(--text-body);
  }}
  .pause-legend {{
    display: inline-flex; align-items: center; gap: 6px; font-size: 12px;
    font-weight: 500; color: var(--amber-text);
  }}
  .pause-swatch {{
    width: 10px; height: 10px; border-radius: 2px;
    border: 1px solid #d5a053; background: #fff1d7; display: inline-block;
  }}
  .track-row {{ display: flex; height: 67px; }}
  .track-yaxis {{
    width: 40px; flex-shrink: 0; padding-right: 8px;
    display: flex; flex-direction: column; justify-content: space-between;
    text-align: right; font-family: var(--font-mono); font-size: 12px; color: var(--text-muted);
  }}
  .track-canvas-box {{
    position: relative; min-width: 0; flex: 1; overflow: hidden;
    border-radius: 3px; border: 1px solid var(--border-plot); background: var(--surface-plot);
  }}
  .track-canvas-box svg, .track-canvas-box canvas {{
    position: absolute; inset: 0; width: 100%; height: 100%; display: block;
  }}
  .pause-band {{
    position: absolute; top: 0; bottom: 0; pointer-events: none;
    border-left: 1px dashed var(--pause-border);
    border-right: 1px dashed var(--pause-border);
    background: var(--pause-bg);
  }}
  .time-axis-row {{
    margin-top: 6px; padding-left: 40px; display: flex; justify-content: space-between;
    font-family: var(--font-mono); font-size: 12px; color: var(--text-muted);
  }}
  .viz-metrics-strip {{
    margin-top: 16px; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr));
    border-radius: 8px; border: 1px solid var(--line); background: var(--surface-subtle);
    overflow: hidden;
  }}
  .viz-metric-cell {{
    padding: 10px 12px; display: flex; flex-direction: column; justify-content: space-between;
    border-bottom: 1px solid var(--line);
  }}
  .viz-metric-cell:nth-child(odd) {{ border-right: 1px solid var(--line); }}
  .viz-metric-name {{ margin: 0; font-size: 14px; line-height: 1.25; color: var(--text-muted); }}
  .viz-metric-val {{
    margin: 4px 0 0; font-family: var(--font-mono); font-size: 16px;
    font-weight: 600; letter-spacing: -0.02em; color: var(--brand-text);
  }}

  /* Cross-Population Generalization Card */
  .comp-card {{ display: flex; flex-direction: column; }}
  .pipeline-toggle-group {{
    margin-top: 14px; display: grid; grid-template-columns: 0.83fr 1.17fr; gap: 4px;
    border-radius: 8px; border: 1px solid var(--line); background: var(--surface-subtle); padding: 4px;
  }}
  .pipe-btn {{
    min-height: 44px; border-radius: 6px; border: 1px solid transparent;
    background: transparent; color: var(--text-muted); font-size: 14px; font-weight: 500;
    cursor: pointer; padding: 0 6px; transition: all 0.15s ease;
  }}
  .pipe-btn:hover {{ color: var(--text-strong); }}
  .pipe-btn[aria-pressed="true"] {{
    background: var(--surface); border-color: var(--line); color: var(--brand-text); font-weight: 600;
  }}
  .legend-inline {{
    margin-top: 12px; display: flex; flex-wrap: wrap; gap: 16px; font-size: 14px; color: var(--text-muted);
  }}
  .legend-item {{ display: inline-flex; align-items: center; gap: 8px; }}
  .legend-dot {{ width: 10px; height: 10px; border-radius: 2px; display: inline-block; }}
  .bars-stack {{ margin-top: 12px; display: flex; flex-direction: column; gap: 14px; }}
  .bar-group-title {{ margin: 0 0 6px; font-size: 14px; font-weight: 500; color: var(--text); }}
  .bar-line {{ display: flex; align-items: center; gap: 8px; margin-bottom: 4px; }}
  .bar-track {{ position: relative; height: 12px; flex: 1; border-radius: 3px; background: var(--bar-track); overflow: hidden; }}
  .bar-fill {{ height: 100%; border-radius: 3px; transition: width 0.25s ease; }}
  .bar-score {{ width: 38px; text-align: right; font-family: var(--font-mono); font-size: 12px; font-weight: 500; color: var(--text-body); }}
  .scale-ticks {{
    margin: 8px 46px 0 0; padding-top: 6px; border-top: 1px solid var(--line);
    display: flex; justify-content: space-between; font-family: var(--font-mono); font-size: 12px; color: var(--text-muted);
  }}
  .info-note {{
    margin-top: auto; padding-top: 12px;
  }}
  .info-note-inner {{
    margin: 0; display: flex; align-items: center; gap: 8px; border-radius: 6px;
    background: var(--brand-info-bg); padding: 8px 10px; font-size: 14px; color: var(--brand-text);
  }}

  /* Cohort & Task Validation Table */
  .table-head-bar {{
    padding: 16px 20px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px;
  }}
  .count-pill {{
    border-radius: 6px; border: 1px solid var(--line); background: var(--surface-subtle);
    padding: 4px 10px; font-size: 12px; font-weight: 500; color: var(--text-body);
  }}
  .table-scroll {{ overflow-x: auto; }}
  table.av-table {{
    width: 100%; min-width: 780px; border-collapse: collapse; text-align: left; font-size: 14px;
  }}
  table.av-table thead {{
    border-top: 1px solid var(--line); border-bottom: 1px solid var(--line);
    background: var(--surface-table-head); color: var(--text-muted);
  }}
  table.av-table th {{ padding: 12px; font-weight: 500; white-space: nowrap; }}
  table.av-table td {{ padding: 9px 12px; color: var(--text-body); border-bottom: 1px solid var(--line); }}
  table.av-table tbody tr {{ border-bottom: 1px solid var(--line); cursor: pointer; }}
  table.av-table tbody tr:last-child td {{ border-bottom: none; }}
  table.av-table tbody tr:hover {{ background: var(--surface-subtle); }}
  table.av-table tbody tr.is-selected {{ background: var(--brand-active-bg); }}
  table.av-table th:first-child, table.av-table td:first-child {{ padding-left: 20px; }}
  table.av-table th:last-child, table.av-table td:last-child {{ padding-right: 20px; }}
  .snr-low {{ border-radius: 4px; background: var(--amber-bg); padding: 3px 6px; color: var(--amber-text); }}
  .status-badge {{
    display: inline-flex; align-items: center; gap: 6px; border-radius: 999px;
    padding: 4px 9px; font-size: 12px; font-weight: 500; white-space: nowrap;
  }}
  .status-badge i {{ width: 6px; height: 6px; border-radius: 999px; background: currentColor; display: inline-block; }}
  .status-paired {{ background: var(--teal-pill-bg); color: var(--teal-pill-text); }}
  .status-pending {{ background: var(--amber-pill); color: var(--amber-text); }}
  .status-na {{ background: var(--slate-pill-bg); color: var(--slate-pill-text); }}
  .inspect-link-btn {{
    display: inline-flex; align-items: center; gap: 5px; min-height: 44px;
    border: none; background: transparent; color: var(--brand-text);
    font-size: 14px; font-weight: 500; cursor: pointer; padding: 0; white-space: nowrap;
  }}
  .inspect-link-btn:hover {{ text-decoration: underline; }}

  /* Sub-Views & Interactive Diagnostics */
  section[role="tabpanel"][hidden] {{ display: none; }}
  .two-col-grid {{ display: grid; grid-template-columns: 1fr; gap: 16px; margin-top: 16px; }}
  .ctrl-label {{ display: block; font-size: 13px; font-weight: 600; color: var(--text-body); margin: 0 0 6px; }}
  .ctrl-input {{
    height: 42px; width: 100%; border-radius: 8px; border: 1px solid var(--line);
    background: var(--surface-subtle); color: var(--text); padding: 0 12px; font-size: 14px;
  }}
  .svg-box {{
    border-radius: 8px; border: 1px solid var(--line); background: var(--surface-subtle);
    padding: 10px; margin-top: 10px;
  }}
  .svg-box svg {{ width: 100%; height: auto; display: block; }}
  .slider-bar {{ display: flex; align-items: center; gap: 10px; margin-top: 10px; flex-wrap: wrap; }}
  .slider-bar input[type="range"] {{ flex: 1; min-width: 130px; accent-color: var(--brand-cta); }}
  .mini-metrics {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; margin-top: 10px; }}
  .mini-metric {{
    border-radius: 8px; border: 1px solid var(--line); background: var(--surface-subtle);
    padding: 8px; text-align: center;
  }}
  .mini-metric .v {{ font-family: var(--font-mono); font-size: 16px; font-weight: 600; color: var(--brand-text); }}
  .mini-metric .l {{ font-size: 12px; color: var(--text-muted); }}
  .cm-grid {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; margin-top: 8px; }}
  .cm-box {{
    border-radius: 8px; border: 1px solid var(--line); padding: 8px; text-align: center;
    background: var(--surface-subtle);
  }}
  .cm-box.ok {{ background: var(--ok-bg); color: var(--ok-text); }}
  .cm-box.err {{ background: var(--danger-bg); color: var(--danger-text); }}
  .cm-box .v {{ font-family: var(--font-mono); font-size: 16px; font-weight: 700; }}
  .cm-box .l {{ font-size: 11.5px; opacity: 0.9; }}
  .readout-strip {{
    margin-top: 8px; border-radius: 6px; background: var(--surface-subtle); border: 1px solid var(--line);
    padding: 7px 11px; font-size: 13px; color: var(--text-muted); font-family: var(--font-mono);
  }}

  /* IDEA Checklist */
  .idea-list {{ display: flex; flex-direction: column; gap: 6px; margin-top: 10px; }}
  .idea-item-row {{
    display: flex; align-items: center; gap: 10px; min-height: 42px; padding: 6px 10px;
    border-radius: 8px; border: 1px solid var(--line); background: var(--surface-subtle);
    cursor: pointer; font-size: 14px; color: var(--text-body);
  }}
  .idea-item-row input {{ width: 18px; height: 18px; accent-color: var(--brand-cta); }}
  .triage-banner {{
    margin-top: 12px; padding: 10px 12px; border-radius: 8px; font-size: 14px; font-weight: 600;
  }}
  .triage-low {{ background: var(--ok-bg); color: var(--ok-text); }}
  .triage-mid {{ background: var(--amber-pill); color: var(--amber-text); }}
  .triage-high {{ background: var(--danger-bg); color: var(--danger-text); }}

  /* Matplotlib Figure Cards */
  .fig-card {{ padding: 16px; display: flex; flex-direction: column; gap: 8px; }}
  .fig-title {{ margin: 0; font-size: 15px; font-weight: 600; color: var(--text); }}
  .fig-trigger {{
    width: 100%; border-radius: 8px; border: 1px solid var(--line); background: var(--surface-subtle);
    padding: 8px; cursor: pointer; display: flex; flex-direction: column; gap: 6px; color: var(--text);
  }}
  .fig-trigger:hover {{ border-color: var(--brand-dot); }}
  .fig-frame {{ display: block; width: 100%; background: #ffffff; border-radius: 4px; padding: 4px; }}
  img.chart {{ display: block; width: 100%; height: auto; }}
  .fig-action {{ font-size: 12.5px; font-weight: 600; color: var(--brand-text); }}
  .fig-caption {{ margin: 0; font-size: 13px; color: var(--text-muted); }}
  .fig-placeholder {{
    border: 1px dashed var(--line); border-radius: 8px; padding: 16px; text-align: center; color: var(--text-muted);
  }}

  /* Footer & Dialogs */
  footer.workspace-footer {{
    margin-top: 18px; display: flex; flex-wrap: wrap; align-items: center;
    justify-content: space-between; gap: 8px; font-size: 14px; color: var(--text-muted);
  }}
  dialog.av-dialog {{
    margin: auto; max-height: 90vh; width: min(760px, calc(100% - 2rem));
    overflow: auto; border-radius: 12px; border: 1px solid var(--line);
    background: var(--surface); color: var(--text); padding: 20px;
    box-shadow: 0 20px 45px rgba(15, 23, 42, 0.25);
  }}
  dialog.av-dialog::backdrop {{ background: rgba(2, 6, 23, 0.38); }}
  .dialog-top {{
    margin-bottom: 16px; display: flex; align-items: center; justify-content: space-between; gap: 8px;
  }}
  .chart-tooltip {{
    position: fixed; pointer-events: none; z-index: 300;
    background: #0f172a; color: #f8fafc; padding: 7px 10px; border-radius: 6px;
    font-size: 12px; line-height: 1.38; box-shadow: 0 8px 20px rgba(0, 0, 0, 0.25);
    max-width: 260px;
  }}
  .chart-tooltip[hidden] {{ display: none; }}

  /* Responsive Breakpoints matching App.tsx (sm: 640px, md: 768px, xl: 1280px) */
  @media (min-width: 640px) {{
    header.topbar {{ padding: 8px 28px; }}
    main.workspace-main {{ padding: 24px 28px 32px; }}
    .crumb-muted, .crumb-sep {{ display: inline-flex; }}
    .search-box {{ width: 256px; }}
    .kbd-hint {{ display: inline-block; }}
    .kpi-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
    .viz-metrics-strip {{ grid-template-columns: repeat(4, minmax(0, 1fr)); }}
    .viz-metric-cell {{ border-bottom: none; border-right: 1px solid var(--line); }}
    .viz-metric-cell:last-child {{ border-right: none; }}
  }}

  @media (min-width: 768px) {{
    .app-shell {{ display: flex; }}
    aside.sidebar {{
      position: sticky; top: 0; height: 100vh; width: 234px;
      border-right: 1px solid var(--line); border-bottom: none;
      transition: width 0.16s ease;
    }}
    aside.sidebar.is-collapsed {{ width: 76px; }}
    nav.sidebar-nav {{ display: block; padding: 24px 16px; }}
    aside.sidebar.is-collapsed nav.sidebar-nav {{ padding: 24px 12px; }}
    .sidebar-eyebrow {{ display: block; }}
    .nav-tablist {{ display: block; }}
    .nav-tab {{ width: 100%; margin-bottom: 6px; }}
    .nav-tab[aria-selected="true"] .nav-active-dot {{ display: block; }}
    .sidebar-footer {{ display: block; }}
    .two-col-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
  }}

  @media (min-width: 1280px) {{
    aside.sidebar {{ width: 244px; }}
    header.topbar {{ padding: 8px 32px; }}
    main.workspace-main {{ padding: 24px 32px 32px; }}
    .page-title {{ font-size: 32px; }}
    .kpi-grid {{ grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 16px; }}
    .overview-hero {{ grid-template-columns: minmax(0, 1.74fr) minmax(0, 1fr); }}
  }}

  @media (prefers-reduced-motion: reduce) {{
    *, *::before, *::after {{
      animation-duration: 0.01ms !important;
      animation-iteration-count: 1 !important;
      scroll-behavior: auto !important;
      transition-duration: 0.01ms !important;
    }}
  }}
</style>
</head>
<body>
<a class="skip-link" href="#mainContent">Skip to main content</a>

<div class="app-shell">
  <!-- Left Sidebar (100% Figma Make structure & icons) -->
  <aside id="appSidebar" class="sidebar">
    <div class="brand-row">
      <button type="button" id="brandHomeBtn" class="brand-logo-btn" aria-label="AfroVoice-Cog overview">
        <svg width="25" height="25" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2 12h3l3-7 4 14 4-14 3 7h3"/></svg>
      </button>
      <div class="brand-text-wrap">
        <p class="brand-name">AfroVoice-Cog</p>
        <p class="brand-sub">Research Platform</p>
      </div>
    </div>

    <nav class="sidebar-nav" aria-label="Research workspace">
      <p class="eyebrow-label sidebar-eyebrow">Workspace</p>
      <div class="nav-tablist" role="tablist" aria-label="AfroVoice-Cog workspace views">
        <button type="button" role="tab" id="tab-overview" class="nav-tab" data-view="Overview" aria-selected="true" aria-controls="panel-overview" tabindex="0">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z"/></svg>
          <span class="nav-label">Overview</span>
          <span class="nav-active-dot" aria-hidden="true"></span>
        </button>
        <button type="button" role="tab" id="tab-pipeline" class="nav-tab" data-view="Acoustic Pipeline" aria-selected="false" aria-controls="panel-pipeline" tabindex="-1">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2 12h3l3-7 4 14 4-14 3 7h3"/></svg>
          <span class="nav-label">Acoustic Pipeline</span>
          <span class="nav-active-dot" aria-hidden="true"></span>
        </button>
        <button type="button" role="tab" id="tab-cohort" class="nav-tab" data-view="Cohort Explorer" aria-selected="false" aria-controls="panel-cohort" tabindex="-1">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2 M22 21v-2a4 4 0 0 0-3-3.9 M13 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0z M17 3.1a4 4 0 0 1 0 7.8"/></svg>
          <span class="nav-label">Cohort Explorer</span>
          <span class="nav-active-dot" aria-hidden="true"></span>
        </button>
        <button type="button" role="tab" id="tab-benchmarks" class="nav-tab" data-view="Model Benchmarks" aria-selected="false" aria-controls="panel-benchmarks" tabindex="-1">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 3v18h18 M8 16v-3 M13 16V8 M18 16V5"/></svg>
          <span class="nav-label">Model Benchmarks</span>
          <span class="nav-active-dot" aria-hidden="true"></span>
        </button>
        <button type="button" role="tab" id="tab-ethics" class="nav-tab" data-view="Dataset &amp; Ethics" aria-selected="false" aria-controls="panel-ethics" tabindex="-1">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 22s7-3 7-9V5l-7-3-7 3v8c0 6 7 9 7 9z M9 12l2 2 4-4"/></svg>
          <span class="nav-label">Dataset &amp; Ethics</span>
          <span class="nav-active-dot" aria-hidden="true"></span>
        </button>
        <button type="button" role="tab" id="tab-export" class="nav-tab" data-view="API / Export" aria-selected="false" aria-controls="panel-export" tabindex="-1">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v12m-4-4 4 4 4-4 M4 16v4h16v-4"/></svg>
          <span class="nav-label">API / Export</span>
          <span class="nav-active-dot" aria-hidden="true"></span>
        </button>
      </div>
    </nav>

    <div class="sidebar-footer">
      <div class="cohort-status-card" title="ADReSSo + Benin City Cohort">
        <span class="cohort-dot" aria-hidden="true"></span>
        <div class="cohort-status-text">
          <p style="margin:0;font-size:12px;font-weight:600;line-height:1.35;color:var(--text);">ADReSSo + Benin City Cohort</p>
          <p style="margin:2px 0 0;font-size:12px;color:var(--text-muted);">Research datasets</p>
        </div>
      </div>
    </div>
  </aside>

  <!-- Right Main Column -->
  <div class="content-col">
    <header class="topbar">
      <div class="topbar-left">
        <button type="button" id="sidebarToggleBtn" class="icon-btn" aria-label="Collapse navigation" aria-expanded="true">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 4h18v16H3z M9 4v16"/></svg>
        </button>
        <span class="crumb-muted">Research</span>
        <span class="crumb-sep" aria-hidden="true">
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"><path d="m9 6 6 6-6 6"/></svg>
        </span>
        <span id="crumbCurrent">Overview</span>
      </div>

      <div class="topbar-right">
        <label class="search-box">
          <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15.5 15.5 21 21 M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0z"/></svg>
          <input id="globalSearchInput" type="search" placeholder="Search records…" aria-label="Search research records" />
          <kbd id="searchKbd" class="kbd-hint">⌘ K</kbd>
        </label>

        <button type="button" id="uploadTriggerBtn" class="btn-cta">
          <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 16V4m-4 4 4-4 4 4 M4 16v4h16v-4"/></svg>
          <span id="uploadBtnLabel">Upload Audio (.wav)</span>
        </button>
        <input id="wavFileInput" type="file" accept=".wav,audio/wav" hidden />

        <button type="button" id="themeToggle" class="btn-ghost" aria-pressed="false" title="Toggle Light / Dark theme">Light</button>
      </div>
    </header>

    <main id="mainContent" class="workspace-main">
      <!-- Dismissible Status Message Banner -->
      <div id="statusToast" role="status" class="toast-bar" hidden>
        <span id="statusToastText"></span>
        <button type="button" id="statusToastClose" class="icon-btn" aria-label="Dismiss message">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 6 12 12M18 6 6 18"/></svg>
        </button>
      </div>

      <!-- Page Heading & Cohort Filter -->
      <div class="page-head">
        <div>
          <p class="page-eyebrow"><span class="page-eyebrow-line"></span><span id="pageEyebrowText">Research Overview</span></p>
          <h1 id="pageHeading" class="page-title">Cross-Cultural Acoustic Biomarker Hub</h1>
          <p id="pageSubtitle" class="page-subtitle">Acoustic dementia screening research across Sub-Saharan Africa.</p>
        </div>

        <div class="cohort-select-wrap">
          <span class="cohort-select-lead" aria-hidden="true">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2 M22 21v-2a4 4 0 0 0-3-3.9 M13 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0z M17 3.1a4 4 0 0 1 0 7.8"/></svg>
          </span>
          <select id="cohortSelect" class="cohort-select" aria-label="Active cohort">
            <option value="">All Cohorts</option>
            <option value="ADReSSo">ADReSSo</option>
            <option value="Nigerian English">Nigerian English</option>
            <option value="Pidgin">Pidgin</option>
            <option value="Edo">Edo</option>
          </select>
          <span class="cohort-select-trail" aria-hidden="true">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"><path d="m6 9 6 6 6-6"/></svg>
          </span>
        </div>
      </div>

      <!-- ==================== PANEL 1: OVERVIEW (100% Figma Make) ==================== -->
      <section id="panel-overview" role="tabpanel" aria-labelledby="tab-overview">
        <div class="kpi-grid">
          <article class="av-card kpi-card">
            <div class="kpi-top">
              <span class="kpi-icon"><svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2 M22 21v-2a4 4 0 0 0-3-3.9 M13 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0z M17 3.1a4 4 0 0 1 0 7.8"/></svg></span>
              <h2 class="kpi-label">SSA Population 60+</h2>
            </div>
            <p class="kpi-value">65M → 163M</p>
            <p class="kpi-sub">WHO 2050 projection</p>
          </article>

          <article class="av-card kpi-card">
            <div class="kpi-top">
              <span class="kpi-icon"><svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2 12h3l3-7 4 14 4-14 3 7h3"/></svg></span>
              <h2 class="kpi-label">Acoustic Feature Set</h2>
            </div>
            <p class="kpi-value">eGeMAPS</p>
            <p class="kpi-sub">88 language-independent features</p>
          </article>

          <article class="av-card kpi-card">
            <div class="kpi-top">
              <span class="kpi-icon"><svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7 7h10v10H7z M10 10h4v4h-4z M9 3v4m6-4v4M9 17v4m6-4v4M3 9h4m-4 6h4m10-6h4m-4 6h4"/></svg></span>
              <h2 class="kpi-label">Active Classifiers</h2>
            </div>
            <p class="kpi-value">XGBoost / SVM</p>
            <p class="kpi-sub">Interpretable model baselines</p>
          </article>

          <article class="av-card kpi-card">
            <div class="kpi-top">
              <span class="kpi-icon"><svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 5H5v16h14V5h-4 M9 3h6v4H9z M8 12h8m-8 4h5"/></svg></span>
              <h2 class="kpi-label">Cognitive Screening</h2>
            </div>
            <p class="kpi-value">IDEA Score</p>
            <p class="kpi-sub">Nigeria-validated paired screen</p>
          </article>
        </div>

        <div class="overview-hero">
          <div id="overviewVisualizerSlot"></div>
          <div id="overviewComparisonSlot"></div>
        </div>

        <div id="overviewTableSlot"></div>
      </section>

      <!-- ==================== PANEL 2: ACOUSTIC PIPELINE ==================== -->
      <section id="panel-pipeline" role="tabpanel" aria-labelledby="tab-pipeline" hidden>
        <div id="pipelineVisualizerSlot" style="max-width:960px;"></div>
        <button type="button" id="returnToCohortBtn" class="inspect-link-btn" style="margin-top:8px;" hidden>Return to cohort recording</button>

        <div class="two-col-grid" style="max-width:1280px;">
          <!-- Live Offline Mic Capture + Interactive Python Waveform/VAD Zoom -->
          <article class="av-card card-pad">
            <div class="viz-head-row">
              <div>
                <h2 class="card-h2">Signal Capture &amp; VAD Zoom Explorer</h2>
                <p class="card-sub">Record offline via browser microphone or zoom/pan the Python pipeline's 16 kHz denoised envelope.</p>
              </div>
              <div style="display:flex;gap:8px;flex-wrap:wrap;">
                <button type="button" id="micRecBtn" class="btn-cta" style="min-height:38px;padding:0 12px;font-size:13px;">Record Mic</button>
                <button type="button" id="micStopBtn" class="btn-ghost" style="min-height:38px;padding:0 12px;font-size:13px;" disabled>Stop</button>
              </div>
            </div>

            <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;margin-top:14px;">
              <label style="display:inline-flex;align-items:center;gap:6px;font-size:13px;color:var(--text-body);">
                <input type="checkbox" id="vadShadeToggle" checked style="accent-color:var(--brand-cta);" /> Show Voiced / Pause VAD Bands
              </label>
              <div style="display:flex;gap:6px;">
                <button type="button" id="wavZoomIn" class="btn-ghost" style="min-height:34px;padding:0 10px;font-size:12.5px;">Zoom In</button>
                <button type="button" id="wavZoomOut" class="btn-ghost" style="min-height:34px;padding:0 10px;font-size:12.5px;">Zoom Out</button>
                <button type="button" id="wavReset" class="btn-ghost" style="min-height:34px;padding:0 10px;font-size:12.5px;">Reset</button>
              </div>
            </div>

            <div id="vadZoomChart" class="svg-box"></div>
            <div class="slider-bar">
              <label for="wavPanSlider" style="font-size:12.5px;font-weight:600;color:var(--text-muted);">Window Start:</label>
              <input type="range" id="wavPanSlider" min="0" max="1" step="0.01" value="0" />
              <span id="wavWindowText" class="font-mono" style="font-size:12px;color:var(--text-muted);">0.00 – 16.00 s</span>
            </div>
            <div id="vadHoverReadout" class="readout-strip">Hover waveform above to inspect exact timestamp, envelope amplitude, and VAD segment state.</div>
          </article>

          <!-- Paired Nigeria-Validated IDEA Cognitive Screen -->
          <article class="av-card card-pad">
            <div class="viz-head-row">
              <div>
                <h2 class="card-h2">Paired IDEA Cognitive Screen (0–15)</h2>
                <p class="card-sub">6-item low-literacy cognitive screen paired with culturally adapted Benin City voice prompts.</p>
              </div>
              <button type="button" id="ideaResetBtn" class="btn-ghost" style="min-height:36px;padding:0 10px;font-size:12.5px;">Reset</button>
            </div>

            <div class="idea-list">
              <label class="idea-item-row"><input type="checkbox" class="idea-cb" data-pts="2" /> Abstraction — proverb / similarity pair (2 pts)</label>
              <label class="idea-item-row"><input type="checkbox" class="idea-cb" data-pts="2" /> Immediate 10-word local recall (2 pts)</label>
              <label class="idea-item-row"><input type="checkbox" class="idea-cb" data-pts="2" /> Orientation — market day &amp; season (2 pts)</label>
              <label class="idea-item-row"><input type="checkbox" class="idea-cb" data-pts="3" /> Category verbal fluency — animals / local foods (3 pts)</label>
              <label class="idea-item-row"><input type="checkbox" class="idea-cb" data-pts="3" /> Constructional praxis — matchstick design (3 pts)</label>
              <label class="idea-item-row"><input type="checkbox" class="idea-cb" data-pts="3" /> Delayed recall &amp; recognition (3 pts)</label>
            </div>

            <div style="margin-top:12px;display:flex;align-items:center;justify-content:space-between;font-size:14px;">
              <span><strong>IDEA Total:</strong> <span id="ideaScoreVal" class="font-mono">0</span> / 15</span>
              <span id="ideaBandPill" class="status-badge status-pending"><i></i>High Risk (&le; 7)</span>
            </div>
            <div id="ideaTriageBanner" class="triage-banner triage-mid" aria-live="polite">
              Select IDEA items above to preview combined acoustic + cognitive screening triage.
            </div>
          </article>
        </div>
      </section>

      <!-- ==================== PANEL 3: COHORT EXPLORER ==================== -->
      <section id="panel-cohort" role="tabpanel" aria-labelledby="tab-cohort" hidden>
        <div id="cohortTableSlot"></div>

        <article class="av-card card-pad" style="margin-top:18px;">
          <h2 class="card-h2">Interactive 36-Biomarker Cohort Scatter Explorer</h2>
          <p class="card-sub">Explore relationships across all 36 extracted prosodic, pitch, perturbation, spectral, and MFCC biomarkers (N = 120 synthetic cohort).</p>
          <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px;margin-top:14px;">
            <div>
              <label class="ctrl-label" for="scatterX">X-Axis Biomarker</label>
              <select id="scatterX" class="ctrl-input"></select>
            </div>
            <div>
              <label class="ctrl-label" for="scatterY">Y-Axis Biomarker</label>
              <select id="scatterY" class="ctrl-input"></select>
            </div>
            <div>
              <label class="ctrl-label" for="scatterLang">Language Filter</label>
              <select id="scatterLang" class="ctrl-input">
                <option value="all">All Languages (en-NG, pcm, bin)</option>
                <option value="en-NG">Nigerian English (en-NG)</option>
                <option value="pcm">Nigerian Pidgin (pcm)</option>
                <option value="bin">Edo / Benin (bin)</option>
              </select>
            </div>
          </div>
          <div id="scatterSvgBox" class="svg-box"></div>
          <div id="scatterHoverReadout" class="readout-strip">Hover any subject marker to view participant ID, group, language, IDEA score, and exact (X, Y) coordinates.</div>
        </article>
      </section>

      <!-- ==================== PANEL 4: MODEL BENCHMARKS ==================== -->
      <section id="panel-benchmarks" role="tabpanel" aria-labelledby="tab-benchmarks" hidden>
        <div class="two-col-grid" style="margin-top:0;">
          <div id="benchmarksComparisonSlot"></div>

          <!-- Interactive ROC Curve & Live Decision Threshold Simulator -->
          <article class="av-card card-pad">
            <h2 class="card-h2">Interactive ROC &amp; Decision Threshold Simulator</h2>
            <p class="card-sub">Out-of-fold 5-fold CV predictions (N = 120). Drag threshold to inspect live operating point and confusion matrix.</p>
            <div style="margin-top:12px;">
              <label class="ctrl-label" for="rocModelSelect">Classifier</label>
              <select id="rocModelSelect" class="ctrl-input"></select>
            </div>
            <div id="rocSvgBox" class="svg-box"></div>
            <div class="slider-bar">
              <label for="rocThreshold" style="font-size:13px;font-weight:600;color:var(--text-body);">Threshold:</label>
              <input type="range" id="rocThreshold" min="0" max="1" step="0.01" value="0.50" />
              <span id="rocThrText" class="font-mono" style="font-size:13px;font-weight:600;">0.50</span>
            </div>
            <div class="mini-metrics">
              <div class="mini-metric"><div id="rocSensVal" class="v">--</div><div class="l">Sensitivity</div></div>
              <div class="mini-metric"><div id="rocSpecVal" class="v">--</div><div class="l">Specificity</div></div>
              <div class="mini-metric"><div id="rocF1Val" class="v">--</div><div class="l">F1 Score</div></div>
            </div>
            <div class="cm-grid">
              <div class="cm-box ok"><div id="cmTP" class="v">--</div><div class="l">True Positive (TP)</div></div>
              <div class="cm-box err"><div id="cmFP" class="v">--</div><div class="l">False Positive (FP)</div></div>
              <div class="cm-box err"><div id="cmFN" class="v">--</div><div class="l">False Negative (FN)</div></div>
              <div class="cm-box ok"><div id="cmTN" class="v">--</div><div class="l">True Negative (TN)</div></div>
            </div>
          </article>
        </div>

        <div class="two-col-grid">
          <!-- Interactive Clinic-Hum SNR Degradation Curve -->
          <article class="av-card card-pad">
            <div class="viz-head-row">
              <div>
                <h2 class="card-h2">Clinic-Hum SNR Degradation Explorer</h2>
                <p class="card-sub">Clean-trained SVM (RBF) drops from ~0.63 AUC (20 dB) to 0.50 AUC (10 / 5 dB SNR).</p>
              </div>
              <div style="display:flex;gap:6px;">
                <button type="button" class="btn-ghost snr-metric-btn" data-metric="roc_auc" aria-pressed="true" style="min-height:36px;padding:0 10px;">ROC-AUC</button>
                <button type="button" class="btn-ghost snr-metric-btn" data-metric="f1" aria-pressed="false" style="min-height:36px;padding:0 10px;">F1 Score</button>
              </div>
            </div>
            <div id="snrSvgBox" class="svg-box"></div>
            <p class="card-sub" style="margin-top:10px;">Hover markers for exact values. Demonstrates empirically that spectral gating alone cannot substitute for noise-augmented training.</p>
          </article>

          <!-- Stratified 5-Fold CV Table & Biomarker Importance Filter -->
          <article class="av-card card-pad">
            <h2 class="card-h2">Stratified 5-Fold CV &amp; 36-Biomarker Table</h2>
            <p class="card-sub">Synthetic cohort separability yields 1.000 AUC (real ADReSSo literature: 0.72–0.85 AUC) and 0.000 single-feature permutation drop due to redundancy.</p>
            <div class="table-scroll" style="margin-top:12px;border:1px solid var(--line);border-radius:8px;">
              <table class="av-table" style="min-width:480px;">
                <thead>
                  <tr><th>Classifier</th><th>ROC-AUC</th><th>Accuracy</th><th>Sens.</th><th>Spec.</th><th>F1</th></tr>
                </thead>
                <tbody id="cvMetricsTbody"></tbody>
              </table>
            </div>

            <div style="display:flex;gap:8px;margin-top:14px;flex-wrap:wrap;">
              <input id="impSearch" type="search" class="ctrl-input" style="flex:1;min-width:160px;" placeholder="Filter 36 biomarkers (e.g., pause, f0, mfcc)…" aria-label="Filter 36 biomarkers" />
              <select id="impDomain" class="ctrl-input" style="width:190px;" aria-label="Filter biomarker domain">
                <option value="all">All Domains (36)</option>
                <option value="Prosodic &amp; Timing">Prosodic &amp; Timing</option>
                <option value="Pitch F0">Pitch F0</option>
                <option value="Perturbation &amp; Quality">Perturbation &amp; Quality</option>
                <option value="Spectral &amp; Formants">Spectral &amp; Formants</option>
                <option value="MFCC">MFCC</option>
              </select>
            </div>
            <div id="impTableBox" class="table-scroll" style="max-height:190px;overflow-y:auto;margin-top:8px;border:1px solid var(--line);border-radius:8px;"></div>
          </article>
        </div>

        <article class="av-card card-pad" style="margin-top:18px;">
          <h2 class="card-h2">Publication-Grade Matplotlib Figures (200 DPI)</h2>
          <p class="card-sub">Click any card to open full-resolution inspection and PNG download.</p>
          <div class="two-col-grid">
            {figures_grid_html}
          </div>
        </article>
      </section>

      <!-- ==================== PANEL 5: DATASET & ETHICS ==================== -->
      <section id="panel-ethics" role="tabpanel" aria-labelledby="tab-ethics" hidden>
        <div class="two-col-grid" style="margin-top:0;max-width:1280px;">
          <article class="av-card card-pad">
            <h2 class="card-h2">Cohort context</h2>
            <p style="margin:8px 0 0;font-size:14px;color:var(--text-body);">ADReSSo is the reference benchmark. The Benin City cohort view illustrates Nigerian English, Pidgin, and Edo speech tasks paired with the IDEA cognitive screen.</p>
            <h2 class="card-h2" style="margin-top:20px;">Research use only (Non-Clinical Disclaimer)</h2>
            <p style="margin:8px 0 0;font-size:14px;color:var(--text-body);">This prototype contains synthetic task records and illustrative scores, and is <strong>not a clinical diagnostic device</strong>. It does not provide a medical diagnosis, collect consent, or transmit/store recordings externally. Real DementiaBank/ADReSSo audio requires authenticated TalkBank credentials, and any Benin City field study requires institutional ethics approval (e.g., UBTH / Edo State) and written informed consent.</p>
          </article>

          <article class="av-card card-pad">
            <h2 class="card-h2">Health Platform Interoperability Assessment</h2>
            <p style="margin:8px 0 0;font-size:14px;color:var(--text-body);">AfroVoice-Cog is scoped as an offline Python audio-prosody research pipeline and zero-server HTML workspace:</p>
            <ul style="margin:10px 0 0;padding-left:18px;font-size:13.5px;color:var(--text-body);line-height:1.55;">
              <li><strong>Google Health API</strong> (<a href="https://developers.google.com/health" target="_blank" rel="noopener noreferrer" style="color:var(--brand-text);">developers.google.com/health</a>, <a href="https://developers.google.com/health/data-types" target="_blank" rel="noopener noreferrer" style="color:var(--brand-text);">data-types</a>): Covers wearable/Fitbit wellness metrics and does not ingest raw voice waveforms or prosodic speech biomarkers.</li>
              <li style="margin-top:6px;"><strong>Android Health Connect</strong> (<a href="https://developer.android.com/health-and-fitness/health-connect" target="_blank" rel="noopener noreferrer" style="color:var(--brand-text);">health-connect</a>, <a href="https://developer.android.com/health-and-fitness/health-connect/medical-records" target="_blank" rel="noopener noreferrer" style="color:var(--brand-text);">medical-records</a>): On-device Android Kotlin/Jetpack SDK; if later wrapped in an ethics-approved Android app, derived screening summaries (IDEA score / risk tier) could optionally map downstream to FHIR R4 <code>Observation</code> records.</li>
            </ul>
          </article>
        </div>
      </section>

      <!-- ==================== PANEL 6: API / EXPORT ==================== -->
      <section id="panel-export" role="tabpanel" aria-labelledby="tab-export" hidden>
        <div class="two-col-grid" style="margin-top:0;max-width:1120px;">
          <article class="av-card card-pad">
            <h2 class="card-h2">Cohort CSV</h2>
            <p id="exportCountDesc" style="margin:8px 0 0;font-size:14px;color:var(--text-body);">Export 5 matching demo records as CSV. This prototype does not expose a live API.</p>
            <div style="display:flex;flex-wrap:wrap;gap:10px;margin-top:16px;">
              <button type="button" id="downloadCohortCsvBtn" class="btn-cta">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v12m-4-4 4 4 4-4 M4 16v4h16v-4"/></svg>
                <span>Download CSV</span>
              </button>
              <button type="button" id="downloadSyntheticCsvBtn" class="btn-ghost">
                <span>Export 36-Biomarker Matrix (N=120 CSV)</span>
              </button>
            </div>
          </article>

          <article class="av-card card-pad">
            <h2 class="card-h2">Python CLI Reference</h2>
            <p style="margin:8px 0 10px;font-size:14px;color:var(--text-body);">Run reproducible evaluations or score local recordings offline:</p>
            <pre class="font-mono" style="margin:0;padding:12px;border-radius:8px;background:var(--surface-subtle);border:1px solid var(--line);font-size:12px;overflow-x:auto;color:var(--text-body);">afrovoice-cog demo --output-dir outputs
afrovoice-cog train --data-dir path/to/ADReSSo
afrovoice-cog score --wav sample.wav --idea-score 8
afrovoice-cog serve --output-dir outputs --open</pre>
          </article>
        </div>
      </section>

      <footer class="workspace-footer">
        <span>AfroVoice-Cog · Research use only</span>
        <span>Demonstration data</span>
      </footer>
    </main>
  </div>
</div>

<!-- Figma Inspect Features Modal (<dialog>) -->
<dialog id="inspectDialog" class="av-dialog" aria-labelledby="inspectDialogTitle">
  <div class="dialog-top">
    <div>
      <h2 id="inspectDialogTitle" style="margin:0;font-size:20px;font-weight:600;">Inspect Features</h2>
      <p id="inspectDialogSub" style="margin:4px 0 0;font-size:14px;color:var(--text-muted);"></p>
    </div>
    <button type="button" id="inspectDialogClose" class="icon-btn" aria-label="Close feature details">
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 6 12 12M18 6 6 18"/></svg>
    </button>
  </div>
  <div id="dialogVisualizerSlot"></div>
</dialog>

<!-- Full-Size Matplotlib Figure Lightbox (<dialog>) -->
<dialog id="figDialog" class="av-dialog" aria-labelledby="figDialogTitle">
  <div class="dialog-top">
    <h2 id="figDialogTitle" style="margin:0;font-size:18px;font-weight:600;">Diagnostic Figure</h2>
    <div style="display:flex;gap:8px;align-items:center;">
      <a id="figDialogDownload" class="btn-cta" style="text-decoration:none;min-height:38px;padding:0 12px;font-size:13px;" download="afrovoice_figure.png" href="data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///ywAAAAAAQABAAACAUwAOw==">Download PNG</a>
      <button type="button" id="figDialogClose" class="btn-ghost" style="min-height:38px;">Close</button>
    </div>
  </div>
  <div style="background:#ffffff;padding:8px;border-radius:8px;border:1px solid var(--line);">
    <img id="figDialogImg" src="data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///ywAAAAAAQABAAACAUwAOw==" alt="" style="display:block;max-width:100%;height:auto;margin:0 auto;" />
  </div>
  <p id="figDialogCaption" class="fig-caption" style="margin-top:10px;"></p>
</dialog>

<div id="chartTooltip" class="chart-tooltip" role="tooltip" hidden></div>

<!-- Shared Reusable DOM Templates for Visualizer, Comparison & Validation Table -->
<template id="visualizerTpl">
  <section class="av-card card-pad">
    <div class="viz-head-row">
      <div>
        <h2 class="card-h2">Acoustic Feature Extraction</h2>
        <p class="card-sub">Waveform &amp; spectrogram preview</p>
      </div>
      <span class="record-id-pill" data-role="rec-id"></span>
    </div>
    <div data-role="empty-msg" style="margin-top:18px;padding:14px;border-radius:8px;background:var(--surface-subtle);font-size:14px;color:var(--text-body);" hidden>No recording matches these filters.</div>
    <div data-role="viz-body">
      <p data-role="audio-name" style="margin:12px 0 0;font-size:14px;color:var(--brand-text);word-break:break-all;" hidden></p>
      <div class="track-label-row">
        <span>Waveform</span>
        <span class="pause-legend" data-role="pause-legend"><i class="pause-swatch"></i>Detected pause</span>
      </div>
      <div class="track-row">
        <div class="track-yaxis" aria-hidden="true"><span>1.0</span><span>0</span><span>−1.0</span></div>
        <div class="track-canvas-box" data-role="wave-box"></div>
      </div>
      <div class="track-label-row" style="margin-top:12px;">
        <span>Spectrogram</span>
      </div>
      <div class="track-row" style="height:66px;">
        <div class="track-yaxis" aria-hidden="true" data-role="spec-yaxis"><span>8k</span><span>4k</span><span>0</span></div>
        <div class="track-canvas-box" data-role="spec-box">
          <canvas data-role="spec-canvas" aria-label="Spectrogram, higher signal energy is shown in darker teal" role="img"></canvas>
        </div>
      </div>
      <div class="time-axis-row" data-role="time-ticks"></div>
      <div class="viz-metrics-strip" data-role="metrics-strip"></div>
      <p data-role="preview-note" style="margin:8px 0 0;font-size:13.5px;color:var(--text-muted);" hidden></p>
    </div>
  </section>
</template>

<script id="afrovoice-data" type="application/json">{embedded_json}</script>
<script>
(function () {{
  "use strict";

  const dataEl = document.getElementById("afrovoice-data");
  const DATA = JSON.parse(dataEl ? dataEl.textContent : "{{}}");
  const MODELS = Array.isArray(DATA.models) ? DATA.models : [];
  const SNR_ROWS = Array.isArray(DATA.snrRows) ? DATA.snrRows : [];
  const IMP_ROWS = Array.isArray(DATA.impRows) ? DATA.impRows : [];
  const FIGURES = Array.isArray(DATA.figures) ? DATA.figures : [];
  const FEATURE_NAMES = Array.isArray(DATA.featureNames) ? DATA.featureNames : [];
  const FEAT_ROWS = Array.isArray(DATA.featRows) ? DATA.featRows : [];
  const WAVEFORM = DATA.waveform || null;

  /* Exact Figma Make Cohort Records & Signal Generators */
  const PICTURE_TASK = "Culturally Adapted Picture Description";
  const COHORT_ROWS = [
    {{ id: "BEN-NE-001", task: PICTURE_TASK, group: "Nigerian English", snr: 24.6, status: "Paired", pause: 32.4, rate: 4.62, pitch: 28.6 }},
    {{ id: "BEN-PG-014", task: "Verbal Fluency", group: "Pidgin", snr: 16.8, status: "Paired", pause: 36.1, rate: 4.12, pitch: 31.2 }},
    {{ id: "BEN-ED-023", task: PICTURE_TASK, group: "Edo", snr: 12.3, status: "Pending", pause: 39.8, rate: 3.96, pitch: 25.3 }},
    {{ id: "BEN-NE-032", task: "Verbal Fluency", group: "Nigerian English", snr: 21.2, status: "Paired", pause: 30.2, rate: 4.80, pitch: 29.1 }},
    {{ id: "ADR-EN-007", task: "Picture Description", group: "ADReSSo", snr: 28.1, status: "Not applicable", pause: 28.6, rate: 4.91, pitch: 23.7 }}
  ];
  const PAUSES = [[0.233, 0.069], [0.511, 0.079], [0.766, 0.069]];
  function detNoise(x) {{ const n = Math.sin(x * 127.1 + 78.233) * 43758.5453; return n - Math.floor(n); }}
  function isPaused(t) {{ return PAUSES.some((p) => t > p[0] && t < p[0] + p[1]); }}
  function calcEnvelope(t, seed) {{ return isPaused(t) ? 0.035 : 0.19 + 0.81 * Math.abs(Math.sin(t * 30 + seed * 0.18) * Math.cos(t * 82 + 0.5)); }}
  function spectrumColor(v) {{
    const stops = [[246, 250, 250], [180, 226, 220], [89, 177, 163], [13, 126, 119], [12, 77, 78]];
    const n = Math.max(0, Math.min(3.999, v * 4));
    const idx = Math.floor(n);
    const frac = n - idx;
    return [
      Math.round(stops[idx][0] + (stops[idx + 1][0] - stops[idx][0]) * frac),
      Math.round(stops[idx][1] + (stops[idx + 1][1] - stops[idx][1]) * frac),
      Math.round(stops[idx][2] + (stops[idx + 1][2] - stops[idx][2]) * frac)
    ];
  }}

  function svgEl(tag, attrs) {{
    const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
    Object.keys(attrs || {{}}).forEach((k) => el.setAttribute(k, String(attrs[k])));
    return el;
  }}

  /* App State matching App.tsx */
  let currentView = "Overview";
  let sidebarCollapsed = false;
  let activeCohort = "";
  let searchQuery = "";
  let selectedId = "";
  let robustPipeline = true;
  let decodedAudio = null; // {{ name, duration, peaks, spectrum, pausePct, activePct }}
  let lastTriggerEl = null;

  /* ---------- Theme Toggle (defaults to exact Figma Light theme) ---------- */
  const rootEl = document.documentElement;
  const themeBtn = document.getElementById("themeToggle");
  function applyTheme(mode) {{
    rootEl.setAttribute("data-theme", mode);
    const isDark = mode === "dark";
    themeBtn.setAttribute("aria-pressed", String(isDark));
    themeBtn.textContent = isDark ? "Dark" : "Light";
  }}
  let themeMode = "light";
  try {{
    const saved = localStorage.getItem("afrovoice-figma-theme");
    if (saved === "dark" || saved === "light") themeMode = saved;
  }} catch (_e) {{}}
  applyTheme(themeMode);
  themeBtn.addEventListener("click", () => {{
    themeMode = themeMode === "light" ? "dark" : "light";
    try {{ localStorage.setItem("afrovoice-figma-theme", themeMode); }} catch (_e) {{}}
    applyTheme(themeMode);
  }});

  /* ---------- Tooltip Helper ---------- */
  const chartTooltip = document.getElementById("chartTooltip");
  function showTooltip(evt, lines) {{
    chartTooltip.textContent = "";
    lines.forEach((ln, idx) => {{
      const d = document.createElement("div");
      if (idx === 0) d.style.fontWeight = "700";
      d.textContent = ln;
      chartTooltip.appendChild(d);
    }});
    chartTooltip.hidden = false;
    chartTooltip.style.left = Math.max(8, Math.min(window.innerWidth - 270, evt.clientX + 14)) + "px";
    chartTooltip.style.top = Math.max(8, Math.min(window.innerHeight - 100, evt.clientY + 14)) + "px";
  }}
  function hideTooltip() {{ chartTooltip.hidden = true; }}

  /* ---------- Toast Status Helper ---------- */
  const statusToast = document.getElementById("statusToast");
  const statusToastText = document.getElementById("statusToastText");
  function setToast(msg, isError) {{
    if (!msg) {{ statusToast.hidden = true; statusToast.classList.remove("is-error"); return; }}
    statusToastText.textContent = msg;
    statusToast.classList.toggle("is-error", !!isError);
    statusToast.hidden = false;
  }}
  document.getElementById("statusToastClose").addEventListener("click", () => setToast("", false));

  /* ---------- Sidebar Collapse & Navigation Tabs ---------- */
  const sidebarEl = document.getElementById("appSidebar");
  const sidebarToggleBtn = document.getElementById("sidebarToggleBtn");
  sidebarToggleBtn.addEventListener("click", () => {{
    sidebarCollapsed = !sidebarCollapsed;
    sidebarEl.classList.toggle("is-collapsed", sidebarCollapsed);
    sidebarToggleBtn.setAttribute("aria-expanded", String(!sidebarCollapsed));
    sidebarToggleBtn.setAttribute("aria-label", sidebarCollapsed ? "Expand navigation" : "Collapse navigation");
  }});

  const VIEW_SUBTITLES = {{
    "Overview": "Acoustic dementia screening research across Sub-Saharan Africa.",
    "Acoustic Pipeline": "Inspect the acoustic signal and extracted features.",
    "Cohort Explorer": "Explore speech tasks and cognitive screening records.",
    "Model Benchmarks": "Compare illustrative performance across research cohorts.",
    "Dataset & Ethics": "Dataset context and responsible research use.",
    "API / Export": "Export the currently filtered demonstration records."
  }};

  const navTabs = Array.from(document.querySelectorAll(".nav-tab"));
  const tabPanels = Array.from(document.querySelectorAll('section[role="tabpanel"]'));

  function switchView(viewName, focusTab) {{
    currentView = viewName;
    let targetPanelId = "panel-overview";
    navTabs.forEach((t) => {{
      const match = t.dataset.view === viewName;
      t.setAttribute("aria-selected", String(match));
      t.setAttribute("tabindex", match ? "0" : "-1");
      if (match) {{
        targetPanelId = t.getAttribute("aria-controls") || "panel-overview";
        if (focusTab) t.focus();
      }}
    }});
    tabPanels.forEach((p) => {{ p.hidden = p.id !== targetPanelId; }});
    document.getElementById("crumbCurrent").textContent = viewName;
    const isOv = viewName === "Overview";
    document.getElementById("pageEyebrowText").textContent = isOv ? "Research Overview" : "Research Workspace";
    document.getElementById("pageHeading").textContent = isOv ? "Cross-Cultural Acoustic Biomarker Hub" : viewName;
    document.getElementById("pageSubtitle").textContent = VIEW_SUBTITLES[viewName] || "";
    renderWorkspace();
  }}

  navTabs.forEach((tab, idx) => {{
    tab.addEventListener("click", () => switchView(tab.dataset.view || "Overview", false));
    tab.addEventListener("keydown", (e) => {{
      let next = null;
      if (e.key === "ArrowDown" || e.key === "ArrowRight") next = (idx + 1) % navTabs.length;
      else if (e.key === "ArrowUp" || e.key === "ArrowLeft") next = (idx - 1 + navTabs.length) % navTabs.length;
      else if (e.key === "Home") next = 0;
      else if (e.key === "End") next = navTabs.length - 1;
      if (next !== null) {{
        e.preventDefault();
        switchView(navTabs[next].dataset.view || "Overview", true);
      }}
    }});
  }});
  document.getElementById("brandHomeBtn").addEventListener("click", () => switchView("Overview", false));

  /* ---------- Search (Cmd/Ctrl+K) & Cohort Filter ---------- */
  const searchInput = document.getElementById("globalSearchInput");
  const searchKbd = document.getElementById("searchKbd");
  window.addEventListener("keydown", (e) => {{
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {{
      e.preventDefault();
      searchInput.focus();
    }}
  }});
  searchInput.addEventListener("input", () => {{
    searchQuery = searchInput.value || "";
    searchKbd.style.display = searchQuery ? "none" : "";
    if (currentView !== "Overview" && currentView !== "Cohort Explorer") {{
      switchView("Cohort Explorer", false);
      return;
    }}
    renderWorkspace();
  }});

  const cohortSelect = document.getElementById("cohortSelect");
  cohortSelect.addEventListener("change", () => {{
    activeCohort = cohortSelect.value;
    selectedId = "";
    decodedAudio = null;
    renderWorkspace();
  }});

  function getFilteredRows() {{
    const q = searchQuery.trim().toLowerCase();
    return COHORT_ROWS.filter((r) => {{
      const cohortOk = !activeCohort || r.group === activeCohort;
      const qOk = !q || (r.id + " " + r.task + " " + r.group + " " + r.status).toLowerCase().includes(q);
      return cohortOk && qOk;
    }});
  }}

  /* ---------- Paint Canvas Spectrogram (Exact 5-stop Teal Colormap from App.tsx) ---------- */
  function paintSpectrogram(canvas, seed, audioObj) {{
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    const w = audioObj ? audioObj.spectrum.length : 220;
    const h = audioObj && audioObj.spectrum[0] ? audioObj.spectrum[0].length : 68;
    canvas.width = w;
    canvas.height = h;
    const img = ctx.createImageData(w, h);
    for (let x = 0; x < w; x++) {{
      for (let y = 0; y < h; y++) {{
        const t = x / w, f = y / h;
        let val;
        if (audioObj) {{
          val = audioObj.spectrum[x][y];
        }} else if (isPaused(t)) {{
          val = 0.025 + detNoise(x * 89 + y) * 0.045;
        }} else {{
          const env = calcEnvelope(t, seed);
          const formants = 0.38 + 0.26 * Math.sin(y * 0.64 + Math.sin(t * 23) * 1.7) + 0.15 * Math.cos(y * 1.68 + Math.sin(t * 52));
          val = (0.09 + env * 0.79) * (formants + f * f * 0.52) * (0.42 + f * 0.6) + detNoise(x * 89 + y + seed) * (0.13 + f * 0.09);
        }}
        const rgb = spectrumColor(val);
        const off = (y * w + x) * 4;
        img.data[off] = rgb[0];
        img.data[off + 1] = rgb[1];
        img.data[off + 2] = rgb[2];
        img.data[off + 3] = 255;
      }}
    }}
    ctx.putImageData(img, 0, 0);
  }}

  /* ---------- Render Visualizer Card (Exact App.tsx Visualizer + Interactive Hover) ---------- */
  const vizTpl = document.getElementById("visualizerTpl");
  function buildVisualizerNode(row, audioObj) {{
    const frag = vizTpl.content.cloneNode(true);
    const root = frag.querySelector("section");
    const recPill = root.querySelector('[data-role="rec-id"]');
    const emptyMsg = root.querySelector('[data-role="empty-msg"]');
    const vizBody = root.querySelector('[data-role="viz-body"]');

    if (!row && !audioObj) {{
      recPill.hidden = true;
      vizBody.hidden = true;
      emptyMsg.hidden = false;
      return root;
    }}
    if (!audioObj && row) {{
      recPill.textContent = row.id;
      recPill.hidden = false;
    }} else {{
      recPill.hidden = true;
    }}

    const audioNameEl = root.querySelector('[data-role="audio-name"]');
    const pauseLegend = root.querySelector('[data-role="pause-legend"]');
    if (audioObj) {{
      audioNameEl.textContent = audioObj.name + " · Local preview only";
      audioNameEl.hidden = false;
      pauseLegend.hidden = true;
    }} else {{
      audioNameEl.hidden = true;
      pauseLegend.hidden = false;
    }}

    const seed = Math.max(0, COHORT_ROWS.indexOf(row || COHORT_ROWS[0]));
    const peaks = audioObj
      ? audioObj.peaks
      : Array.from({{ length: 210 }}, (_, i) => calcEnvelope(i / 210, seed) * (0.17 + detNoise(i + seed * 19) * 0.85));
    const duration = audioObj ? audioObj.duration : 30;

    /* Waveform SVG */
    const waveBox = root.querySelector('[data-role="wave-box"]');
    const svg = svgEl("svg", {{ viewBox: "0 0 630 68", preserveAspectRatio: "none", role: "img", "aria-label": "Amplitude waveform over time" }});
    for (let i = 0; i <= 6; i++) {{
      svg.appendChild(svgEl("path", {{ d: "M" + (i * 105) + " 0v68", stroke: "var(--grid-plot)" }}));
    }}
    svg.appendChild(svgEl("path", {{ d: "M0 34H630", stroke: "var(--mid-plot)" }}));
    const barD = peaks.map((p, i) => "M" + (((i + 0.5) * 630) / peaks.length).toFixed(2) + " " + (34 - 31 * p).toFixed(2) + "v" + (62 * p).toFixed(2)).join(" ");
    svg.appendChild(svgEl("path", {{ d: barD, stroke: "#138d83", "stroke-width": "1.6" }}));
    waveBox.appendChild(svg);

    if (!audioObj) {{
      PAUSES.forEach((p) => {{
        const band = document.createElement("div");
        band.className = "pause-band";
        band.style.left = (p[0] * 100) + "%";
        band.style.width = (p[1] * 100) + "%";
        waveBox.appendChild(band);
      }});
    }}
    waveBox.addEventListener("mousemove", (evt) => {{
      const rect = waveBox.getBoundingClientRect();
      const frac = Math.max(0, Math.min(0.999, (evt.clientX - rect.left) / Math.max(1, rect.width)));
      const tSec = (frac * duration).toFixed(2);
      const bIdx = Math.floor(frac * peaks.length);
      const state = !audioObj && isPaused(frac) ? "Detected Pause" : "Active Signal";
      showTooltip(evt, [
        audioObj ? audioObj.name : (row ? row.id : "Signal"),
        "Time: " + tSec + " s / " + duration.toFixed(1) + " s",
        "Peak Amplitude: " + (peaks[bIdx] || 0).toFixed(3) + " (" + state + ")"
      ]);
    }});
    waveBox.addEventListener("mouseleave", hideTooltip);

    /* Spectrogram Canvas */
    const specY = root.querySelector('[data-role="spec-yaxis"]');
    specY.textContent = "";
    (audioObj ? ["4k", "2k", "0"] : ["8k", "4k", "0"]).forEach((lbl) => {{
      const s = document.createElement("span");
      s.textContent = lbl;
      specY.appendChild(s);
    }});
    const specBox = root.querySelector('[data-role="spec-box"]');
    const canvas = root.querySelector('[data-role="spec-canvas"]');
    paintSpectrogram(canvas, seed, audioObj);
    if (!audioObj) {{
      PAUSES.forEach((p) => {{
        const band = document.createElement("div");
        band.className = "pause-band";
        band.style.left = (p[0] * 100) + "%";
        band.style.width = (p[1] * 100) + "%";
        specBox.appendChild(band);
      }});
    }}

    /* Time Axis */
    const timeTicks = root.querySelector('[data-role="time-ticks"]');
    for (let i = 0; i < 7; i++) {{
      const sp = document.createElement("span");
      sp.textContent = Number(((i / 6) * duration).toFixed(1)) + (i === 6 ? "s" : "");
      timeTicks.appendChild(sp);
    }}

    /* 4-Metric Strip */
    const strip = root.querySelector('[data-role="metrics-strip"]');
    const mItems = audioObj
      ? [
          ["Pause-to-Speech Ratio", audioObj.pausePct != null ? audioObj.pausePct.toFixed(1) + "%" : "—"],
          ["Active Speech", audioObj.activePct != null ? audioObj.activePct.toFixed(1) + "%" : "—"],
          ["Duration", duration.toFixed(1) + " s"],
          ["Decode Mode", "Offline Browser"]
        ]
      : [
          ["Pause-to-Speech Ratio", row ? row.pause.toFixed(1) + "%" : "—"],
          ["Articulatory Rate", row ? row.rate.toFixed(2) + " syl/s" : "—"],
          ["Pitch Variability (F0 SD)", row ? row.pitch.toFixed(1) + " Hz" : "—"],
          ["SNR Noise Profile", row ? row.snr.toFixed(1) + " dB" : "—"]
        ];
    mItems.forEach((pair) => {{
      const cell = document.createElement("div");
      cell.className = "viz-metric-cell";
      const pName = document.createElement("p");
      pName.className = "viz-metric-name";
      pName.textContent = pair[0];
      const pVal = document.createElement("p");
      pVal.className = "viz-metric-val";
      pVal.textContent = pair[1];
      cell.appendChild(pName);
      cell.appendChild(pVal);
      strip.appendChild(cell);
    }});

    const previewNote = root.querySelector('[data-role="preview-note"]');
    if (audioObj) {{
      previewNote.textContent = "Decoded locally via WebAudio; no audio leaves this browser.";
      previewNote.hidden = false;
    }}
    return root;
  }}

  /* ---------- Render Cross-Population Generalization Card (Exact App.tsx Comparison) ---------- */
  function buildComparisonNode() {{
    const sec = document.createElement("section");
    sec.className = "av-card card-pad comp-card";

    const h2 = document.createElement("h2");
    h2.className = "card-h2";
    h2.textContent = "Cross-Population Generalization";
    const sub = document.createElement("p");
    sub.className = "card-sub";
    sub.textContent = "Benchmark vs. local model performance";
    sec.appendChild(h2);
    sec.appendChild(sub);

    const grp = document.createElement("div");
    grp.className = "pipeline-toggle-group";
    grp.setAttribute("role", "group");
    grp.setAttribute("aria-label", "Audio pipeline");
    [["Raw Audio", false], ["Noise-Robust Pipeline", true]].forEach((item) => {{
      const b = document.createElement("button");
      b.type = "button";
      b.className = "pipe-btn";
      b.setAttribute("aria-pressed", String(robustPipeline === item[1]));
      b.textContent = item[0];
      b.addEventListener("click", () => {{
        robustPipeline = item[1];
        renderWorkspace();
      }});
      grp.appendChild(b);
    }});
    sec.appendChild(grp);

    const leg = document.createElement("div");
    leg.className = "legend-inline";
    [["#0f8179", "AUC-ROC"], ["#a6d6d0", "F1 Score"]].forEach((pair) => {{
      const sp = document.createElement("span");
      sp.className = "legend-item";
      const dot = document.createElement("i");
      dot.className = "legend-dot";
      dot.style.background = pair[0];
      const txt = document.createElement("span");
      txt.textContent = pair[1];
      sp.appendChild(dot);
      sp.appendChild(txt);
      leg.appendChild(sp);
    }});
    sec.appendChild(leg);

    const localMap = {{
      "Nigerian English": robustPipeline ? [0.83, 0.79] : [0.73, 0.68],
      "Pidgin": robustPipeline ? [0.80, 0.76] : [0.68, 0.63],
      "Edo": robustPipeline ? [0.79, 0.73] : [0.66, 0.60]
    }};
    const localScores = localMap[activeCohort] || (robustPipeline ? [0.82, 0.77] : [0.71, 0.65]);
    const series = [{{ name: "ADReSSo Benchmark", scores: robustPipeline ? [0.89, 0.85] : [0.87, 0.83] }}];
    if (activeCohort !== "ADReSSo") {{
      series.push({{
        name: activeCohort ? ("Benin City · " + activeCohort) : "Benin City Local Validation",
        scores: localScores
      }});
    }}

    const stack = document.createElement("div");
    stack.className = "bars-stack";
    series.forEach((item) => {{
      const wrap = document.createElement("div");
      const title = document.createElement("p");
      title.className = "bar-group-title";
      title.textContent = item.name;
      wrap.appendChild(title);

      item.scores.forEach((sc, idx) => {{
        const line = document.createElement("div");
        line.className = "bar-line";
        const track = document.createElement("div");
        track.className = "bar-track";
        const fill = document.createElement("div");
        fill.className = "bar-fill";
        fill.style.width = (sc * 100).toFixed(1) + "%";
        fill.style.background = idx === 0 ? "var(--bar-auc)" : "var(--bar-f1)";
        track.appendChild(fill);

        const num = document.createElement("span");
        num.className = "bar-score";
        num.textContent = sc.toFixed(2);
        line.appendChild(track);
        line.appendChild(num);
        line.addEventListener("mousemove", (e) => showTooltip(e, [item.name, (idx === 0 ? "AUC-ROC: " : "F1 Score: ") + sc.toFixed(2), robustPipeline ? "Noise-Robust Pipeline" : "Raw Audio"]));
        line.addEventListener("mouseleave", hideTooltip);
        wrap.appendChild(line);
      }});
      stack.appendChild(wrap);
    }});
    sec.appendChild(stack);

    const ticks = document.createElement("div");
    ticks.className = "scale-ticks";
    ["0.00", "0.25", "0.50", "0.75", "1.00"].forEach((t) => {{
      const s = document.createElement("span");
      s.textContent = t;
      ticks.appendChild(s);
    }});
    sec.appendChild(ticks);

    const noteWrap = document.createElement("div");
    noteWrap.className = "info-note";
    const noteP = document.createElement("p");
    noteP.className = "info-note-inner";
    const infoSvg = svgEl("svg", {{ width: "16", height: "16", viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", "stroke-width": "1.65", "stroke-linecap": "round", "stroke-linejoin": "round", "aria-hidden": "true" }});
    infoSvg.appendChild(svgEl("path", {{ d: "M12 11v5m0-8h.01 M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0z" }}));
    const noteSpan = document.createElement("span");
    noteSpan.textContent = "Illustrative performance, not clinical results.";
    noteP.appendChild(infoSvg);
    noteP.appendChild(noteSpan);
    noteWrap.appendChild(noteP);
    sec.appendChild(noteWrap);
    return sec;
  }}

  /* ---------- Render Cohort & Task Validation Table (Exact App.tsx Validation) ---------- */
  const inspectDialog = document.getElementById("inspectDialog");
  const inspectDialogSub = document.getElementById("inspectDialogSub");
  const dialogVisualizerSlot = document.getElementById("dialogVisualizerSlot");

  function openInspectModal(entry, triggerBtn) {{
    lastTriggerEl = triggerBtn || document.activeElement;
    decodedAudio = null;
    selectedId = entry.id;
    inspectDialogSub.textContent = entry.group + " · " + entry.task;
    dialogVisualizerSlot.textContent = "";
    dialogVisualizerSlot.appendChild(buildVisualizerNode(entry, null));
    renderWorkspace();
    if (typeof inspectDialog.showModal === "function") inspectDialog.showModal();
    else inspectDialog.setAttribute("open", "");
  }}

  document.getElementById("inspectDialogClose").addEventListener("click", () => {{
    if (typeof inspectDialog.close === "function") inspectDialog.close();
    else inspectDialog.removeAttribute("open");
  }});
  inspectDialog.addEventListener("close", () => {{
    if (lastTriggerEl && typeof lastTriggerEl.focus === "function") lastTriggerEl.focus();
  }});
  inspectDialog.addEventListener("click", (e) => {{
    if (e.target === inspectDialog && typeof inspectDialog.close === "function") inspectDialog.close();
  }});

  function buildValidationTableNode(filtered, activeRow) {{
    const sec = document.createElement("section");
    sec.className = "av-card";
    sec.style.overflow = "hidden";

    const head = document.createElement("div");
    head.className = "table-head-bar";
    const hWrap = document.createElement("div");
    const h2 = document.createElement("h2");
    h2.className = "card-h2";
    h2.textContent = "Cohort & Task Validation";
    const sub = document.createElement("p");
    sub.className = "card-sub";
    sub.textContent = "Speech tasks paired with cognitive screening across cohorts.";
    hWrap.appendChild(h2);
    hWrap.appendChild(sub);

    const pill = document.createElement("span");
    pill.className = "count-pill";
    pill.textContent = filtered.length + (filtered.length === 1 ? " record" : " records");
    head.appendChild(hWrap);
    head.appendChild(pill);
    sec.appendChild(head);

    const scroller = document.createElement("div");
    scroller.className = "table-scroll";
    scroller.tabIndex = 0;
    scroller.setAttribute("aria-label", "Cohort records table");

    const tbl = document.createElement("table");
    tbl.className = "av-table";
    const thead = document.createElement("thead");
    const trH = document.createElement("tr");
    ["Task ID", "Speech Task", "Language Group", "Environment SNR", "IDEA Screen Status", "Action"].forEach((col) => {{
      const th = document.createElement("th");
      th.scope = "col";
      th.textContent = col;
      trH.appendChild(th);
    }});
    thead.appendChild(trH);
    tbl.appendChild(thead);

    const tbody = document.createElement("tbody");
    if (filtered.length === 0) {{
      const trE = document.createElement("tr");
      const tdE = document.createElement("td");
      tdE.colSpan = 6;
      tdE.style.textAlign = "center";
      tdE.style.padding = "28px 20px";
      tdE.textContent = "No records match your search and cohort filters.";
      trE.appendChild(tdE);
      tbody.appendChild(trE);
    }} else {{
      filtered.forEach((r) => {{
        const tr = document.createElement("tr");
        if (activeRow && activeRow.id === r.id && !decodedAudio) tr.className = "is-selected";
        tr.addEventListener("click", (ev) => {{
          if (ev.target && ev.target.closest("button")) return;
          decodedAudio = null;
          selectedId = r.id;
          renderWorkspace();
        }});

        const thId = document.createElement("th");
        thId.scope = "row";
        thId.className = "font-mono";
        thId.style.fontWeight = "500";
        thId.style.color = "var(--text)";
        thId.textContent = r.id;
        tr.appendChild(thId);

        const tdTask = document.createElement("td");
        tdTask.textContent = r.task;
        tr.appendChild(tdTask);

        const tdGrp = document.createElement("td");
        tdGrp.style.whiteSpace = "nowrap";
        tdGrp.textContent = r.group;
        tr.appendChild(tdGrp);

        const tdSnr = document.createElement("td");
        const spSnr = document.createElement("span");
        spSnr.className = "font-mono" + (r.snr < 15 ? " snr-low" : "");
        spSnr.textContent = r.snr.toFixed(1) + " dB";
        tdSnr.appendChild(spSnr);
        tr.appendChild(tdSnr);

        const tdSt = document.createElement("td");
        const stSpan = document.createElement("span");
        const stCls = r.status === "Paired" ? "status-paired" : (r.status === "Pending" ? "status-pending" : "status-na");
        stSpan.className = "status-badge " + stCls;
        stSpan.appendChild(document.createElement("i"));
        stSpan.appendChild(document.createTextNode(r.status));
        tdSt.appendChild(stSpan);
        tr.appendChild(tdSt);

        const tdAct = document.createElement("td");
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "inspect-link-btn";
        btn.setAttribute("aria-label", "Inspect features for " + r.id);
        btn.setAttribute("aria-haspopup", "dialog");
        btn.appendChild(document.createTextNode("Inspect Features"));
        const extSvg = svgEl("svg", {{ width: "14", height: "14", viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", "stroke-width": "1.65", "stroke-linecap": "round", "stroke-linejoin": "round", "aria-hidden": "true" }});
        extSvg.appendChild(svgEl("path", {{ d: "M7 17 17 7M7 7h10v10" }}));
        btn.appendChild(extSvg);
        btn.addEventListener("click", () => openInspectModal(r, btn));
        tdAct.appendChild(btn);
        tr.appendChild(tdAct);

        tbody.appendChild(tr);
      }});
    }}
    tbl.appendChild(tbody);
    scroller.appendChild(tbl);
    sec.appendChild(scroller);
    return sec;
  }}

  /* ---------- Audio Decoding (Exact App.tsx decodePreview + Pause Metrics) ---------- */
  async function decodeAudioBufferToPreview(name, arrayBuf) {{
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    const ctx = new AudioCtx();
    try {{
      const buffer = await ctx.decodeAudioData(arrayBuf);
      const data = buffer.getChannelData(0);
      if (!data || data.length === 0) throw new Error("Empty audio");
      const peaks = Array.from({{ length: 210 }}, (_, i) => {{
        const start = Math.floor((i * data.length) / 210);
        const end = Math.floor(((i + 1) * data.length) / 210);
        let max = 0;
        const step = Math.max(1, Math.floor((end - start) / 1000));
        for (let j = start; j < end; j += step) max = Math.max(max, Math.abs(data[j]));
        return Math.min(max, 1);
      }});

      // Frame energy active/pause estimate
      let voicedFrames = 0, totalFrames = 0;
      const fLen = 512;
      for (let i = 0; i + fLen <= data.length; i += fLen) {{
        let s2 = 0;
        for (let k = 0; k < fLen; k++) s2 += data[i + k] * data[i + k];
        if (Math.sqrt(s2 / fLen) > 0.015) voicedFrames++;
        totalFrames++;
      }}
      const activeFrac = totalFrames ? voicedFrames / totalFrames : 0;
      const pausePct = Math.max(0, (1 - activeFrac) * 100);

      const size = 256;
      const probes = Array.from({{ length: 52 }}, (_, y) => {{
        const f = ((52 - y) / 52) * 4000;
        return Array.from({{ length: size }}, (_, i) => {{
          const a = (2 * Math.PI * f * i) / buffer.sampleRate;
          const w = 0.5 - 0.5 * Math.cos((2 * Math.PI * i) / (size - 1));
          return [Math.cos(a) * w, Math.sin(a) * w];
        }});
      }});
      const spectrum = Array.from({{ length: 180 }}, (_, x) => {{
        const offset = Math.floor((x * Math.max(0, data.length - size)) / 179);
        return probes.map((probe) => {{
          let re = 0, im = 0;
          for (let i = 0; i < size; i++) {{
            const s = data[offset + i] || 0;
            re += s * probe[i][0];
            im += s * probe[i][1];
          }}
          return Math.max(0, Math.min(1, (20 * Math.log10(Math.max(1e-6, Math.hypot(re, im) / 64)) + 72) / 72));
        }});
      }});
      return {{ name: name, duration: buffer.duration, peaks: peaks, spectrum: spectrum, pausePct: pausePct, activePct: activeFrac * 100 }};
    }} finally {{
      await ctx.close();
    }}
  }}

  const uploadTriggerBtn = document.getElementById("uploadTriggerBtn");
  const uploadBtnLabel = document.getElementById("uploadBtnLabel");
  const wavFileInput = document.getElementById("wavFileInput");
  const returnToCohortBtn = document.getElementById("returnToCohortBtn");

  uploadTriggerBtn.addEventListener("click", () => wavFileInput.click());
  wavFileInput.addEventListener("change", async () => {{
    const file = wavFileInput.files && wavFileInput.files[0];
    wavFileInput.value = "";
    if (!file) return;
    if (!/\\.wav$/i.test(file.name) || file.size > 30 * 1024 * 1024) {{
      setToast("Choose a .wav file no larger than 30 MB.", true);
      return;
    }}
    uploadTriggerBtn.disabled = true;
    uploadBtnLabel.textContent = "Decoding…";
    try {{
      decodedAudio = await decodeAudioBufferToPreview(file.name, await file.arrayBuffer());
      setToast("Audio decoded in this browser. Nothing was uploaded or saved.", false);
      switchView("Acoustic Pipeline", false);
    }} catch (_err) {{
      setToast("This file could not be decoded. Try another .wav recording.", true);
    }} finally {{
      uploadTriggerBtn.disabled = false;
      uploadBtnLabel.textContent = "Upload Audio (.wav)";
    }}
  }});

  returnToCohortBtn.addEventListener("click", () => {{
    decodedAudio = null;
    setToast("", false);
    renderWorkspace();
  }});

  /* Offline Mic Capture (MediaRecorder + decodeAudioData — zero deprecated ScriptProcessor) */
  let mediaRecorder = null, micStream = null, micChunks = [];
  const micRecBtn = document.getElementById("micRecBtn");
  const micStopBtn = document.getElementById("micStopBtn");
  micRecBtn.addEventListener("click", async () => {{
    try {{
      micStream = await navigator.mediaDevices.getUserMedia({{ audio: true }});
      micChunks = [];
      mediaRecorder = new MediaRecorder(micStream);
      mediaRecorder.ondataavailable = (e) => {{ if (e.data && e.data.size > 0) micChunks.push(e.data); }};
      mediaRecorder.onstop = async () => {{
        try {{
          const blob = new Blob(micChunks, {{ type: mediaRecorder.mimeType || "audio/webm" }});
          decodedAudio = await decodeAudioBufferToPreview("Live Microphone Capture", await blob.arrayBuffer());
          setToast("Microphone audio decoded locally in browser. Nothing was uploaded or saved.", false);
          renderWorkspace();
        }} catch (_e) {{
          setToast("Microphone capture could not be decoded.", true);
        }}
      }};
      mediaRecorder.start();
      micRecBtn.disabled = true;
      micStopBtn.disabled = false;
    }} catch (_err) {{
      setToast("Microphone permission unavailable in this browser context.", true);
    }}
  }});
  micStopBtn.addEventListener("click", () => {{
    if (mediaRecorder && mediaRecorder.state !== "inactive") mediaRecorder.stop();
    if (micStream) micStream.getTracks().forEach((t) => t.stop());
    micRecBtn.disabled = false;
    micStopBtn.disabled = true;
  }});

  /* ---------- Render Dynamic Workspace Slots ---------- */
  function renderWorkspace() {{
    const filtered = getFilteredRows();
    const activeRow = filtered.find((r) => r.id === selectedId) || filtered[0];

    if (currentView === "Overview") {{
      const vSlot = document.getElementById("overviewVisualizerSlot");
      const cSlot = document.getElementById("overviewComparisonSlot");
      const tSlot = document.getElementById("overviewTableSlot");
      vSlot.textContent = "";
      cSlot.textContent = "";
      tSlot.textContent = "";
      vSlot.appendChild(buildVisualizerNode(activeRow, decodedAudio));
      cSlot.appendChild(buildComparisonNode());
      tSlot.appendChild(buildValidationTableNode(filtered, activeRow));
    }} else if (currentView === "Acoustic Pipeline") {{
      const pSlot = document.getElementById("pipelineVisualizerSlot");
      pSlot.textContent = "";
      pSlot.appendChild(buildVisualizerNode(activeRow, decodedAudio));
      returnToCohortBtn.hidden = !decodedAudio;
    }} else if (currentView === "Cohort Explorer") {{
      const ctSlot = document.getElementById("cohortTableSlot");
      ctSlot.textContent = "";
      ctSlot.appendChild(buildValidationTableNode(filtered, activeRow));
    }} else if (currentView === "Model Benchmarks") {{
      const bcSlot = document.getElementById("benchmarksComparisonSlot");
      bcSlot.textContent = "";
      bcSlot.appendChild(buildComparisonNode());
    }} else if (currentView === "API / Export") {{
      document.getElementById("exportCountDesc").textContent =
        "Export " + filtered.length + " matching demo " + (filtered.length === 1 ? "record" : "records") + " as CSV. This prototype does not expose a live API.";
    }}
  }}

  /* ---------- Paired IDEA Cognitive Screen Calculator ---------- */
  const ideaCbs = Array.from(document.querySelectorAll(".idea-cb"));
  function updateIdea() {{
    let pts = 0;
    ideaCbs.forEach((cb) => {{ if (cb.checked) pts += parseInt(cb.dataset.pts || "0", 10); }});
    document.getElementById("ideaScoreVal").textContent = String(pts);
    const pill = document.getElementById("ideaBandPill");
    const banner = document.getElementById("ideaTriageBanner");
    pill.textContent = "";
    pill.appendChild(document.createElement("i"));
    if (pts <= 7) {{
      pill.className = "status-badge status-pending";
      pill.appendChild(document.createTextNode("High Risk (≤ 7)"));
      banner.className = "triage-banner triage-high";
      banner.textContent = "Research Triage Preview: High Priority Clinical Referral Band (IDEA ≤ 7).";
    }} else if (pts <= 9) {{
      pill.className = "status-badge status-pending";
      pill.appendChild(document.createTextNode("Borderline (8–9)"));
      banner.className = "triage-banner triage-mid";
      banner.textContent = "Research Triage Preview: Borderline / Follow-Up Re-Screen Recommended (IDEA 8–9).";
    }} else {{
      pill.className = "status-badge status-paired";
      pill.appendChild(document.createTextNode("Normal (≥ 10)"));
      banner.className = "triage-banner triage-low";
      banner.textContent = "Research Triage Preview: Low-Risk Cognitive Band (IDEA ≥ 10).";
    }}
  }}
  ideaCbs.forEach((cb) => cb.addEventListener("change", updateIdea));
  document.getElementById("ideaResetBtn").addEventListener("click", () => {{
    ideaCbs.forEach((cb) => {{ cb.checked = false; }});
    updateIdea();
  }});

  /* ---------- Interactive Python Waveform/VAD Zoom Explorer ---------- */
  const vadZoomChart = document.getElementById("vadZoomChart");
  const vadShadeToggle = document.getElementById("vadShadeToggle");
  const wavPanSlider = document.getElementById("wavPanSlider");
  const wavWindowText = document.getElementById("wavWindowText");
  const vadHoverReadout = document.getElementById("vadHoverReadout");
  let wavZoom = 1.0;

  function renderVadZoom() {{
    vadZoomChart.textContent = "";
    const envMin = WAVEFORM && Array.isArray(WAVEFORM.env_min) && WAVEFORM.env_min.length
      ? WAVEFORM.env_min
      : Array.from({{ length: 240 }}, (_, i) => -calcEnvelope(i / 240, 0) * 0.42);
    const envMax = WAVEFORM && Array.isArray(WAVEFORM.env_max) && WAVEFORM.env_max.length
      ? WAVEFORM.env_max
      : Array.from({{ length: 240 }}, (_, i) => calcEnvelope(i / 240, 0) * 0.42);
    const dur = (WAVEFORM && WAVEFORM.duration_s) ? WAVEFORM.duration_s : 16.0;
    const segs = (WAVEFORM && Array.isArray(WAVEFORM.segments))
      ? WAVEFORM.segments
      : [[0, 3.7, true], [3.7, 4.8, false], [4.8, 8.2, true], [8.2, 9.4, false], [9.4, 16.0, true]];
    const pid = (WAVEFORM && WAVEFORM.participant_id) ? WAVEFORM.participant_id : "CI_120";

    const winDur = Math.max(1.0, dur / wavZoom);
    const maxStart = Math.max(0, dur - winDur);
    const tStart = maxStart * parseFloat(wavPanSlider.value || "0");
    const tEnd = tStart + winDur;
    wavPanSlider.disabled = maxStart <= 0.01;
    wavWindowText.textContent = tStart.toFixed(2) + " – " + tEnd.toFixed(2) + " s";

    const W = 560, H = 150, padL = 36, padR = 12, padT = 12, padB = 26;
    const pw = W - padL - padR, ph = H - padT - padB;
    const xP = (t) => padL + ((t - tStart) / winDur) * pw;
    const yP = (a) => padT + (0.5 - a * 0.9) * ph;
    const svg = svgEl("svg", {{ viewBox: "0 0 " + W + " " + H, role: "img", "aria-label": "Zoomable waveform and VAD plot" }});

    if (vadShadeToggle.checked) {{
      segs.forEach((sg) => {{
        const s = Math.max(tStart, sg[0]), e = Math.min(tEnd, sg[1]);
        if (e <= s) return;
        svg.appendChild(svgEl("rect", {{
          x: xP(s), y: padT, width: Math.max(0.5, xP(e) - xP(s)), height: ph,
          fill: sg[2] ? "#0d9488" : "#d97706", opacity: sg[2] ? "0.16" : "0.15"
        }}));
      }});
    }}
    svg.appendChild(svgEl("line", {{ x1: padL, y1: yP(0), x2: W - padR, y2: yP(0), stroke: "currentColor", opacity: "0.25" }}));

    const nBins = envMin.length;
    const up = [], dn = [];
    for (let i = 0; i < nBins; i++) {{
      const t = (i / Math.max(1, nBins - 1)) * dur;
      if (t < tStart || t > tEnd) continue;
      up.push(xP(t).toFixed(1) + "," + yP(envMax[i]).toFixed(1));
      dn.unshift(xP(t).toFixed(1) + "," + yP(envMin[i]).toFixed(1));
    }}
    if (up.length > 1) {{
      svg.appendChild(svgEl("polygon", {{ points: up.concat(dn).join(" "), fill: "#087d73", opacity: "0.88" }}));
    }}
    for (let k = 0; k <= 4; k++) {{
      const tk = tStart + (k / 4) * winDur;
      const tl = svgEl("text", {{ x: xP(tk), y: H - 7, "text-anchor": "middle", "font-size": "10", fill: "currentColor", opacity: "0.75" }});
      tl.textContent = tk.toFixed(1) + "s";
      svg.appendChild(tl);
    }}
    const cursor = svgEl("line", {{ x1: padL, y1: padT, x2: padL, y2: padT + ph, stroke: "#b45309", "stroke-width": "1.4", opacity: "0" }});
    svg.appendChild(cursor);
    svg.addEventListener("mousemove", (evt) => {{
      const r = svg.getBoundingClientRect();
      const frac = Math.max(0, Math.min(1, (((evt.clientX - r.left) / Math.max(1, r.width)) * W - padL) / pw));
      const tc = tStart + frac * winDur;
      const bi = Math.min(nBins - 1, Math.max(0, Math.round((tc / dur) * (nBins - 1))));
      const sg = segs.find((s) => tc >= s[0] && tc <= s[1]);
      cursor.setAttribute("x1", String(xP(tc)));
      cursor.setAttribute("x2", String(xP(tc)));
      cursor.setAttribute("opacity", "0.9");
      vadHoverReadout.textContent = pid + " · t=" + tc.toFixed(2) + "s · env=[" + envMin[bi].toFixed(3) + ", " + envMax[bi].toFixed(3) + "] · " + (sg ? (sg[2] ? "Voiced Speech" : "Detected Pause") : "Segment");
    }});
    svg.addEventListener("mouseleave", () => cursor.setAttribute("opacity", "0"));
    vadZoomChart.appendChild(svg);
  }}
  vadShadeToggle.addEventListener("change", renderVadZoom);
  wavPanSlider.addEventListener("input", renderVadZoom);
  document.getElementById("wavZoomIn").addEventListener("click", () => {{ wavZoom = Math.min(8.0, wavZoom * 1.6); renderVadZoom(); }});
  document.getElementById("wavZoomOut").addEventListener("click", () => {{ wavZoom = Math.max(1.0, wavZoom / 1.6); renderVadZoom(); }});
  document.getElementById("wavReset").addEventListener("click", () => {{ wavZoom = 1.0; wavPanSlider.value = "0"; renderVadZoom(); }});
  renderVadZoom();

  /* ---------- Interactive 36-Biomarker Cohort Scatter Explorer ---------- */
  const scatterX = document.getElementById("scatterX");
  const scatterY = document.getElementById("scatterY");
  const scatterLang = document.getElementById("scatterLang");
  const scatterSvgBox = document.getElementById("scatterSvgBox");
  const scatterHoverReadout = document.getElementById("scatterHoverReadout");

  FEATURE_NAMES.forEach((f) => {{
    const ox = document.createElement("option");
    ox.value = f; ox.textContent = f;
    if (f === "pause_to_speech_ratio") ox.selected = true;
    scatterX.appendChild(ox);
    const oy = document.createElement("option");
    oy.value = f; oy.textContent = f;
    if (f === "syllable_nucleus_rate") oy.selected = true;
    scatterY.appendChild(oy);
  }});

  function renderScatter() {{
    scatterSvgBox.textContent = "";
    if (FEAT_ROWS.length === 0) {{
      const p = document.createElement("p");
      p.style.margin = "8px";
      p.style.fontSize = "13.5px";
      p.textContent = "Run `afrovoice-cog demo` to populate 120-subject feature scatter points.";
      scatterSvgBox.appendChild(p);
      return;
    }}
    const fx = scatterX.value || "pause_to_speech_ratio";
    const fy = scatterY.value || "syllable_nucleus_rate";
    const lg = scatterLang.value || "all";
    const pts = FEAT_ROWS.filter((r) => lg === "all" || r.language === lg);
    if (!pts.length) return;

    const xs = pts.map((p) => Number(p[fx] || 0));
    const ys = pts.map((p) => Number(p[fy] || 0));
    let xMin = Math.min(...xs), xMax = Math.max(...xs), yMin = Math.min(...ys), yMax = Math.max(...ys);
    if (xMax === xMin) {{ xMin -= 0.5; xMax += 0.5; }}
    if (yMax === yMin) {{ yMin -= 0.5; yMax += 0.5; }}
    const xPad = (xMax - xMin) * 0.08, yPad = (yMax - yMin) * 0.1;
    xMin -= xPad; xMax += xPad; yMin -= yPad; yMax += yPad;

    const W = 820, H = 260, padL = 56, padR = 20, padT = 24, padB = 38;
    const pw = W - padL - padR, ph = H - padT - padB;
    const xP = (v) => padL + ((v - xMin) / (xMax - xMin)) * pw;
    const yP = (v) => padT + (1 - (v - yMin) / (yMax - yMin)) * ph;
    const svg = svgEl("svg", {{ viewBox: "0 0 " + W + " " + H, role: "img", "aria-label": "Biomarker scatter plot" }});

    for (let k = 0; k <= 4; k++) {{
      const xv = xMin + (k / 4) * (xMax - xMin), yv = yMin + (k / 4) * (yMax - yMin);
      svg.appendChild(svgEl("line", {{ x1: padL, y1: yP(yv), x2: W - padR, y2: yP(yv), stroke: "currentColor", opacity: "0.12" }}));
      svg.appendChild(svgEl("line", {{ x1: xP(xv), y1: padT, x2: xP(xv), y2: H - padB, stroke: "currentColor", opacity: "0.12" }}));
      const xl = svgEl("text", {{ x: xP(xv), y: H - padB + 15, "text-anchor": "middle", "font-size": "10", fill: "currentColor", opacity: "0.75" }});
      xl.textContent = xv.toFixed(2);
      svg.appendChild(xl);
      const yl = svgEl("text", {{ x: padL - 7, y: yP(yv) + 3, "text-anchor": "end", "font-size": "10", fill: "currentColor", opacity: "0.75" }});
      yl.textContent = yv.toFixed(2);
      svg.appendChild(yl);
    }}
    svg.appendChild(svgEl("circle", {{ cx: padL + 8, cy: 11, r: 4.5, fill: "#087d73" }}));
    const t0 = svgEl("text", {{ x: padL + 18, y: 15, "font-size": "11", fill: "currentColor" }});
    t0.textContent = "Control (0)";
    svg.appendChild(t0);
    svg.appendChild(svgEl("circle", {{ cx: padL + 105, cy: 11, r: 4.5, fill: "#d97706" }}));
    const t1 = svgEl("text", {{ x: padL + 115, y: 15, "font-size": "11", fill: "currentColor" }});
    t1.textContent = "Early Impairment (1)";
    svg.appendChild(t1);

    pts.forEach((p) => {{
      const imp = Number(p.label) === 1;
      const c = svgEl("circle", {{
        cx: xP(Number(p[fx] || 0)), cy: yP(Number(p[fy] || 0)), r: "4.8",
        fill: imp ? "#d97706" : "#087d73", opacity: "0.82", stroke: "#ffffff", "stroke-width": "0.9", style: "cursor:pointer"
      }});
      c.addEventListener("mousemove", (e) => {{
        const lines = [
          p.participant_id + " (" + (imp ? "Early Impairment" : "Control") + ")",
          "Lang: " + p.language + " · IDEA: " + p.idea_score + "/15",
          fx + ": " + Number(p[fx] || 0).toFixed(3),
          fy + ": " + Number(p[fy] || 0).toFixed(3)
        ];
        showTooltip(e, lines);
        scatterHoverReadout.textContent = lines.join("  |  ");
      }});
      c.addEventListener("mouseleave", hideTooltip);
      svg.appendChild(c);
    }});
    scatterSvgBox.appendChild(svg);
  }}
  scatterX.addEventListener("change", renderScatter);
  scatterY.addEventListener("change", renderScatter);
  scatterLang.addEventListener("change", renderScatter);
  renderScatter();

  /* ---------- Model Benchmarks: Interactive ROC + SNR + CV & Biomarker Tables ---------- */
  const rocModelSelect = document.getElementById("rocModelSelect");
  const rocThreshold = document.getElementById("rocThreshold");
  const rocSvgBox = document.getElementById("rocSvgBox");
  MODELS.forEach((m, i) => {{
    const o = document.createElement("option");
    o.value = String(i);
    o.textContent = m.name + " (AUC " + m.auc.toFixed(3) + ")";
    rocModelSelect.appendChild(o);
  }});

  function renderRocSim() {{
    rocSvgBox.textContent = "";
    if (!MODELS.length) return;
    const idx = parseInt(rocModelSelect.value || "0", 10);
    const m = MODELS[idx] || MODELS[0];
    const thr = parseFloat(rocThreshold.value || "0.5");
    document.getElementById("rocThrText").textContent = thr.toFixed(2);

    let tp = 0, fp = 0, tn = 0, fn = 0;
    const yt = Array.isArray(m.y_true) ? m.y_true : [];
    const yp = Array.isArray(m.y_prob) ? m.y_prob : [];
    for (let i = 0; i < yt.length && i < yp.length; i++) {{
      const pr = yp[i] >= thr ? 1 : 0;
      if (yt[i] === 1 && pr === 1) tp++;
      else if (yt[i] === 0 && pr === 1) fp++;
      else if (yt[i] === 0 && pr === 0) tn++;
      else fn++;
    }}
    const has = (tp + fp + tn + fn) > 0;
    const sens = has ? tp / Math.max(1, tp + fn) : m.sens;
    const spec = has ? tn / Math.max(1, tn + fp) : m.spec;
    const prec = has ? tp / Math.max(1, tp + fp) : 0;
    const f1 = (prec + sens) > 0 ? (2 * prec * sens) / (prec + sens) : m.f1;

    document.getElementById("rocSensVal").textContent = sens.toFixed(3);
    document.getElementById("rocSpecVal").textContent = spec.toFixed(3);
    document.getElementById("rocF1Val").textContent = f1.toFixed(3);
    document.getElementById("cmTP").textContent = has ? String(tp) : "--";
    document.getElementById("cmFP").textContent = has ? String(fp) : "--";
    document.getElementById("cmFN").textContent = has ? String(fn) : "--";
    document.getElementById("cmTN").textContent = has ? String(tn) : "--";

    const W = 460, H = 220, padL = 42, padR = 16, padT = 14, padB = 28;
    const pw = W - padL - padR, ph = H - padT - padB;
    const xP = (v) => padL + v * pw, yP = (v) => padT + (1 - v) * ph;
    const svg = svgEl("svg", {{ viewBox: "0 0 " + W + " " + H, role: "img", "aria-label": "Interactive ROC curve" }});
    [0, 0.5, 1].forEach((tk) => {{
      svg.appendChild(svgEl("line", {{ x1: padL, y1: yP(tk), x2: W - padR, y2: yP(tk), stroke: "currentColor", opacity: "0.14" }}));
      const yl = svgEl("text", {{ x: padL - 6, y: yP(tk) + 3, "text-anchor": "end", "font-size": "10", fill: "currentColor", opacity: "0.75" }});
      yl.textContent = tk.toFixed(1);
      svg.appendChild(yl);
      const xl = svgEl("text", {{ x: xP(tk), y: H - 8, "text-anchor": "middle", "font-size": "10", fill: "currentColor", opacity: "0.75" }});
      xl.textContent = tk.toFixed(1);
      svg.appendChild(xl);
    }});
    svg.appendChild(svgEl("line", {{ x1: xP(0), y1: yP(0), x2: xP(1), y2: yP(1), stroke: "currentColor", "stroke-dasharray": "4 4", opacity: "0.4" }}));

    const cols = ["#087d73", "#0f4c5c", "#d97706"];
    MODELS.forEach((mod, k) => {{
      const fpr = Array.isArray(mod.fpr) && mod.fpr.length ? mod.fpr : [0, 1 - mod.spec, 1];
      const tpr = Array.isArray(mod.tpr) && mod.tpr.length ? mod.tpr : [0, mod.sens, 1];
      const d = fpr.map((x, j) => (j === 0 ? "M" : "L") + xP(x).toFixed(1) + " " + yP(tpr[j]).toFixed(1)).join(" ");
      svg.appendChild(svgEl("path", {{ d: d, fill: "none", stroke: cols[k % cols.length], "stroke-width": k === idx ? "2.8" : "1.5", opacity: k === idx ? "1" : "0.35" }}));
    }});
    const dot = svgEl("circle", {{ cx: xP(1 - spec), cy: yP(sens), r: "6", fill: "#d97706", stroke: "#ffffff", "stroke-width": "1.8" }});
    dot.addEventListener("mousemove", (e) => showTooltip(e, [m.name + " @ thr=" + thr.toFixed(2), "TPR (Sens): " + sens.toFixed(3), "FPR: " + (1 - spec).toFixed(3)]));
    dot.addEventListener("mouseleave", hideTooltip);
    svg.appendChild(dot);
    rocSvgBox.appendChild(svg);
  }}
  rocModelSelect.addEventListener("change", renderRocSim);
  rocThreshold.addEventListener("input", renderRocSim);
  renderRocSim();

  /* Interactive SNR Chart */
  const snrSvgBox = document.getElementById("snrSvgBox");
  const snrMetricBtns = Array.from(document.querySelectorAll(".snr-metric-btn"));
  let snrMetric = "roc_auc";
  function renderSnrSvg() {{
    snrSvgBox.textContent = "";
    if (!SNR_ROWS.length) return;
    const isAuc = snrMetric === "roc_auc";
    const snrs = Array.from(new Set(SNR_ROWS.map((r) => r.snr_db))).sort((a, b) => b - a);
    const W = 460, H = 220, padL = 44, padR = 20, padT = 24, padB = 30;
    const pw = W - padL - padR, ph = H - padT - padB;
    const yMin = isAuc ? 0.45 : 0.0, yMax = 1.02;
    const xP = (s) => snrs.length <= 1 ? padL + pw / 2 : padL + (snrs.indexOf(s) / (snrs.length - 1)) * pw;
    const yP = (v) => padT + (1 - (Math.max(yMin, Math.min(yMax, v)) - yMin) / (yMax - yMin)) * ph;
    const svg = svgEl("svg", {{ viewBox: "0 0 " + W + " " + H, role: "img", "aria-label": "SNR degradation chart" }});

    (isAuc ? [0.5, 0.75, 1.0] : [0.0, 0.5, 1.0]).forEach((tk) => {{
      svg.appendChild(svgEl("line", {{ x1: padL, y1: yP(tk), x2: W - padR, y2: yP(tk), stroke: "currentColor", opacity: tk === 0.5 && isAuc ? "0.4" : "0.14", "stroke-dasharray": tk === 0.5 && isAuc ? "4 4" : "" }}));
      const yl = svgEl("text", {{ x: padL - 6, y: yP(tk) + 3, "text-anchor": "end", "font-size": "10", fill: "currentColor", opacity: "0.75" }});
      yl.textContent = tk.toFixed(2);
      svg.appendChild(yl);
    }});
    snrs.forEach((s) => {{
      const xl = svgEl("text", {{ x: xP(s), y: H - 8, "text-anchor": "middle", "font-size": "11", fill: "currentColor" }});
      xl.textContent = s + " dB";
      svg.appendChild(xl);
    }});
    const pal = {{ "Raw Noisy": "#d97706", "AfroVoice-Cog Denoised": "#087d73" }};
    Array.from(new Set(SNR_ROWS.map((r) => r.pipeline))).forEach((pName, idx) => {{
      const pts = SNR_ROWS.filter((r) => r.pipeline === pName).sort((a, b) => b.snr_db - a.snr_db);
      const col = pal[pName] || (idx === 0 ? "#d97706" : "#087d73");
      const d = pts.map((pt, j) => (j === 0 ? "M" : "L") + xP(pt.snr_db).toFixed(1) + " " + yP(isAuc ? pt.roc_auc : pt.f1).toFixed(1)).join(" ");
      svg.appendChild(svgEl("path", {{ d: d, fill: "none", stroke: col, "stroke-width": "2.6" }}));
      pts.forEach((pt) => {{
        const c = svgEl("circle", {{ cx: xP(pt.snr_db), cy: yP(isAuc ? pt.roc_auc : pt.f1), r: "5.5", fill: col, stroke: "#ffffff", "stroke-width": "1.5", style: "cursor:pointer" }});
        c.addEventListener("mousemove", (e) => showTooltip(e, [pName + " @ " + pt.snr_db + " dB", "ROC-AUC: " + pt.roc_auc.toFixed(4), "F1: " + pt.f1.toFixed(4)]));
        c.addEventListener("mouseleave", hideTooltip);
        svg.appendChild(c);
      }});
      const lx = padL + idx * 170;
      svg.appendChild(svgEl("rect", {{ x: lx, y: 4, width: 10, height: 10, rx: 2, fill: col }}));
      const lt = svgEl("text", {{ x: lx + 15, y: 13, "font-size": "10.5", fill: "currentColor" }});
      lt.textContent = pName;
      svg.appendChild(lt);
    }});
    snrSvgBox.appendChild(svg);
  }}
  snrMetricBtns.forEach((b) => {{
    b.addEventListener("click", () => {{
      snrMetric = b.dataset.metric || "roc_auc";
      snrMetricBtns.forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
      renderSnrSvg();
    }});
  }});
  renderSnrSvg();

  /* CV Summary Table & 36-Biomarker Filter Table */
  const cvTbody = document.getElementById("cvMetricsTbody");
  MODELS.forEach((m) => {{
    const tr = document.createElement("tr");
    [m.name, m.auc.toFixed(3), m.acc.toFixed(3), m.sens.toFixed(3), m.spec.toFixed(3), m.f1.toFixed(3)].forEach((v, i) => {{
      const td = document.createElement("td");
      if (i > 0) td.className = "font-mono";
      else td.style.fontWeight = "600";
      td.textContent = v;
      tr.appendChild(td);
    }});
    cvTbody.appendChild(tr);
  }});

  const impSearch = document.getElementById("impSearch");
  const impDomain = document.getElementById("impDomain");
  const impTableBox = document.getElementById("impTableBox");
  function renderImpTable() {{
    impTableBox.textContent = "";
    const q = (impSearch.value || "").trim().toLowerCase();
    const dom = impDomain.value || "all";
    const rows = IMP_ROWS.filter((r) => (dom === "all" || r.domain === dom) && (!q || r.feature.toLowerCase().includes(q)));
    const tbl = document.createElement("table");
    tbl.className = "av-table";
    tbl.style.minWidth = "420px";
    const tb = document.createElement("tbody");
    rows.forEach((r) => {{
      const tr = document.createElement("tr");
      [r.feature, r.domain, r.importance.toFixed(4)].forEach((v, i) => {{
        const td = document.createElement("td");
        if (i !== 1) td.className = "font-mono";
        td.textContent = v;
        tr.appendChild(td);
      }});
      tb.appendChild(tr);
    }});
    tbl.appendChild(tb);
    impTableBox.appendChild(tbl);
  }}
  impSearch.addEventListener("input", renderImpTable);
  impDomain.addEventListener("change", renderImpTable);
  renderImpTable();

  /* ---------- Matplotlib Lightbox ---------- */
  const figDialog = document.getElementById("figDialog");
  const figDialogTitle = document.getElementById("figDialogTitle");
  const figDialogImg = document.getElementById("figDialogImg");
  const figDialogCaption = document.getElementById("figDialogCaption");
  const figDialogDownload = document.getElementById("figDialogDownload");
  document.querySelectorAll(".fig-trigger").forEach((btn) => {{
    btn.addEventListener("click", () => {{
      const fig = FIGURES.find((f) => f.id === btn.dataset.figId);
      if (!fig || !fig.src) return;
      figDialogTitle.textContent = fig.title;
      figDialogImg.src = fig.src;
      figDialogImg.alt = fig.alt;
      figDialogCaption.textContent = fig.caption;
      figDialogDownload.href = fig.src;
      figDialogDownload.download = "afrovoice_" + fig.id + ".png";
      if (typeof figDialog.showModal === "function") figDialog.showModal();
      else figDialog.setAttribute("open", "");
    }});
  }});
  document.getElementById("figDialogClose").addEventListener("click", () => {{
    if (typeof figDialog.close === "function") figDialog.close();
    else figDialog.removeAttribute("open");
  }});
  figDialog.addEventListener("click", (e) => {{
    if (e.target === figDialog && typeof figDialog.close === "function") figDialog.close();
  }});

  /* ---------- CSV Export (Exact App.tsx exportRecords + 36-Biomarker Matrix Export) ---------- */
  function triggerCsvDownload(filename, csvText) {{
    const url = URL.createObjectURL(new Blob([csvText], {{ type: "text/csv;charset=utf-8" }}));
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.click();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  }}
  document.getElementById("downloadCohortCsvBtn").addEventListener("click", () => {{
    const filtered = getFilteredRows();
    const lines = ["task_id,speech_task,language_group,snr_db,idea_status"].concat(
      filtered.map((r) => [r.id, r.task, r.group, r.snr, r.status].join(","))
    );
    triggerCsvDownload("afrovoice-cog-demo-cohorts.csv", lines.join("\\n"));
  }});
  document.getElementById("downloadSyntheticCsvBtn").addEventListener("click", () => {{
    if (!FEAT_ROWS.length) return;
    const cols = ["participant_id", "label", "language", "idea_score"].concat(FEATURE_NAMES);
    const lines = [cols.join(",")].concat(
      FEAT_ROWS.map((r) => cols.map((c) => r[c] != null ? r[c] : "").join(","))
    );
    triggerCsvDownload("afrovoice-cog-36-biomarkers-n120.csv", lines.join("\\n"));
  }});

  /* Initial Render */
  renderWorkspace();
}})();
</script>
</body>
</html>
"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html, encoding="utf-8")
    return out_path
