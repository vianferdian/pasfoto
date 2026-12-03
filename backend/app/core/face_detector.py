"""Deteksi wajah dan landmark menggunakan MediaPipe Face Landmarker."""

from __future__ import annotations

import logging
import threading
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Tuple

import mediapipe as mp
import numpy as np
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision as mp_vision

from app.config import get_settings
from app.utils.errors import FaceDetectionError, ProcessingError

logger = logging.getLogger(__name__)

FACE_LANDMARKER_URL = (
    "https://storage.googleapis.com/mediapipe-models/face_landmarker/"
    "face_landmarker/float16/1/face_landmarker.task"
)

# Indeks landmark MediaPipe FaceMesh (468/478 titik)
RIGHT_EYE_INDICES = (33, 133, 159, 145)
LEFT_EYE_INDICES = (362, 263, 386, 374)
FOREHEAD_TOP_INDEX = 10
CHIN_BOTTOM_INDEX = 152
LEFT_CHEEK_INDEX = 234
RIGHT_CHEEK_INDEX = 454


@dataclass
class FaceLandmarksResult:
    """Hasil deteksi landmark wajah dalam koordinat piksel."""

    left_eye_center: Tuple[float, float]
    right_eye_center: Tuple[float, float]
    forehead_top: Tuple[float, float]
    chin_bottom: Tuple[float, float]
    face_left: Tuple[float, float]
    face_right: Tuple[float, float]
    all_points: np.ndarray  # shape (N, 2) dalam piksel


def ensure_face_landmarker_model(model_path: Path) -> Path:
    """Pastikan file model face_landmarker.task tersedia di cache lokal."""
    if model_path.exists() and model_path.stat().st_size > 100_000:
        return model_path

    model_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = model_path.with_suffix(".task.part")
    logger.info("Mengunduh model MediaPipe Face Landmarker ke %s ...", model_path)
    try:
        urllib.request.urlretrieve(FACE_LANDMARKER_URL, tmp_path)
        tmp_path.replace(model_path)
        logger.info("Model MediaPipe Face Landmarker berhasil diunduh.")
        return model_path
    except Exception as exc:
        tmp_path.unlink(missing_ok=True)
        raise ProcessingError(
            "Gagal mengunduh model deteksi wajah MediaPipe. Periksa koneksi internet atau cache model."
        ) from exc


class FaceDetectorService:
    """Service singleton thread-safe untuk deteksi wajah dan landmark."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._landmarker: mp_vision.FaceLandmarker | None = None

    def _get_landmarker(self) -> mp_vision.FaceLandmarker:
        if self._landmarker is not None:
            return self._landmarker

        with self._lock:
            if self._landmarker is None:
                settings = get_settings()
                model_path = ensure_face_landmarker_model(settings.face_landmarker_model_path)
                base_options = mp_python.BaseOptions(model_asset_path=str(model_path))
                options = mp_vision.FaceLandmarkerOptions(
                    base_options=base_options,
                    running_mode=mp_vision.RunningMode.IMAGE,
                    num_faces=5,
                    min_face_detection_confidence=0.45,
                    min_face_presence_confidence=0.45,
                    output_face_blendshapes=False,
                    output_facial_transformation_matrixes=False,
                )
                self._landmarker = mp_vision.FaceLandmarker.create_from_options(options)
        return self._landmarker

    def detect_single_face(self, image_rgb: np.ndarray) -> FaceLandmarksResult:
        """Deteksi tepat satu wajah pada gambar RGB.

        Menolak foto jika tidak ada wajah atau jika terdeteksi lebih dari satu wajah.
        """
        if image_rgb.ndim != 3 or image_rgb.shape[2] != 3:
            raise ProcessingError("Format gambar internal harus RGB 3 kanal.")

        h, w = image_rgb.shape[:2]
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(image_rgb))

        with self._lock:
            landmarker = self._get_landmarker()
            detection = landmarker.detect(mp_image)

        faces = detection.face_landmarks or []
        if len(faces) == 0:
            raise FaceDetectionError(
                "Wajah tidak terdeteksi pada foto. Pastikan wajah terlihat jelas, "
                "menghadap kamera, dan pencahayaan cukup.",
                code="NO_FACE_DETECTED",
            )

        if len(faces) > 1:
            raise FaceDetectionError(
                f"Terdeteksi {len(faces)} wajah pada foto. Pas foto hanya boleh memuat satu orang.",
                code="MULTIPLE_FACES_DETECTED",
            )

        landmarks = faces[0]
        pts = np.array([(lm.x * w, lm.y * h) for lm in landmarks], dtype=np.float64)

        eye_a = pts[list(RIGHT_EYE_INDICES)].mean(axis=0)
        eye_b = pts[list(LEFT_EYE_INDICES)].mean(axis=0)

        # Pastikan left_eye_center selalu berada di sisi kiri gambar (x lebih kecil)
        if eye_a[0] <= eye_b[0]:
            left_eye = (float(eye_a[0]), float(eye_a[1]))
            right_eye = (float(eye_b[0]), float(eye_b[1]))
        else:
            left_eye = (float(eye_b[0]), float(eye_b[1]))
            right_eye = (float(eye_a[0]), float(eye_a[1]))

        forehead = (float(pts[FOREHEAD_TOP_INDEX][0]), float(pts[FOREHEAD_TOP_INDEX][1]))
        chin = (float(pts[CHIN_BOTTOM_INDEX][0]), float(pts[CHIN_BOTTOM_INDEX][1]))
        face_left = (float(pts[LEFT_CHEEK_INDEX][0]), float(pts[LEFT_CHEEK_INDEX][1]))
        face_right = (float(pts[RIGHT_CHEEK_INDEX][0]), float(pts[RIGHT_CHEEK_INDEX][1]))

        return FaceLandmarksResult(
            left_eye_center=left_eye,
            right_eye_center=right_eye,
            forehead_top=forehead,
            chin_bottom=chin,
            face_left=face_left,
            face_right=face_right,
            all_points=pts,
        )


face_detector_service = FaceDetectorService()
