"""Five-line staff presence detection, independent from music transcription."""
from .detector import DetectionResult, DetectorConfig, StaffRegion, detect, detect_image

__all__ = ["DetectionResult", "DetectorConfig", "StaffRegion", "detect", "detect_image"]
__version__ = "0.1.0"

