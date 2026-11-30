import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = sys.argv[1]
REPO = str(__import__("pathlib").Path(__file__).resolve().parents[2])
POP = f"{REPO}/app/studio/assets/fonts/Poppins-Bold.ttf"
POPM = f"{REPO}/app/studio/assets/fonts/Poppins-Medium.ttf"
W, H = 2560, 1440
SAFE = (W // 2 - 773, H // 2 - 211, W // 2 + 773, H // 2 + 212)  # 1546x423: visible on every device
Y = (255, 205, 0)
rng = np.random.default_rng(3)

# background: near-black with soft grain and a dim warm light behind the title
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
glow = np.exp(-(((xx - W * 0.5) / (W * 0.42)) ** 2 + ((yy - H * 0.5) / (H * 0.35)) ** 2))
base = np.stack([0.050 + 0.035 * glow, 0.047 + 0.028 * glow, 0.043 + 0.012 * glow], -1)
base += rng.standard_normal((H, W, 1)).astype(np.float32) * 0.012
img = Image.fromarray((np.clip(base, 0, 1) * 255).astype(np.uint8)).convert("RGBA")

# big faint question-key watermarks outside the safe area (desktop / TV only)
logo = Image.open(f"{OUT}/logo2_anahtar.png").convert("RGB")
la = np.asarray(logo).astype(np.float32)
alpha = np.clip((la[..., 0] - 60) / 120, 0, 1)  # the yellow strokes only
mark = Image.fromarray(np.dstack([la, alpha * 255]).astype(np.uint8))
for x, y, s, a in ((W * 0.08, H * 0.5, 1100, 0.06), (W * 0.92, H * 0.5, 1100, 0.06)):
    m = mark.resize((s, s), Image.Resampling.LANCZOS)
    ma = np.asarray(m).astype(np.float32); ma[..., 3] *= a
    img.alpha_composite(Image.fromarray(ma.astype(np.uint8)), (int(x - s / 2), int(y - s / 2)))

d = ImageDraw.Draw(img)
# logo (circle) at the left of the safe area
L = 330
lg = logo.resize((L, L), Image.Resampling.LANCZOS)
mask = Image.new("L", (L, L), 0); ImageDraw.Draw(mask).ellipse((0, 0, L - 1, L - 1), fill=255)
lx, ly = SAFE[0] + 40, H // 2 - L // 2
img.paste(lg, (lx, ly), mask)
d.ellipse((lx - 6, ly - 6, lx + L + 6, ly + L + 6), outline=Y, width=6)

# title + tagline
tx = lx + L + 70
f1 = ImageFont.truetype(POP, 128)
d.text((tx, H // 2 - 40), "BİR GARİP ", font=f1, fill=(245, 242, 235), anchor="ls")
d.text((tx + f1.getlength("BİR GARİP "), H // 2 - 40), "TARİH", font=f1, fill=Y, anchor="ls")
d.rectangle((tx + 4, H // 2 + 2, tx + 150, H // 2 + 10), fill=Y)
slogan = "Tarihin en tuhaf, şaşırtıcı ve “vay be” dedirten hikâyeleri"
size = 50
while ImageFont.truetype(POPM, size).getlength(slogan) > SAFE[2] - tx - 20:
    size -= 1
f2 = ImageFont.truetype(POPM, size)
d.text((tx, H // 2 + 85), slogan, font=f2, fill=(215, 210, 200), anchor="ls")
f3 = ImageFont.truetype(POPM, 31)
d.text((tx, H // 2 + 150), "SHORTS  ·  BELGESELLER  ·  TARİHTE BUGÜN", font=f3, fill=(150, 145, 135), anchor="ls")
img.convert("RGB").save(f"{OUT}/youtube_kapak_2560x1440.png")

# preview with the device crops marked
pv = img.convert("RGB").copy(); p = ImageDraw.Draw(pv)
p.rectangle((0, H // 2 - 212, W, H // 2 + 212), outline=(80, 160, 255), width=6)       # desktop
p.rectangle(SAFE, outline=(255, 70, 70), width=6)                                        # all devices
p.text((20, H // 2 - 270), "masaüstü", font=f3, fill=(80, 160, 255))
p.text((SAFE[0], SAFE[1] - 50), "her cihazda görünen alan", font=f3, fill=(255, 70, 70))
pv.resize((1280, 720)).save(f"{OUT}/kapak_onizleme.jpg", quality=90)
# phone view (safe area only)
img.crop(SAFE).convert("RGB").resize((773, 212)).save(f"{OUT}/kapak_telefon.jpg", quality=90)
print(tx + f1.getlength("BİR GARİP TARİH"), SAFE[2])
