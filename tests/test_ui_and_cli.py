"""Black-box CLI validation, serve subcommand, and upgraded offline HTML UI tests."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np
import pytest

from afrovoice_cog.demo_app import build_offline_html_demo
from afrovoice_cog.evaluate import CVResult
from afrovoice_cog.features import FEATURE_NAMES
from afrovoice_cog.preprocess import save_wav

REPO_ROOT = Path(__file__).resolve().parents[1]


def _run_cli(*args: str, timeout: float = 30.0) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    src_path = str(REPO_ROOT / "src")
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{src_path}{os.pathsep}{existing}" if existing else src_path
    return subprocess.run(
        [sys.executable, "-m", "afrovoice_cog.cli", *args],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        timeout=timeout,
    )


# ---------------------------------------------------------------------------
# 1. CLI exit codes & fast input validation
# ---------------------------------------------------------------------------


def test_cli_demo_rejects_small_cohort_and_file_output_dir(tmp_path: Path) -> None:
    res = _run_cli("demo", "--n-subjects", "12", "--output-dir", str(tmp_path / "out"))
    assert res.returncode in (1, 2)
    assert "Traceback" not in res.stderr
    assert res.stderr.strip() != ""

    existing_file = tmp_path / "not_a_dir.txt"
    existing_file.write_text("x", encoding="utf-8")
    res_file = _run_cli("demo", "--output-dir", str(existing_file))
    assert res_file.returncode in (1, 2)
    assert "Traceback" not in res_file.stderr


def test_cli_score_fails_fast_on_missing_wav_and_bad_idea_score(tmp_path: Path) -> None:
    t0 = time.monotonic()
    res_missing = _run_cli("score", "--wav", str(tmp_path / "missing.wav"))
    elapsed_missing = time.monotonic() - t0
    assert res_missing.returncode != 0
    assert elapsed_missing < 5.0
    assert "Traceback" not in res_missing.stderr

    wav_path = tmp_path / "valid.wav"
    t = np.linspace(0, 1.5, 24000, endpoint=False)
    save_wav(wav_path, 0.2 * np.sin(2 * np.pi * 175.0 * t), sr=16000)

    # Must validate --idea-score BEFORE fitting the N=120 synthetic reference model
    t1 = time.monotonic()
    res_bad_idea = _run_cli("score", "--wav", str(wav_path), "--idea-score", "99")
    elapsed_bad_idea = time.monotonic() - t1
    assert res_bad_idea.returncode != 0
    assert elapsed_bad_idea < 5.0
    assert "Traceback" not in res_bad_idea.stderr


def test_cli_score_valid_wav_outputs_json_with_provenance(tmp_path: Path) -> None:
    wav_path = tmp_path / "sample.wav"
    t = np.linspace(0, 2.0, 32000, endpoint=False)
    save_wav(wav_path, 0.25 * np.sin(2 * np.pi * 180.0 * t), sr=16000)

    res = _run_cli("score", "--wav", str(wav_path), "--idea-score", "6", timeout=60.0)
    assert res.returncode == 0, res.stderr
    payload = json.loads(res.stdout)
    assert "triage" in payload
    assert payload["triage"]["idea_score"] == 6
    assert payload["triage"]["idea_band"] == "high_risk"
    assert "top_deviations" in payload
    assert "provenance" in payload or "disclaimer" in payload


def test_cli_train_rejects_missing_dir_and_missing_metadata(tmp_path: Path) -> None:
    res_dir = _run_cli("train", "--data-dir", str(tmp_path / "nope"))
    assert res_dir.returncode != 0
    assert "Traceback" not in res_dir.stderr

    root = tmp_path / "adresso"
    (root / "ad").mkdir(parents=True)
    (root / "cn").mkdir(parents=True)
    t = np.linspace(0, 1.0, 16000, endpoint=False)
    save_wav(root / "ad" / "a1.wav", 0.2 * np.sin(2 * np.pi * 180 * t), 16000)
    save_wav(root / "cn" / "c1.wav", 0.2 * np.sin(2 * np.pi * 180 * t), 16000)

    res_meta = _run_cli(
        "train",
        "--data-dir",
        str(root),
        "--metadata-csv",
        str(tmp_path / "missing_meta.csv"),
        "--output-dir",
        str(tmp_path / "out"),
    )
    assert res_meta.returncode != 0
    assert "Traceback" not in res_meta.stderr


def test_cli_serve_validation_and_loopback_serving(tmp_path: Path) -> None:
    # Missing output directory
    res_missing = _run_cli("serve", "--output-dir", str(tmp_path / "no_out"))
    assert res_missing.returncode != 0
    assert "Traceback" not in res_missing.stderr

    # Directory without afrovoice_cog_demo.html
    empty_out = tmp_path / "empty_out"
    empty_out.mkdir()
    res_no_html = _run_cli("serve", "--output-dir", str(empty_out))
    assert res_no_html.returncode != 0
    assert "Traceback" not in res_no_html.stderr

    # Non-loopback host rejected
    (empty_out / "afrovoice_cog_demo.html").write_text("<html><body>AfroVoice-Cog</body></html>", encoding="utf-8")
    res_host = _run_cli("serve", "--output-dir", str(empty_out), "--host", "0.0.0.0")
    assert res_host.returncode != 0
    assert "Traceback" not in res_host.stderr

    # Ephemeral port loopback serve
    env = os.environ.copy()
    src_path = str(REPO_ROOT / "src")
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{src_path}{os.pathsep}{existing}" if existing else src_path
    proc = subprocess.Popen(
        [
            sys.executable,
            "-u",
            "-m",
            "afrovoice_cog.cli",
            "serve",
            "--output-dir",
            str(empty_out),
            "--host",
            "127.0.0.1",
            "--port",
            "0",
        ],
        cwd=str(REPO_ROOT),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        port: str | None = None
        url = None
        deadline = time.monotonic() + 10.0
        assert proc.stdout is not None
        while time.monotonic() < deadline:
            line = proc.stdout.readline()
            if not line:
                if proc.poll() is not None:
                    break
                continue
            m = re.search(r"http://127\.0\.0\.1:(\d+)", line)
            if m:
                port = m.group(1)
                url = f"http://127.0.0.1:{port}/afrovoice_cog_demo.html"
                break
        assert url is not None and port is not None, (
            f"serve did not print loopback URL; stderr={proc.stderr.read() if proc.stderr else ''}"
        )

        with urllib.request.urlopen(url, timeout=5.0) as resp:
            assert resp.status == 200
            assert resp.headers.get("X-Content-Type-Options") == "nosniff"
            body = resp.read().decode("utf-8")
            assert "AfroVoice-Cog" in body

        with urllib.request.urlopen(f"http://127.0.0.1:{port}/favicon.ico", timeout=5.0) as fav_resp:
            assert fav_resp.status == 204 or fav_resp.status < 400
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5.0)
        except subprocess.TimeoutExpired:
            proc.kill()


# ---------------------------------------------------------------------------
# 2. Upgraded HTML UI structure, escaping, placeholders & R3 docs
# ---------------------------------------------------------------------------


def _sample_cv_results() -> list[CVResult]:
    fpr = np.array([0.0, 0.0, 1.0])
    tpr = np.array([0.0, 1.0, 1.0])
    y_true = np.array([0, 1])
    y_prob = np.array([0.1, 0.9])
    return [
        CVResult("SVM (RBF)", 1.0, 1.0, 1.0, 1.0, 1.0, fpr, tpr, y_true, y_prob),
        CVResult("SVM (Linear)", 1.0, 1.0, 1.0, 1.0, 1.0, fpr, tpr, y_true, y_prob),
        CVResult("XGBoost", 1.0, 0.9833, 1.0, 0.9667, 0.9836, fpr, tpr, y_true, y_prob),
    ]


def test_upgraded_html_ui_landmarks_offline_security_and_r3(tmp_path: Path) -> None:
    png = tmp_path / "chart.png"
    png.write_bytes(b"\x89PNG\r\n\x1a\n")

    snr_rows = [
        {"snr_db": 20.0, "denoised": False, "pipeline": "Raw Noisy", "roc_auc": 0.6297, "f1": 0.42},
        {"snr_db": 20.0, "denoised": True, "pipeline": "AfroVoice-Cog Denoised", "roc_auc": 0.6261, "f1": 0.40},
        {"snr_db": 10.0, "denoised": False, "pipeline": "Raw Noisy", "roc_auc": 0.5000, "f1": 0.0},
        {"snr_db": 10.0, "denoised": True, "pipeline": "AfroVoice-Cog Denoised", "roc_auc": 0.5000, "f1": 0.0},
        {"snr_db": 5.0, "denoised": False, "pipeline": "Raw Noisy", "roc_auc": 0.5000, "f1": 0.0},
        {"snr_db": 5.0, "denoised": True, "pipeline": "AfroVoice-Cog Denoised", "roc_auc": 0.5000, "f1": 0.0},
    ]
    imp_rows = [{"feature": name, "importance": 0.0} for name in FEATURE_NAMES]
    metadata = {
        "dataset": "Synthetic prosody cohort (N=120)",
        "xss_probe": "</script><!--breakout-->",
    }

    html_path = build_offline_html_demo(
        tmp_path / "demo.html",
        results=_sample_cv_results(),
        snr_rows=snr_rows,
        roc_png=png,
        imp_png=png,
        snr_png=png,
        vad_png=png,
        imp_rows=imp_rows,
        metadata=metadata,
    )
    html = html_path.read_text(encoding="utf-8")

    # Semantic landmarks & ARIA
    for token in (
        "<header",
        "<nav",
        'role="tablist"',
        'role="tab"',
        "<main",
        'role="tabpanel"',
        "<footer",
        "<dialog",
        'id="themeToggle"',
        "prefers-color-scheme",
        "prefers-reduced-motion",
    ):
        assert token in html, f"Missing expected UI landmark/token: {token}"

    # Zero external CDN scripts/stylesheets, and inline data:image/* favicon present
    assert not re.search(r'<script[^>]+src=["\']https?://', html, flags=re.IGNORECASE)
    assert not re.search(r'<link[^>]+href=["\']https?://', html, flags=re.IGNORECASE)
    icon_links = [
        tag
        for tag in re.findall(r"<link\b[^>]*>", html, flags=re.IGNORECASE)
        if re.search(r'\brel=["\']icon["\']', tag, flags=re.IGNORECASE)
    ]
    assert icon_links, "Missing <link rel=\"icon\"> tag"
    assert any(re.search(r'\bhref=["\']data:image/', tag, flags=re.IGNORECASE) for tag in icon_links)

    # Deprecated Web Audio API must not be used
    assert "createScriptProcessor" not in html

    # Embedded JSON data & HTML5 script breakout escaping (< escaped as \u003c)
    assert "0.6297" in html
    assert "pause_to_speech_ratio" in html
    assert "</script><!--breakout-->" not in html
    assert r"\u003c/script" in html
    assert r"\u003c!--breakout--" in html

    # R3 Google Health Developer canonical URLs & non-clinical disclaimer
    assert "https://developers.google.com/health" in html
    assert "https://developer.android.com/health-and-fitness/health-connect" in html
    assert "not a clinical diagnostic" in html.lower() or "non-clinical" in html.lower()


def test_html_ui_missing_png_fallback_and_empty_optional_rows(tmp_path: Path) -> None:
    missing_png = tmp_path / "does_not_exist.png"
    html_path = build_offline_html_demo(
        tmp_path / "fallback_demo.html",
        results=_sample_cv_results(),
        snr_rows=[],
        roc_png=missing_png,
        imp_png=missing_png,
        snr_png=missing_png,
        vad_png=missing_png,
        imp_rows=None,
        metadata=None,
    )
    html = html_path.read_text(encoding="utf-8")
    assert 'src=""' not in html
    assert not re.search(r'<img\b[^>]*\bsrc=["\']\s*["\']', html, flags=re.IGNORECASE)
    # Any <img> rendered must use a valid data:image/* URI; otherwise a placeholder must appear
    for img_tag in re.findall(r"<img\b[^>]*>", html, flags=re.IGNORECASE):
        assert re.search(r'\bsrc=["\']data:image/', img_tag, flags=re.IGNORECASE), img_tag
    assert (
        "data:image/svg+xml" in html
        or "<svg" in html
        or "unavailable" in html.lower()
        or "missing" in html.lower()
    )
