"""Command-line interface for AfroVoice-Cog."""

from __future__ import annotations

import argparse
import functools
import json
import socket
import sys
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .config import AudioConfig, IDEAScreenConfig, NoiseProfileConfig

LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})

HEALTH_GUIDANCE_SCOPE: dict[str, object] = {
    "status": "scoped_offline_audio_prototype",
    "google_health_api_applicable": False,
    "android_health_connect_applicable": False,
    "rationale": (
        "AfroVoice-Cog remains scoped as an offline Python audio-prosody research pipeline and "
        "standalone HTML screening prototype. Google Health API covers wearable/Fitbit-synced "
        "wellness data types and provides no raw speech waveforms or acoustic prosodic biomarkers. "
        "Android Health Connect is an Android on-device Kotlin/Jetpack IPC SDK for wellness "
        "records and experimental FHIR R4 MedicalRecords; if later deployed inside an "
        "ethics-approved Android clinical app, derived non-audio screening summaries (e.g., IDEA "
        "score or acoustic risk score) could optionally map to downstream FHIR R4 Observation records."
    ),
    "references": [
        "https://developers.google.com/health",
        "https://developers.google.com/health/data-types",
        "https://developer.android.com/health-and-fitness/health-connect",
        "https://developer.android.com/health-and-fitness/health-connect/data-types",
        "https://developer.android.com/health-and-fitness/health-connect/architecture",
        "https://developer.android.com/health-and-fitness/health-connect/medical-records",
    ],
}


def _validate_output_dir(output_dir: Path) -> None:
    if output_dir.exists() and not output_dir.is_dir():
        raise ValueError(f"Output path exists and is not a directory: {output_dir}")


def _cmd_demo(args: argparse.Namespace) -> None:
    if args.n_subjects < 14:
        raise ValueError(
            f"--n-subjects must be >= 14 for stratified 5-fold CV with 5-fold calibration "
            f"(got {args.n_subjects})."
        )
    out_dir = Path(args.output_dir)
    _validate_output_dir(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    from .demo_app import build_offline_html_demo
    from .evaluate import build_feature_table, evaluate_models_cv, evaluate_snr_robustness
    from .features import FEATURE_NAMES
    from .plots import (
        plot_feature_importance,
        plot_roc_comparison,
        plot_snr_robustness,
        plot_waveform_vad,
    )
    from .preprocess import detect_voice_activity, preprocess_audio
    from .synthetic import generate_synthetic_cohort

    audio_cfg = AudioConfig()
    noise_cfg = NoiseProfileConfig()

    print(f"[AfroVoice-Cog] Generating synthetic prosody cohort (N={args.n_subjects})...")
    records = generate_synthetic_cohort(n_subjects=args.n_subjects, seed=args.seed)
    feat_df = build_feature_table(records, cfg=audio_cfg, denoise=True)
    feat_df.to_csv(out_dir / "synthetic_features.csv", index=False)

    print("[AfroVoice-Cog] Running stratified 5-fold cross-validation (SVM & XGBoost)...")
    cv_results, imp_df = evaluate_models_cv(feat_df, n_splits=5, random_state=args.seed)
    imp_df.to_csv(out_dir / "feature_importance.csv", index=False)

    print("[AfroVoice-Cog] Running smartphone SNR noise robustness benchmark (20/10/5 dB)...")
    snr_df = evaluate_snr_robustness(records, noise_cfg=noise_cfg, audio_cfg=audio_cfg, random_state=args.seed)
    snr_df.to_csv(out_dir / "snr_robustness.csv", index=False)

    # Save figures
    roc_title = (
        f"AfroVoice-Cog: Stratified 5-Fold ROC Comparison\n"
        f"(Synthetic Prosody Benchmark, N = {args.n_subjects})"
    )
    roc_png = plot_roc_comparison(cv_results, out_dir / "roc_comparison.png", title=roc_title)
    imp_png = plot_feature_importance(imp_df, out_dir / "feature_importance.png")
    snr_png = plot_snr_robustness(snr_df, out_dir / "snr_robustness.png")
    sample_rec = records[-1]
    sample_clean, sample_sr = preprocess_audio(sample_rec.signal, sample_rec.sr, cfg=audio_cfg, denoise=True)
    vad_png = plot_waveform_vad(
        sample_clean,
        sample_sr,
        f"Sample {sample_rec.participant_id} (Early Impairment)",
        out_dir / "sample_waveform_vad.png",
        cfg=audio_cfg,
    )

    provenance = {
        "is_synthetic": True,
        "n_subjects": int(args.n_subjects),
        "seed": int(args.seed),
        "cohort_description": (
            "Physiologically grounded synthetic prosody cohort (50% Control, 50% Early Cognitive Impairment); "
            "not real ADReSSo/clinical speech."
        ),
        "disclaimer": "Research proof-of-concept only. Not a clinical diagnostic device.",
    }

    # Save summary JSON
    summary = {
        "dataset": f"Synthetic prosody cohort (N={args.n_subjects})",
        "note": "DementiaBank/ADReSSo requires TalkBank login; use `afrovoice-cog train --data-dir` for real audio.",
        "n_features": len(FEATURE_NAMES),
        "cv_results": [
            {
                "name": r.name,
                "roc_auc": round(r.auc, 4),
                "accuracy": round(r.accuracy, 4),
                "sensitivity": round(r.sensitivity, 4),
                "specificity": round(r.specificity, 4),
                "f1": round(r.f1, 4),
            }
            for r in cv_results
        ],
        "top_features": imp_df.head(8).to_dict(orient="records"),
        "snr_robustness": snr_df.to_dict(orient="records"),
        "provenance": provenance,
        "health_guidance_scope": HEALTH_GUIDANCE_SCOPE,
    }
    (out_dir / "benchmark_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # Downsample real denoised waveform envelope for fast interactive zoom/pan in browser
    n_bins = min(480, max(64, sample_clean.size // 32))
    bin_edges = [int(i * sample_clean.size / n_bins) for i in range(n_bins + 1)]
    env_min = [round(float(sample_clean[bin_edges[i]:bin_edges[i + 1]].min()), 4) for i in range(n_bins) if bin_edges[i + 1] > bin_edges[i]]
    env_max = [round(float(sample_clean[bin_edges[i]:bin_edges[i + 1]].max()), 4) for i in range(n_bins) if bin_edges[i + 1] > bin_edges[i]]
    vad_segs = detect_voice_activity(sample_clean, sample_sr, cfg=audio_cfg)
    waveform_payload = {
        "participant_id": str(sample_rec.participant_id),
        "label": "Early Impairment" if int(sample_rec.label) == 1 else "Control",
        "language": str(sample_rec.language),
        "duration_s": round(float(sample_clean.size / max(sample_sr, 1)), 3),
        "sr": int(sample_sr),
        "env_min": env_min,
        "env_max": env_max,
        "segments": [[round(float(s), 3), round(float(e), 3), bool(v)] for s, e, v in vad_segs],
    }

    # Build standalone offline HTML demo
    imp_rows = imp_df.to_dict(orient="records")
    snr_rows = snr_df.to_dict(orient="records")
    feat_rows = feat_df.to_dict(orient="records")
    metadata = {
        "dataset": summary["dataset"],
        "n_subjects": int(args.n_subjects),
        "seed": int(args.seed),
        "n_features": len(FEATURE_NAMES),
        "provenance": provenance,
        "health_guidance_scope": HEALTH_GUIDANCE_SCOPE,
    }
    html_path = build_offline_html_demo(
        out_dir / "afrovoice_cog_demo.html",
        results=cv_results,
        snr_rows=snr_rows,
        roc_png=roc_png,
        imp_png=imp_png,
        snr_png=snr_png,
        vad_png=vad_png,
        imp_rows=imp_rows,
        metadata=metadata,
        feat_rows=feat_rows,
        waveform_payload=waveform_payload,
    )
    print(f"[AfroVoice-Cog] Demo complete. Outputs saved to: {out_dir}")
    print(f"[AfroVoice-Cog] Offline interactive demo: {html_path}")
    for r in cv_results:
        print(f"  {r.name:18s} | AUC={r.auc:.3f} | Acc={r.accuracy:.3f} | Sens={r.sensitivity:.3f} | Spec={r.specificity:.3f} | F1={r.f1:.3f}")


def _cmd_train(args: argparse.Namespace) -> None:
    data_dir = Path(args.data_dir)
    if not data_dir.is_dir():
        raise FileNotFoundError(f"ADReSSo data directory not found: {data_dir}")
    if args.metadata_csv is not None and not Path(args.metadata_csv).is_file():
        raise FileNotFoundError(f"Metadata CSV not found: {args.metadata_csv}")

    out_dir = Path(args.output_dir)
    _validate_output_dir(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    from .evaluate import build_feature_table, evaluate_models_cv
    from .loaders import load_adresso_cohort
    from .plots import plot_feature_importance, plot_roc_comparison

    records = load_adresso_cohort(data_dir, metadata_csv=args.metadata_csv)
    feat_df = build_feature_table(records)
    feat_df.to_csv(out_dir / "adresso_features.csv", index=False)
    cv_results, imp_df = evaluate_models_cv(feat_df, n_splits=5)
    imp_df.to_csv(out_dir / "adresso_feature_importance.csv", index=False)
    plot_roc_comparison(
        cv_results,
        out_dir / "adresso_roc_comparison.png",
        title="AfroVoice-Cog: Stratified 5-Fold ROC Comparison (ADReSSo)",
    )
    plot_feature_importance(imp_df, out_dir / "adresso_feature_importance.png")
    print(f"[AfroVoice-Cog] Trained on {len(records)} ADReSSo recordings. Results saved to {out_dir}.")


def _cmd_score(args: argparse.Namespace) -> None:
    idea_cfg = IDEAScreenConfig()
    if args.idea_score is not None:
        idea_cfg.classify(args.idea_score)

    wav_path = Path(args.wav)
    if not wav_path.is_file():
        raise FileNotFoundError(f"WAV file not found: {wav_path}")

    import numpy as np
    import pandas as pd

    from .evaluate import build_feature_table, compute_zscore_profile, fuse_with_idea_screen
    from .features import FEATURE_NAMES, extract_features
    from .models import build_models
    from .preprocess import preprocess_recording
    from .synthetic import generate_synthetic_cohort

    audio_cfg = AudioConfig()
    clean, sr = preprocess_recording(wav_path, cfg=audio_cfg, denoise=True)
    feats = extract_features(clean, sr, cfg=audio_cfg)

    # Reuse cached N=120 (seed=42) synthetic feature matrix when present; otherwise synthesize on the fly
    cached_csv = Path(__file__).resolve().parents[2] / "outputs" / "synthetic_features.csv"
    ref_df = None
    if cached_csv.is_file():
        try:
            cand = pd.read_csv(cached_csv)
            if len(cand) == 120 and {"label", *FEATURE_NAMES}.issubset(cand.columns):
                ref_df = cand
        except Exception:
            ref_df = None
    if ref_df is None:
        records = generate_synthetic_cohort(n_subjects=120, seed=42)
        ref_df = build_feature_table(records, cfg=audio_cfg, denoise=True)
    X_ref = np.nan_to_num(ref_df[list(FEATURE_NAMES)].to_numpy(dtype=np.float64))
    y_ref = ref_df["label"].to_numpy(dtype=int)
    model = build_models(random_state=42)["SVM (RBF)"]
    model.fit(X_ref, y_ref)

    x_sample = np.nan_to_num(np.array([[feats[k] for k in FEATURE_NAMES]], dtype=np.float64))
    prob = float(model.predict_proba(x_sample)[0, 1])
    triage = fuse_with_idea_screen(prob, args.idea_score, idea_cfg)
    z_df = compute_zscore_profile(feats, ref_df[ref_df["label"] == 0], top_n=6)

    payload = {
        "wav": str(wav_path),
        "triage": triage,
        "top_deviations": z_df.to_dict(orient="records"),
        "provenance": {
            "reference_model": "SVM (RBF) calibrated on synthetic prosody cohort (N=120, seed=42)",
            "is_synthetic_reference": True,
        },
        "disclaimer": "Research proof-of-concept only. Not a clinical diagnostic device.",
    }
    print(json.dumps(payload, indent=2))


class _DemoHTTPRequestHandler(SimpleHTTPRequestHandler):
    """Serve static demo outputs with default root mapping, favicon 204, and nosniff header."""

    def __init__(self, *args: object, directory: str, **kwargs: object) -> None:
        super().__init__(*args, directory=directory, **kwargs)  # type: ignore[arg-type]

    def end_headers(self) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        super().end_headers()

    def _handle_special_routes(self) -> bool:
        req_path = self.path.split("?", 1)[0]
        if req_path in ("", "/"):
            self.path = "/afrovoice_cog_demo.html"
            return False
        if req_path == "/favicon.ico":
            favicon_path = Path(self.directory) / "favicon.ico"
            if not favicon_path.is_file():
                self.send_response(204)
                self.send_header("Content-Length", "0")
                self.end_headers()
                return True
        return False

    def do_GET(self) -> None:
        if self._handle_special_routes():
            return
        super().do_GET()

    def do_HEAD(self) -> None:
        if self._handle_special_routes():
            return
        super().do_HEAD()


class _LoopbackHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True

    def __init__(
        self,
        server_address: tuple[str, int],
        RequestHandlerClass: type[SimpleHTTPRequestHandler],
        *,
        use_ipv6: bool = False,
    ) -> None:
        if use_ipv6:
            self.address_family = socket.AF_INET6
        super().__init__(server_address, RequestHandlerClass)


def _cmd_serve(args: argparse.Namespace) -> None:
    if args.host not in LOOPBACK_HOSTS:
        raise ValueError(
            f"Refusing to bind non-loopback host {args.host!r}; allowed loopback hosts: {sorted(LOOPBACK_HOSTS)}."
        )
    if not (0 <= args.port <= 65535):
        raise ValueError(f"Port must be in [0, 65535], got {args.port}.")

    out_dir = Path(args.output_dir)
    if not out_dir.is_dir():
        raise FileNotFoundError(f"Output directory not found: {out_dir}")
    demo_html = out_dir / "afrovoice_cog_demo.html"
    if not demo_html.is_file():
        raise FileNotFoundError(
            f"Demo HTML not found at {demo_html}. Run `afrovoice-cog demo --output-dir {out_dir}` first."
        )

    handler = functools.partial(_DemoHTTPRequestHandler, directory=str(out_dir.resolve()))
    server = _LoopbackHTTPServer((args.host, args.port), handler, use_ipv6=(args.host == "::1"))
    host_display = f"[{args.host}]" if ":" in args.host else args.host
    url = f"http://{host_display}:{server.server_port}/afrovoice_cog_demo.html"
    print(f"[AfroVoice-Cog] Serving {out_dir.resolve()} at {url}", flush=True)
    if args.open:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[AfroVoice-Cog] Server stopped.", flush=True)
    finally:
        server.server_close()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="afrovoice-cog", description="AfroVoice-Cog acoustic biomarker pipeline.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_demo = sub.add_parser("demo", help="Run reproducible synthetic benchmark, plots, and offline HTML demo.")
    p_demo.add_argument("--output-dir", default="outputs", help="Directory for outputs.")
    p_demo.add_argument("--n-subjects", type=int, default=120, help="Number of synthetic subjects (>= 14).")
    p_demo.add_argument("--seed", type=int, default=42, help="Random seed.")
    p_demo.set_defaults(func=_cmd_demo)

    p_train = sub.add_parser("train", help="Train on authorized local ADReSSo audio (ad/ and cn/ folders).")
    p_train.add_argument("--data-dir", required=True, help="Path containing ad/ and cn/ WAV subdirectories.")
    p_train.add_argument("--metadata-csv", default=None, help="Optional ADReSSo metadata CSV with MMSE.")
    p_train.add_argument("--output-dir", default="outputs_adresso", help="Directory for outputs.")
    p_train.set_defaults(func=_cmd_train)

    p_score = sub.add_parser("score", help="Score a single smartphone WAV recording.")
    p_score.add_argument("--wav", required=True, help="Path to WAV file.")
    p_score.add_argument("--idea-score", type=int, default=None, help="Optional IDEA cognitive screen score (0-15).")
    p_score.set_defaults(func=_cmd_score)

    p_serve = sub.add_parser("serve", help="Serve generated outputs locally over loopback HTTP.")
    p_serve.add_argument("--output-dir", default="outputs", help="Directory containing afrovoice_cog_demo.html.")
    p_serve.add_argument("--host", default="127.0.0.1", help="Loopback bind host (127.0.0.1, localhost, or ::1).")
    p_serve.add_argument("--port", type=int, default=8000, help="TCP port (0 for ephemeral port).")
    p_serve.add_argument("--open", action="store_true", help="Open demo URL in default web browser.")
    p_serve.set_defaults(func=_cmd_serve)
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    try:
        args.func(args)
    except (FileNotFoundError, ValueError, TypeError, RuntimeError, OSError) as exc:
        print(f"[AfroVoice-Cog] Error: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
