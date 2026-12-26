"""Saves the QR image for the billing counter. Run with: python -m scripts.generate_qr"""

from pathlib import Path

import qrcode
from flask import current_app
from PIL import Image, ImageDraw, ImageFont

from app import create_app

OUTPUT_FOLDER = Path(__file__).resolve().parent.parent / "qr_codes"
LABEL_HEIGHT = 70


def generate_qr_code(output_folder=OUTPUT_FOLDER):
    """Create the counter QR image and return the saved file's path."""
    output_folder = Path(output_folder)
    output_folder.mkdir(parents=True, exist_ok=True)

    menu_link = current_app.config["BASE_URL"].rstrip("/") + "/"
    path = output_folder / "counter_qr.png"
    make_labelled_qr(menu_link, "Scan to order").save(path)
    return path


def make_labelled_qr(link, label):
    """Return a QR image with the label printed below it."""
    qr_image = qrcode.make(link).convert("RGB")
    width, height = qr_image.size

    page = Image.new("RGB", (width, height + LABEL_HEIGHT), "white")
    page.paste(qr_image, (0, 0))
    ImageDraw.Draw(page).text(
        (width / 2, height + LABEL_HEIGHT / 3),
        label,
        fill="black",
        font=ImageFont.load_default(size=36),
        anchor="mm",  # centre the text on this point
    )
    return page


if __name__ == "__main__":
    with create_app().app_context():
        print(f"Saved {generate_qr_code()}")
        print(f"It opens: {current_app.config['BASE_URL']}")
