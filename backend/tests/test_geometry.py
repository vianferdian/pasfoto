"""Unit test untuk konversi ukuran (cm/mm -> px) dan perhitungan sudut kemiringan wajah."""

import math
import numpy as np
import pytest

from app.core.geometry import (
    calculate_roll_angle,
    cm_to_px,
    compute_total_rotation_angle,
    dimensions_mm_to_px,
    mm_to_px,
    rotate_image_and_points,
)


class TestDimensionConversion:
    def test_3x4_cm_at_300_dpi(self) -> None:
        assert cm_to_px(3, 300) == 354
        assert cm_to_px(4, 300) == 472

    def test_preset_sizes_mm_at_300_dpi(self) -> None:
        # 2x3 cm
        assert dimensions_mm_to_px(20, 30, 300) == (236, 354)
        # 3x4 cm
        assert dimensions_mm_to_px(30, 40, 300) == (354, 472)
        # 4x6 cm
        assert dimensions_mm_to_px(40, 60, 300) == (472, 709)

    def test_custom_dpi_and_fractional_size(self) -> None:
        # 3.5 x 4.5 cm (ukuran paspor) pada 300 DPI
        assert dimensions_mm_to_px(35, 45, 300) == (413, 531)
        # 3x4 cm pada 600 DPI
        assert dimensions_mm_to_px(30, 40, 600) == (709, 945)
        # 2.54 cm pada 100 DPI = tepat 100 px
        assert cm_to_px(2.54, 100) == 100
        assert mm_to_px(25.4, 100) == 100

    def test_invalid_dimensions_raise(self) -> None:
        with pytest.raises(ValueError):
            cm_to_px(0, 300)
        with pytest.raises(ValueError):
            mm_to_px(-10, 300)
        with pytest.raises(ValueError):
            mm_to_px(30, 0)


class TestRollAngleCalculation:
    def test_level_eyes_zero_angle(self) -> None:
        angle = calculate_roll_angle((100.0, 200.0), (200.0, 200.0))
        assert math.isclose(angle, 0.0, abs_tol=1e-6)

    def test_clockwise_tilt_positive_angle(self) -> None:
        # Mata kanan lebih rendah (y lebih besar) -> miring 45 derajat searah jarum jam
        angle = calculate_roll_angle((100.0, 100.0), (200.0, 200.0))
        assert math.isclose(angle, 45.0, abs_tol=1e-6)

    def test_counter_clockwise_tilt_negative_angle(self) -> None:
        # Mata kanan lebih tinggi (y lebih kecil) -> miring -45 derajat
        angle = calculate_roll_angle((100.0, 200.0), (200.0, 100.0))
        assert math.isclose(angle, -45.0, abs_tol=1e-6)

    def test_reversed_eye_order_returns_same_angle(self) -> None:
        angle_normal = calculate_roll_angle((120.0, 150.0), (220.0, 165.0))
        angle_swapped = calculate_roll_angle((220.0, 165.0), (120.0, 150.0))
        assert math.isclose(angle_normal, angle_swapped, abs_tol=1e-6)

    def test_identical_eye_points_raise(self) -> None:
        with pytest.raises(ValueError):
            calculate_roll_angle((100.0, 100.0), (100.0, 100.0))

    def test_rotation_levels_eye_line(self) -> None:
        img = np.zeros((300, 300, 3), dtype=np.uint8)
        left_eye = (100.0, 140.0)
        right_eye = (200.0, 165.0)
        angle = calculate_roll_angle(left_eye, right_eye)

        _, rotated_pts = rotate_image_and_points(
            img,
            angle,
            np.array([left_eye, right_eye], dtype=np.float64),
        )
        assert rotated_pts is not None
        # Setelah diputar sebesar `angle`, kedua mata harus sejajar secara horizontal (y sama)
        assert math.isclose(rotated_pts[0][1], rotated_pts[1][1], abs_tol=1e-4)

    def test_total_rotation_angle_combines_auto_and_manual(self) -> None:
        assert math.isclose(
            compute_total_rotation_angle(5.0, auto_straighten=True, manual_angle=2.0),
            3.0,
            abs_tol=1e-6,
        )
        assert math.isclose(
            compute_total_rotation_angle(5.0, auto_straighten=False, manual_angle=-3.0),
            3.0,
            abs_tol=1e-6,
        )
        # Clamp sudut otomatis ekstrem
        assert math.isclose(
            compute_total_rotation_angle(40.0, auto_straighten=True, manual_angle=0.0, max_auto_angle=25.0),
            25.0,
            abs_tol=1e-6,
        )
