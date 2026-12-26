"""Tests for scripts/generate_qr.py: generate_qr_code and make_labelled_qr."""

import pytest
import qrcode
from PIL import Image, ImageChops

from scripts.generate_qr import LABEL_HEIGHT, generate_qr_code, make_labelled_qr


def same_picture(first, second):
    return (first.size == second.size
            and ImageChops.difference(first, second).getbbox() is None)


# --- generate_qr_code ---

@pytest.mark.parametrize("base_url", ["http://example.test", "http://example.test/"])
def test_qr_image_opens_the_menu_link(app, tmp_path, base_url):  # AC1
    app.config["BASE_URL"] = base_url  # works with or without "/" at the end
    with app.app_context():
        file = generate_qr_code(tmp_path / "qr")
    assert file.name == "counter_qr.png"
    with Image.open(file) as saved:
        assert same_picture(saved, make_labelled_qr("http://example.test/", "Scan to order"))


def test_generating_again_replaces_the_old_image(app, tmp_path):
    with app.app_context():
        generate_qr_code(tmp_path)
        app.config["BASE_URL"] = "http://new-address.test"
        file = generate_qr_code(tmp_path)
    assert [f.name for f in tmp_path.glob("*.png")] == ["counter_qr.png"]
    with Image.open(file) as saved:
        assert same_picture(saved, make_labelled_qr("http://new-address.test/", "Scan to order"))


def test_generate_fails_when_folder_is_a_file(app, tmp_path):
    (tmp_path / "blocked").write_text("I am a file, not a folder")
    with app.app_context(), pytest.raises(OSError):
        generate_qr_code(tmp_path / "blocked")


# --- make_labelled_qr ---

def test_image_has_the_qr_code_and_a_label():
    link = "http://example.test/"
    image = make_labelled_qr(link, "Scan to order")
    plain_qr = qrcode.make(link).convert("RGB")
    width, height = plain_qr.size

    assert image.size == (width, height + LABEL_HEIGHT)
    assert same_picture(image.crop((0, 0, width, height)), plain_qr)
    label_area = image.crop((0, height, width, height + LABEL_HEIGHT))
    assert not same_picture(label_area, Image.new("RGB", label_area.size, "white"))


def test_empty_label_leaves_the_label_area_white():
    image = make_labelled_qr("http://example.test/", "")
    width, height = image.size
    label_area = image.crop((0, height - LABEL_HEIGHT, width, height))
    assert same_picture(label_area, Image.new("RGB", label_area.size, "white"))


def test_link_too_long_for_a_qr_code_fails():
    with pytest.raises((ValueError, qrcode.exceptions.DataOverflowError)):
        make_labelled_qr("x" * 5000, "Scan to order")
