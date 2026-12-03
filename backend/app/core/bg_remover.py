"""Penghapusan background menggunakan rembg + pembersihan tepi rambut (color decontamination)."""

from __future__ import annotations

import logging
import os
import threading
from typing import Dict

import cv2
import numpy as np
import onnxruntime as ort
from PIL import Image

from app.config import get_settings
from app.schemas import RembgModel
from app.utils.errors import ProcessingError

# Pastikan U2NET_HOME terset SEBELUM rembg diimpor agar cache masuk ke folder proyek
_init_settings = get_settings()
_init_settings.rembg_cache_path.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("U2NET_HOME", str(_init_settings.rembg_cache_path.resolve()))

from rembg import new_session, remove

logger = logging.getLogger(__name__)


def get_onnx_providers() -> list[str]:
    """Deteksi provider ONNX Runtime yang tersedia (prioritaskan CUDA jika ada GPU)."""
    available = ort.get_available_providers()
    preferred: list[str] = []
    if "CUDAExecutionProvider" in available:
        preferred.append("CUDAExecutionProvider")
    if "CPUExecutionProvider" in available:
        preferred.append("CPUExecutionProvider")
    return preferred or available


def decontaminate_and_feather_edges(rgba: np.ndarray) -> np.ndarray:
    """Bersihkan halo/sisa warna background asli di tepi rambut dan haluskan alpha secara ringan.

    Teknik:
    1. Estimasi warna foreground bersih di sekitar piksel semi-transparan menggunakan
       normalized Gaussian convolution dari area foreground solid (alpha >= 245).
    2. Ganti warna piksel semi-transparan secara proporsional agar warna background lama
       tidak membekas saat dikomposit ke background merah/biru/putih.
    3. Terapkan edge feathering ringan khusus di area transisi alpha (radius ~0.6 px).
    """
    if rgba.ndim != 3 or rgba.shape[2] != 4:
        return rgba

    rgb = rgba[:, :, :3].astype(np.float32)
    alpha = rgba[:, :, 3].astype(np.float32) / 255.0

    # Mask area solid foreground
    solid_mask = (alpha >= 0.96).astype(np.float32)
    edge_mask = (alpha > 0.02) & (alpha < 0.96)

    if np.any(solid_mask > 0.5) and np.any(edge_mask):
        # Normalized convolution untuk menyebarkan warna rambut/kulit solid ke tepi semi-transparan
        kernel_size = 9
        sigma = 3.0
        weighted_rgb = cv2.GaussianBlur(rgb * solid_mask[:, :, None], (kernel_size, kernel_size), sigma)
        weight_sum = cv2.GaussianBlur(solid_mask, (kernel_size, kernel_size), sigma)

        valid_weight = weight_sum > 1e-4
        estimated_fg = np.where(
            valid_weight[:, :, None],
            weighted_rgb / np.maximum(weight_sum[:, :, None], 1e-4),
            rgb,
        )

        # Semakin transparan piksel di tepi, semakin kuat kita pakai warna foreground bersih
        blend_factor = np.where(edge_mask, np.clip(1.0 - alpha, 0.0, 0.85), 0.0)[:, :, None]
        clean_rgb = rgb * (1.0 - blend_factor) + estimated_fg * blend_factor
    else:
        clean_rgb = rgb

    # Edge feathering ringan pada kanal alpha hanya di area tepi agar tepi tidak bergerigi
    soft_alpha = cv2.GaussianBlur(alpha, (3, 3), 0.6)
    final_alpha = np.where((alpha > 0.01) & (alpha < 0.99), soft_alpha, alpha)
    # Pangkas noise alpha sangat tipis di background
    final_alpha = np.where(final_alpha < 0.02, 0.0, final_alpha)

    out = np.empty_like(rgba)
    out[:, :, :3] = np.clip(clean_rgb, 0, 255).astype(np.uint8)
    out[:, :, 3] = np.clip(final_alpha * 255.0, 0, 255).astype(np.uint8)
    return out


class BackgroundRemoverService:
    """Manager session rembg yang di-cache agar model tidak dimuat berulang kali."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._sessions: Dict[str, object] = {}

    def _configure_cache_env(self) -> None:
        settings = get_settings()
        settings.rembg_cache_path.mkdir(parents=True, exist_ok=True)
        os.environ["U2NET_HOME"] = str(settings.rembg_cache_path.resolve())

    def get_session(self, model: RembgModel):
        model_name = model.value
        if model_name in self._sessions:
            return self._sessions[model_name]

        with self._lock:
            if model_name not in self._sessions:
                self._configure_cache_env()
                providers = get_onnx_providers()
                logger.info("Memuat session rembg model '%s' dengan providers=%s", model_name, providers)
                try:
                    self._sessions[model_name] = new_session(model_name=model_name, providers=providers)
                except Exception as exc:
                    raise ProcessingError(
                        f"Gagal memuat model penghapus background '{model_name}'."
                    ) from exc
        return self._sessions[model_name]

    def remove_background(
        self,
        image_rgb: np.ndarray,
        model: RembgModel = RembgModel.BIREFNET_PORTRAIT,
        alpha_matting: bool = True,
    ) -> np.ndarray:
        """Hapus background dari gambar RGB dan kembalikan array RGBA yang sudah dibersihkan."""
        session = self.get_session(model)
        pil_input = Image.fromarray(image_rgb, mode="RGB")

        try:
            result_pil = remove(
                pil_input,
                session=session,
                alpha_matting=alpha_matting,
                alpha_matting_foreground_threshold=240,
                alpha_matting_background_threshold=15,
                alpha_matting_erode_size=8,
            )
        except Exception as exc:
            # Fallback tanpa alpha matting jika gambar sangat kecil / mask kosong memicu error pymatting
            if alpha_matting:
                logger.warning("Alpha matting gagal (%s), mengulang tanpa alpha matting.", exc)
                result_pil = remove(pil_input, session=session, alpha_matting=False)
            else:
                raise ProcessingError("Gagal menghapus background foto.") from exc

        rgba = np.array(result_pil.convert("RGBA"), dtype=np.uint8)
        return decontaminate_and_feather_edges(rgba)


bg_remover_service = BackgroundRemoverService()
