"""Tests for venue_review.py (the team's review page). No internet or key needed."""

import cv2
import numpy as np

from backend.venue_review import draw_boxes, to_pixels


def test_box_converts_to_pixels():
    # [top, left, bottom, right] out of 1000.
    assert to_pixels((100, 200, 500, 800), width=1000, height=2000) == ((200, 200), (800, 1000))


def test_boxes_are_drawn_on_a_copy_and_the_photo_is_unchanged(tmp_path):
    photo = tmp_path / "door.jpg"
    cv2.imwrite(str(photo), np.full((500, 1000, 3), 255, np.uint8))
    before = photo.read_bytes()
    draw_boxes(photo, [(1, (400, 400, 600, 600))], tmp_path / "copy.jpg")
    assert photo.read_bytes() == before
    copy = cv2.imread(str(tmp_path / "copy.jpg"))
    blue, green, red = copy[300, 600]  # on the box's bottom edge (row 300 = 600/1000 of 500)
    assert red > 200 and green < 80 and blue < 80
