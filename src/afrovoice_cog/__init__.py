"""AfroVoice-Cog: language-independent acoustic biomarkers for dementia screening."""

from .config import AudioConfig, IDEAScreenConfig, NoiseProfileConfig
from .features import FEATURE_NAMES, extract_features
from .preprocess import detect_voice_activity, preprocess_audio, preprocess_recording

__all__ = [
    "AudioConfig",
    "NoiseProfileConfig",
    "IDEAScreenConfig",
    "FEATURE_NAMES",
    "extract_features",
    "preprocess_audio",
    "preprocess_recording",
    "detect_voice_activity",
]

__version__ = "0.1.0"
