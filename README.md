# AfroVoice-Cog

**Cross-Cultural Acoustic Biomarkers for Low-Cost, Smartphone-Based Dementia Screening in Nigeria**

*Author:* Efosa Ero Usiosefe (`efosaerousiosefe@gmail.com` · GitHub: `Efoxa`)  
*Affiliation:* Neuroendocrine Neurodata Lab (NEND-Lab), Department of Physiology, University of Benin, Benin City, Nigeria

> **Status & Non-Clinical Disclaimer:** Research Proof-of-Concept Prototype (`v0.1.0`). **AfroVoice-Cog is NOT a clinical diagnostic device.** Out-of-the-box validation metrics use a physiologically grounded **synthetic prosody & noise-degradation benchmark cohort** (`N = 120`, 60 Healthy Control / 60 Early Impairment) because DementiaBank/ADReSSo audio requires authenticated TalkBank credentials. Drop-in loaders (`load_adresso_cohort`, `load_benin_field_cohort`) are provided for authorized local audio once institutional access is obtained.

---

## Overview

Sub-Saharan Africa faces a rapidly aging population alongside a severe dementia diagnostic gap due to limited MRI/PET and neuropsychological infrastructure. Existing speech-based ML models are overwhelmingly trained on North American and European English transcripts, making them brittle for multilingual, low-literacy African communities speaking **Nigerian English (`en-NG`)**, **Nigerian Pidgin (`pcm`)**, and **Edo (`bin`)**.

`AfroVoice-Cog` focuses on **36 language-independent acoustic biomarkers** extracted directly from raw speech waveforms (prosodic timing/pauses, pitch contour, perturbation, voice quality, LPC formants, spectral balance, and MFCCs), paired with:
1. **Smartphone noise hardening** (70–7500 Hz speech bandpass, stationary spectral gating, RMS normalization, energy/ZCR Voice Activity Detection).
2. **Interpretable, warning-free ML models** (Stratified 5-fold CV comparing calibrated Linear/RBF **SVM** via `CalibratedClassifierCV(..., ensemble=False)` and **XGBoost / Gradient Boosting** with permutation feature importance and per-recording z-score cards).
3. **Offline-first interactive screening & benchmark web UI** (`outputs/afrovoice_cog_demo.html`) with dark/light theme support, WAI-ARIA tab navigation, live microphone capture (`AnalyserNode` + `MediaRecorder`), local RIFF `.wav` analysis, IDEA Cognitive Screen (0–15 scale) fusion, sortable CV metrics, SNR noise robustness explorer, 36-biomarker explorer, and `<dialog>` diagnostic figure lightbox.

---

## Production Hardening (R1)

The Python package and CLI are hardened for reproducible external deployment:
- **Zero-warning calibration:** Replaces deprecated `SVC(probability=True)` with `CalibratedClassifierCV(SVC(...), method="sigmoid", cv=5, ensemble=False)` (0 `FutureWarning` / `RuntimeWarning` under `scikit-learn >= 1.9`).
- **Strict config & signal validation:** Validates `AudioConfig`, `NoiseProfileConfig`, `IDEAScreenConfig` (rejecting booleans/out-of-range scores in `classify()`), WAV paths/headers/finite samples, unsigned 8-bit PCM centering, empty-signal VAD edge cases, `np.polyfit` rank safety, and cohort minimum sample sizes (`>= 7` per class for 5-fold CV + 5-fold calibration).
- **Explicit loader & CLI errors:** `load_adresso_cohort` and `load_benin_field_cohort` validate directories, manifests, labels, and relative audio paths with clear errors; CLI subcommands fail fast on invalid arguments (e.g., `--idea-score`, `--wav`, `--n-subjects`) with clean exit codes instead of raw tracebacks.
- **Zero-install `pytest` discovery:** `pyproject.toml` sets `pythonpath = ["src"]` so `pytest` runs cleanly from the repository root.

---

## Quickstart & CLI Commands

```powershell
# 1. Run the full offline demo (synthetic N=120 benchmark + plots + interactive HTML UI)
python -m afrovoice_cog.cli demo --output-dir outputs

# 2. Serve the generated offline demo locally over loopback HTTP (127.0.0.1)
python -m afrovoice_cog.cli serve --output-dir outputs --port 8000

# 3. Train on authorized local ADReSSo audio (ad/ and cn/ subfolders)
python -m afrovoice_cog.cli train --data-dir C:\path\to\ADReSSo\train --output-dir outputs_adresso

# 4. Score a single smartphone WAV recording with optional IDEA screen (0-15)
python -m afrovoice_cog.cli score --wav C:\path\to\recording.wav --idea-score 8
```

> **Note:** If installed via `pip install -e .`, you can also invoke `afrovoice-cog demo`, `afrovoice-cog serve`, `afrovoice-cog train`, and `afrovoice-cog score` directly. `serve` restricts `--host` to loopback interfaces (`127.0.0.1`, `localhost`, `::1`) for local safety.

---

## Empirical Benchmark Findings (Synthetic Cohort, N = 120)

All reported out-of-the-box figures reflect the deterministic synthetic cohort (`seed=42`, `N=120`, 16 s at 16 kHz) and are preserved without alteration:

- **Stratified 5-Fold Clean Cross-Validation:**
  - `SVM (RBF)`: ROC-AUC `1.000`, F1 `1.000`
  - `SVM (Linear)`: ROC-AUC `1.000`, F1 `1.000`
  - `XGBoost`: ROC-AUC `1.000`, Accuracy `0.983`, F1 `0.984` (falls back to `GradientBoosting` if `xgboost` is absent)
  - *Context:* Real clinical DementiaBank/ADReSSo speech benchmarks in the literature typically achieve `0.72–0.85` ROC-AUC; `1.000` reflects clean synthetic cohort separability rather than real-world clinical accuracy.
- **Smartphone SNR Noise Robustness (`SVM (RBF)` trained on clean speech, tested under simulated `clinic_hum`):**
  - `20 dB SNR`: ROC-AUC drops to **`~0.63`** (`0.630` raw / `0.626` denoised with `CalibratedClassifierCV`, consistent with baseline `0.634` / `0.628`).
  - `10 dB` & `5 dB SNR`: ROC-AUC collapses to **`0.500`** (chance level) for both raw noisy and spectrally gated inputs—empirically demonstrating that spectral denoising alone is insufficient without noise-augmented training.
- **Permutation Feature Importances (`0.000`):**
  - Permuting any individual feature on the cleanly separable synthetic cohort yields **`0.000`** AUC drop across all 36 features because correlated prosodic/spectral features carry redundant discriminative signal (not an absence of acoustic signal).

---

## Running Tests

```powershell
pytest -v -W error::FutureWarning -W error::RuntimeWarning
```

---

## Google Health Developer Guidance Assessment (R3)

- **Scope Decision:** AfroVoice-Cog remains scoped as an **offline Python audio-prosody research pipeline and standalone HTML screening prototype**. No Google Health API or Android Health Connect SDK integration is added to the Python codebase because neither platform supports raw voice/audio waveforms or acoustic prosodic biomarkers.
- **Verified Platform Assessment:**
  1. **Google Health API** ([`https://developers.google.com/health`](https://developers.google.com/health), [`https://developers.google.com/health/data-types`](https://developers.google.com/health/data-types)): Covers wearable/Fitbit-synced health & wellness data types (Activity, Sleep, Vitals, Nutrition, Health Metrics, Reproductive Health); it provides **no** raw speech waveform, audio recording, or prosodic acoustic biomarker data types.
  2. **Android Health Connect** ([`https://developer.android.com/health-and-fitness/health-connect`](https://developer.android.com/health-and-fitness/health-connect), [`https://developer.android.com/health-and-fitness/health-connect/data-types`](https://developer.android.com/health-and-fitness/health-connect/data-types), [`https://developer.android.com/health-and-fitness/health-connect/architecture`](https://developer.android.com/health-and-fitness/health-connect/architecture), [`https://developer.android.com/health-and-fitness/health-connect/medical-records`](https://developer.android.com/health-and-fitness/health-connect/medical-records)): Is an Android on-device Kotlin/Jetpack IPC SDK for wellness/fitness records and experimental FHIR R4 (`4.0.1` / `4.3.0`) `MedicalRecords` (`Observation`, `Condition`, etc.); it does not run on Python CLI/web backends or ingest raw audio waveforms.
- **Future Companion Path (Documented Only):** If AfroVoice-Cog were later deployed inside an ethics-approved Android mobile clinical app, derived non-audio screening summaries (e.g., IDEA score or acoustic risk score) could optionally be mapped as downstream FHIR R4 `Observation` records via Android Health Connect `MedicalRecords`, strictly downstream of on-device Python/TFLite audio processing.

---

## Ethics & Data Governance

- **ADReSSo / DementiaBank:** Do **not** redistribute or commit TalkBank audio files. Users must obtain their own TalkBank membership and abide by its data-use agreement.
- **Future Benin City Field Data:** Requires local institutional ethics approval (e.g., University of Benin Teaching Hospital / Edo State ethical review), written informed consent, and de-identified storage before any real-patient data collection.
- **Offline Privacy:** `outputs/afrovoice_cog_demo.html` runs completely locally via `file://` or `afrovoice-cog serve` with zero external CDNs, remote scripts, or audio uploads.
