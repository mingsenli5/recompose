"""Small tests for the photo test's box handling (no key or internet needed).

Run from the project folder:
    uv run --project backend python experiments/test_photo_boxes.py
"""

from photo_test import to_pixels, valid_box


def test_box_converts_to_pixels():
    # Gemini's order is [ymin, xmin, ymax, xmax] out of 1000.
    assert to_pixels([100, 200, 500, 800], width=1000, height=2000) == ((200, 200), (800, 1000))


def test_bad_boxes_are_rejected():
    assert valid_box([100, 200, 500, 800])
    assert not valid_box([500, 200, 100, 800])   # top below bottom
    assert not valid_box([100, 200, 500])        # only 3 numbers
    assert not valid_box([100, 200, 500, 1200])  # off the picture
    assert not valid_box(None)


if __name__ == "__main__":
    test_box_converts_to_pixels()
    test_bad_boxes_are_rejected()
    print("PASS: photo box tests")
