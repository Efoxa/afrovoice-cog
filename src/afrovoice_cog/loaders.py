"""Dataset loaders for authorized ADReSSo cohorts and Benin City field manifests."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from .config import AudioConfig, IDEAScreenConfig
from .preprocess import preprocess_recording


@dataclass
class SpeechRecord:
    """In-memory representation of one participant speech recording."""

    participant_id: str
    signal: np.ndarray
    sr: int
    label: int  # 0 = Control, 1 = Cognitive Impairment / AD
    language: str = "en"
    mmse: float | None = None
    idea_score: int | None = None
    is_synthetic: bool = False


def _parse_int_field(val: object, field_name: str) -> int:
    if pd.isna(val) or isinstance(val, bool):
        raise ValueError(f"Invalid {field_name}: {val!r}.")
    if isinstance(val, (int, np.integer)):
        return int(val)
    if isinstance(val, (float, np.floating)):
        if not np.isfinite(val) or float(val) != int(val):
            raise ValueError(f"Invalid integer {field_name}: {val!r}.")
        return int(val)
    try:
        parsed = float(str(val).strip())
    except ValueError as exc:
        raise ValueError(f"Invalid integer {field_name}: {val!r}.") from exc
    if not np.isfinite(parsed) or parsed != int(parsed):
        raise ValueError(f"Invalid integer {field_name}: {val!r}.")
    return int(parsed)


def load_adresso_cohort(
    data_dir: Path | str,
    metadata_csv: Path | str | None = None,
    cfg: AudioConfig = AudioConfig(),
    denoise: bool = True,
) -> list[SpeechRecord]:
    """Load WAV files from a standard ADReSSo layout (``ad/`` and ``cn/`` subdirectories)."""
    root = Path(data_dir)
    if not root.is_dir():
        raise FileNotFoundError(f"ADReSSo data directory not found: {root}")

    ad_dir = root / "ad"
    cn_dir = root / "cn"
    if not ad_dir.is_dir() or not cn_dir.is_dir():
        raise FileNotFoundError(
            f"Expected 'ad/' and 'cn/' folders inside {root}. "
            "Obtain ADReSSo audio via authorized TalkBank membership."
        )

    mmse_map: dict[str, float] = {}
    if metadata_csv is not None:
        meta_path = Path(metadata_csv)
        if not meta_path.is_file():
            raise FileNotFoundError(f"Metadata CSV not found: {meta_path}")
        meta = pd.read_csv(meta_path)
        id_col = next((c for c in meta.columns if "id" in c.lower() or "adress" in c.lower()), None)
        mmse_col = next((c for c in meta.columns if "mmse" in c.lower()), None)
        if id_col and mmse_col:
            for _, row in meta.iterrows():
                val = pd.to_numeric(row[mmse_col], errors="coerce")
                if pd.notna(val):
                    mmse_map[str(row[id_col]).strip()] = float(val)

    cn_wavs = sorted(cn_dir.glob("*.wav"))
    ad_wavs = sorted(ad_dir.glob("*.wav"))
    if not cn_wavs or not ad_wavs:
        raise RuntimeError(f"Expected .wav files in both {cn_dir} and {ad_dir}.")

    records: list[SpeechRecord] = []
    for wavs, label in ((cn_wavs, 0), (ad_wavs, 1)):
        for wav in wavs:
            sig, sr = preprocess_recording(wav, cfg=cfg, denoise=denoise)
            pid = wav.stem
            records.append(
                SpeechRecord(
                    participant_id=pid,
                    signal=sig,
                    sr=sr,
                    label=label,
                    language="en",
                    mmse=mmse_map.get(pid),
                    is_synthetic=False,
                )
            )
    return records


def load_benin_field_cohort(
    manifest_csv: Path | str,
    cfg: AudioConfig = AudioConfig(),
    denoise: bool = True,
) -> list[SpeechRecord]:
    """Load Benin City field recordings from a CSV manifest.

    Required columns: ``participant_id``, ``audio_path``, ``idea_score``.
    Optional columns: ``language`` (``en-NG``, ``pcm``, ``bin``), ``label``.
    """
    manifest_path = Path(manifest_csv)
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Manifest CSV not found: {manifest_path}")

    df = pd.read_csv(manifest_path)
    required = {"participant_id", "audio_path", "idea_score"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Manifest CSV is missing columns: {sorted(missing)}")
    if df.empty:
        raise ValueError(f"Manifest CSV is empty: {manifest_path}")

    base = manifest_path.resolve().parent
    idea_cfg = IDEAScreenConfig()
    records: list[SpeechRecord] = []
    for row_idx, row in df.iterrows():
        raw_pid = row["participant_id"]
        if pd.isna(raw_pid) or not str(raw_pid).strip():
            raise ValueError(f"Missing participant_id at manifest row {row_idx}.")
        pid = str(raw_pid).strip()

        raw_audio = row["audio_path"]
        if pd.isna(raw_audio) or not str(raw_audio).strip():
            raise ValueError(f"Missing audio_path for participant {pid}.")
        wav_path = Path(str(raw_audio).strip())
        if not wav_path.is_absolute():
            wav_path = base / wav_path
        if not wav_path.is_file():
            raise FileNotFoundError(f"Audio file not found for participant {pid}: {wav_path}")

        idea = _parse_int_field(row["idea_score"], "idea_score")
        idea_cfg.classify(idea)  # Validates [0, max_score]

        if "label" in df.columns and pd.notna(row["label"]):
            label = _parse_int_field(row["label"], "label")
            if label not in (0, 1):
                raise ValueError(f"Invalid label {label!r} for participant {pid}; expected 0 or 1.")
        else:
            label = int(idea <= idea_cfg.high_risk_max)

        raw_lang = row["language"] if "language" in df.columns else None
        if raw_lang is not None and pd.notna(raw_lang) and str(raw_lang).strip():
            language = str(raw_lang).strip()
        else:
            language = "en-NG"

        sig, sr = preprocess_recording(wav_path, cfg=cfg, denoise=denoise)
        records.append(
            SpeechRecord(
                participant_id=pid,
                signal=sig,
                sr=sr,
                label=label,
                language=language,
                idea_score=idea,
                is_synthetic=False,
            )
        )
    return records
