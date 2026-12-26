"""Draws the card behind a pane."""
from PIL import Image, ImageDraw, ImageFilter

from raised_panes.skins import PALETTES

SCALE = 2  # pixels per point on a Retina display
LARGEST = 16_000_000  # pixels; iTerm2 took about a second to load a 22 megapixel card, 0.05 s at half size


def _card(size, f, c, box, radius, offset, blur):
    image = Image.new("RGB", size, f["frame"])

    def mask(shift=0, soften=0):
        m = Image.new("L", size)
        ImageDraw.Draw(m).rounded_rectangle([v + shift * SCALE for v in box], radius * SCALE, fill=255)
        return m.filter(ImageFilter.GaussianBlur(soften * SCALE)) if soften else m
    image.paste(f["high"], mask=mask(-offset, blur / 2))
    image.paste(f["low"], mask=mask(offset, blur / 2))
    image.paste(c["card"], mask=mask())
    ImageDraw.Draw(image).rounded_rectangle(box, radius * SCALE, outline=c["edge"], width=SCALE)
    return image


def draw(width, height, frame, card, path, top=0, gutter=10, radius=14, offset=4, blur=10):
    """Save a width x height point image. `top` leaves room for the bars above the text."""
    f, c = PALETTES[frame], PALETTES[card]
    w, h = max(1, int(width * SCALE)), max(1, int(height * SCALE))
    g, t = gutter * SCALE, top * SCALE
    if w <= 6 * g or h - t <= 6 * g:  # a sliver of a pane gets no card
        Image.new("RGB", (w, h), c["card"]).save(path)
        return
    # Only the corners are drawn; the straight parts between them are one pixel, stretched.
    corner = (gutter + radius + offset + 2 * blur) * SCALE
    small = min(w, 2 * corner + 1), min(h, t + 2 * corner + 1)
    image = _card(small, f, c, (g, g + t, small[0] - g - 1, small[1] - g - 1), radius, offset, blur)
    for axis, full, start in ((0, w, corner), (1, h, t + corner)):
        if image.size[axis] < full:
            image = _stretch(image, axis, full, start)
    if w * h > LARGEST:
        image = image.reduce(2)
    image.save(path, compress_level=1)


def _stretch(image, axis, full, start):
    """Repeat the row or column at `start` until the image is `full` long."""
    w, h = image.size
    grow = full - image.size[axis]
    if axis == 0:
        out = Image.new("RGB", (full, h))
        out.paste(image.crop((0, 0, start, h)), (0, 0))
        out.paste(image.crop((start, 0, start + 1, h)).resize((grow + 1, h), Image.Resampling.NEAREST), (start, 0))
        out.paste(image.crop((start + 1, 0, w, h)), (start + grow + 1, 0))
    else:
        out = Image.new("RGB", (w, full))
        out.paste(image.crop((0, 0, w, start)), (0, 0))
        out.paste(image.crop((0, start, w, start + 1)).resize((w, grow + 1), Image.Resampling.NEAREST), (0, start))
        out.paste(image.crop((0, start + 1, w, h)), (0, start + grow + 1))
    return out
