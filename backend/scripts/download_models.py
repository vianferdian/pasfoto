"""Script pre-download & cache model AI (BiRefNet, ISNet, MediaPipe Face Landmarker).

Dijalankan sekali saat build Docker atau saat pertama kali menjalankan server agar
model tersimpan di volume cache dan tidak diunduh berulang kali.
"""

from __future__ import annotations

import logging
import os
import sys
from pathlib import Path

# Pastikan folder backend masuk sys.path saat dijalankan langsung
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from rembg import new_session

from app.config import get_settings
from app.core.face_detector import ensure_face_landmarker_model

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("download_models")


def main() -> None:
    settings = get_settings()
    settings.rembg_cache_path.mkdir(parents=True, exist_ok=True)
    os.environ["U2NET_HOME"] = str(settings.rembg_cache_path.resolve())

    logger.info("1/3 Memeriksa cache model MediaPipe Face Landmarker...")
    ensure_face_landmarker_model(settings.face_landmarker_model_path)

    models_to_cache = ["birefnet-portrait", "isnet-general-use"]
    for idx, model_name in enumerate(models_to_cache, start=2):
        logger.info("%d/3 Memeriksa & mengunduh model rembg '%s'...", idx, model_name)
        new_session(model_name=model_name, providers=["CPUExecutionProvider"])

    logger.info("Seluruh model berhasil di-cache di %s", settings.model_cache_path.resolve())


if __name__ == "__main__":
    main()
