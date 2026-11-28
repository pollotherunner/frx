from __future__ import annotations

from frx.ui.background import BackgroundWidget


def test_pan_offset_moves_from_left_to_right_edge() -> None:
    assert BackgroundWidget._x_offset(0.0, 1280, 720) == 0
    assert BackgroundWidget._x_offset(0.25, 1280, 720) == -140
    assert BackgroundWidget._x_offset(0.5, 1280, 720) == -280
    assert BackgroundWidget._x_offset(1.0, 1280, 720) == -560


def test_pan_offset_clamps_and_centers_small_images() -> None:
    assert BackgroundWidget._x_offset(-1.0, 1280, 720) == 0
    assert BackgroundWidget._x_offset(2.0, 1280, 720) == -560
    assert BackgroundWidget._x_offset(0.5, 600, 720) == 60
