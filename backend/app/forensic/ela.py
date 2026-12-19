from PIL import Image, ImageChops, ImageEnhance
from io import BytesIO


def perform_ela(image: Image.Image, quality: int = 90):
    image = image.convert("RGB")

    buffer = BytesIO()
    image.save(buffer, format="JPEG", quality=quality)
    buffer.seek(0)

    resaved = Image.open(buffer).convert("RGB")
    difference = ImageChops.difference(image, resaved)

    extrema = difference.getextrema()
    max_difference = max(channel[1] for channel in extrema)
    scale = 255.0 / max(max_difference, 1)

    ela_image = ImageEnhance.Brightness(difference).enhance(scale)

    return ela_image, max_difference