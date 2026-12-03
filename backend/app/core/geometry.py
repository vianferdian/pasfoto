"""Fungsi geometri murni: konversi cm/mm ke piksel, sudut kemiringan mata, dan rotasi affine."""

from __future__ import annotations

import math
from typing import Tuple

import cv2
import numpy as np

MM_PER_INCH = 25.4
CM_PER_INCH = 2.54


def mm_to_px(mm: float, dpi: int = 300) -> int:
    """Konversi ukuran milimeter ke piksel berdasarkan DPI.

    Contoh: 30 mm pada 300 DPI = round(30 / 25.4 * 300) = 354 px.
    """
    if mm <= 0:
        raise ValueError("Ukuran milimeter harus lebih besar dari 0.")
    if dpi <= 0:
        raise ValueError("DPI harus lebih besar dari 0.")
    return int(round((mm / MM_PER_INCH) * dpi))


def cm_to_px(cm: float, dpi: int = 300) -> int:
    """Konversi ukuran sentimeter ke piksel berdasarkan DPI.

    Contoh: 3 cm pada 300 DPI = 354 px, 4 cm pada 300 DPI = 472 px.
    """
    if cm <= 0:
        raise ValueError("Ukuran sentimeter harus lebih besar dari 0.")
    if dpi <= 0:
        raise ValueError("DPI harus lebih besar dari 0.")
    return int(round((cm / CM_PER_INCH) * dpi))


def dimensions_mm_to_px(width_mm: float, height_mm: float, dpi: int = 300) -> Tuple[int, int]:
    """Konversi pasangan (lebar_mm, tinggi_mm) menjadi (lebar_px, tinggi_px)."""
    return mm_to_px(width_mm, dpi), mm_to_px(height_mm, dpi)


def calculate_roll_angle(
    left_eye: Tuple[float, float],
    right_eye: Tuple[float, float],
) -> float:
    """Hitung sudut kemiringan (roll) dalam derajat dari garis antara pusat kedua mata.

    Sistem koordinat gambar: sumbu X ke kanan, sumbu Y ke bawah.
    - Jika mata kanan berada lebih rendah dari mata kiri (dy > 0), kepala miring searah
      jarum jam sehingga fungsi mengembalikan sudut positif (+).
    - Sudut yang dikembalikan langsung sesuai dengan konvensi `cv2.getRotationMatrix2D`
      (sudut positif memutar berlawanan jarum jam) untuk meluruskan garis mata menjadi horizontal.
    """
    x1, y1 = float(left_eye[0]), float(left_eye[1])
    x2, y2 = float(right_eye[0]), float(right_eye[1])

    # Pastikan titik pertama berada di sisi kiri gambar (x lebih kecil)
    if x1 > x2:
        x1, y1, x2, y2 = x2, y2, x1, y1

    dx = x2 - x1
    dy = y2 - y1

    if math.isclose(dx, 0.0, abs_tol=1e-9) and math.isclose(dy, 0.0, abs_tol=1e-9):
        raise ValueError("Koordinat kedua mata tidak boleh identik.")

    return math.degrees(math.atan2(dy, dx))


def compute_total_rotation_angle(
    detected_roll_angle: float,
    auto_straighten: bool = True,
    manual_angle: float = 0.0,
    max_auto_angle: float = 25.0,
) -> float:
    """Hitung total sudut rotasi OpenCV (derajat, positif = berlawanan jarum jam).

    - `detected_roll_angle`: sudut dari `calculate_roll_angle` untuk meluruskan kepala.
    - `manual_angle`: koreksi pengguna (-15 s.d. +15), positif = putar searah jarum jam (kanan).
    """
    base_angle = 0.0
    if auto_straighten:
        # Batasi koreksi otomatis agar tidak memutar ekstrem jika deteksi aneh
        base_angle = max(-max_auto_angle, min(max_auto_angle, detected_roll_angle))

    # Di UI, manual_angle positif = putar kanan (searah jarum jam), sehingga di OpenCV dikurangi
    return base_angle - float(manual_angle)


def rotate_image_and_points(
    image: np.ndarray,
    angle_deg: float,
    points: np.ndarray | None = None,
) -> Tuple[np.ndarray, np.ndarray | None]:
    """Putar gambar dengan transformasi affine geometris murni tanpa memotong sudut gambar.

    Menggunakan `cv2.INTER_LANCZOS4` dan memperluas kanvas agar tidak ada bagian kepala yang
    terpotong sebelum tahap auto-crop. Jika `points` (Nx2) diberikan, koordinatnya ikut
    ditransformasikan dengan matriks rotasi yang sama.
    """
    if math.isclose(angle_deg, 0.0, abs_tol=1e-3):
        return image.copy(), (points.copy() if points is not None else None)

    h, w = image.shape[:2]
    cx, cy = w / 2.0, h / 2.0

    matrix = cv2.getRotationMatrix2D((cx, cy), angle_deg, 1.0)
    cos_val = abs(matrix[0, 0])
    sin_val = abs(matrix[0, 1])

    new_w = int(math.ceil((h * sin_val) + (w * cos_val)))
    new_h = int(math.ceil((h * cos_val) + (w * sin_val)))

    # Sesuaikan translasi agar gambar tetap berada di tengah kanvas baru
    matrix[0, 2] += (new_w / 2.0) - cx
    matrix[1, 2] += (new_h / 2.0) - cy

    # Untuk gambar RGBA (4 kanal), isi sudut baru dengan transparan agar komposit background mulus
    if image.ndim == 3 and image.shape[2] == 4:
        rotated = cv2.warpAffine(
            image,
            matrix,
            (new_w, new_h),
            flags=cv2.INTER_LANCZOS4,
            borderMode=cv2.BORDER_CONSTANT,
            borderValue=(0, 0, 0, 0),
        )
    else:
        rotated = cv2.warpAffine(
            image,
            matrix,
            (new_w, new_h),
            flags=cv2.INTER_LANCZOS4,
            borderMode=cv2.BORDER_REPLICATE,
        )

    transformed_points = None
    if points is not None and len(points) > 0:
        pts = np.asarray(points, dtype=np.float64)
        ones = np.ones((pts.shape[0], 1), dtype=np.float64)
        pts_hom = np.hstack([pts, ones])
        transformed_points = (matrix @ pts_hom.T).T

    return rotated, transformed_points
