import warnings
from typing import BinaryIO

from PIL import Image, ImageFilter

ALLOWED_IMAGE_FORMATS = {"PNG", "JPEG", "WEBP", "GIF", "BMP", "TIFF"}


def get_mean(image: BinaryIO) -> float:
    with warnings.catch_warnings():
        warnings.simplefilter("error", Image.DecompressionBombWarning)
        with Image.open(image) as img:
            if img.format not in ALLOWED_IMAGE_FORMATS:
                raise ValueError(f"Unsupported image format: {img.format}")
            gray = img.convert("LA")

    avg = gray.filter(ImageFilter.MedianFilter(size=9))
    width, height = avg.size
    if width == 0 or height == 0:
        raise ValueError("Image has zero pixels")

    total = 0
    for i in range(width):
        for j in range(height):
            total += avg.getpixel((i, j))[0]

    mean = total / (width * height)
    return mean
