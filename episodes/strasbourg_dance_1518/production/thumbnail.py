"""../thumbnail.png (1280x720) from assets/generated/thumb.png."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
HERE = Path(__file__).resolve().parent; EP = HERE.parent
BOLD = str(HERE / "fonts/Poppins-Bold.ttf")


def text(img, xy, s, size, fill, stroke=8):
    f = ImageFont.truetype(BOLD, size); sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((xy[0] + 6, xy[1] + 8), s, font=f, fill=(0, 0, 0, 220), stroke_width=stroke, stroke_fill=(0, 0, 0, 220)); img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(9)))
    ImageDraw.Draw(img).text(xy, s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(14, 10, 8, 255))


bg = Image.open(EP / "assets/generated/thumb.png").convert("RGB").resize((1280, 720), Image.LANCZOS).filter(ImageFilter.UnsharpMask(2, 90, 2))
img = ImageEnhance.Color(ImageEnhance.Contrast(ImageEnhance.Brightness(bg).enhance(1.15)).enhance(1.12)).enhance(1.15).convert("RGBA")
g = Image.linear_gradient("L").rotate(90).resize((1280, 720)); sh = Image.new("RGBA", img.size, (8, 6, 12, 0)); sh.putalpha(g.point(lambda v: int(max(0, 180 - v) * .95))); img.alpha_composite(sh)
text(img, (50, 60), "KİMSE", 150, (250, 246, 238, 255)); text(img, (50, 226), "DURAMADI", 136, (255, 62, 48, 255)); text(img, (56, 590), "STRAZBURG · 1518", 44, (240, 224, 200, 255), 4)
img.convert("RGB").save(EP / "thumbnail.png")
