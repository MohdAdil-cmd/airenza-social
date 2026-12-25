"""Google Business Profile post image for Airenza Aircon.

Background: realistic AI photo from Cloudflare Workers AI (free tier), no text in it.
On top: keyword headline, price and the full shop address, drawn by this script so the
spelling is always exact. If the AI service fails, a branded gradient is used instead.

Env: TITLE (keyword headline), PRICE, SLUG (file name), SCENE (photo description),
     CF_ACCOUNT_ID, CF_API_TOKEN (optional; without them the gradient is used).
Output: gbp/<SLUG>.jpg (1200x900)
"""
import base64
import io
import os
import sys

import requests
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F_BOLD = os.path.join(ROOT, "fonts", "Poppins-Bold.ttf")
F_MED = os.path.join(ROOT, "fonts", "Poppins-Medium.ttf")

W, H = 1200, 900
NAVY = (6, 30, 54)
BLUE = (0, 112, 192)
SKY = (0, 167, 255)
WHITE = (255, 255, 255)
ICE = (214, 238, 255)

ADDRESS_1 = "Shop No. 03, Krishna Kunj, Plot No. 87, Sector 17,"
ADDRESS_2 = "Ulwe, Navi Mumbai 410206"


def font(path, size):
    return ImageFont.truetype(path, size)


def ai_photo(scene):
    acc, tok = os.environ.get("CF_ACCOUNT_ID"), os.environ.get("CF_API_TOKEN")
    if not acc or not tok:
        print("No Cloudflare key, using gradient")
        return None
    prompt = (
        scene + ". Realistic professional photo, Indian home in Navi Mumbai, natural daylight, "
        "sharp focus, clean composition, no text, no letters, no logos, no watermark."
    )
    url = f"https://api.cloudflare.com/client/v4/accounts/{acc}/ai/run/@cf/black-forest-labs/flux-1-schnell"
    for attempt in range(3):
        try:
            r = requests.post(url, headers={"Authorization": f"Bearer {tok}"},
                              json={"prompt": prompt, "steps": 8}, timeout=90)
            if r.status_code == 200:
                b64 = r.json().get("result", {}).get("image")
                if b64:
                    return Image.open(io.BytesIO(base64.b64decode(b64))).convert("RGB")
            print("Cloudflare", r.status_code, r.text[:300])
        except Exception as e:  # noqa: BLE001
            print("Cloudflare error", e)
    return None


def gradient():
    img = Image.new("RGB", (W, H), NAVY)
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(NAVY[i] * (1 - t) + BLUE[i] * t) for i in range(3)))
    return img


def cover(img):
    s = max(W / img.width, H / img.height)
    img = img.resize((int(img.width * s) + 1, int(img.height * s) + 1), Image.LANCZOS)
    x, y = (img.width - W) // 2, (img.height - H) // 2
    return img.crop((x, y, x + W, y + H))


def shade(img):
    """Dark fade at top (for the headline) and bottom (for the address bar)."""
    over = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(over)
    for y in range(H):
        if y < 430:
            a = int(205 * (1 - y / 430) ** 1.2)
        elif y > 560:
            a = int(190 * ((y - 560) / (H - 560)) ** 1.1)
        else:
            a = 0
        d.line([(0, y), (W, y)], fill=(6, 22, 40, a))
    return Image.alpha_composite(img.convert("RGBA"), over)


def wrap(d, text, fnt, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if d.textlength(test, font=fnt) <= max_w:
            cur = test
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def pill(d, x, y, text, fnt, bg, fg, px=24, py=10):
    tw = d.textlength(text, font=fnt)
    h = fnt.size + py * 2
    d.rounded_rectangle([x, y, x + tw + px * 2, y + h], radius=h // 2, fill=bg)
    d.text((x + px, y + py - fnt.size * 0.12), text, font=fnt, fill=fg)
    return x + tw + px * 2


def main():
    title = os.environ.get("TITLE", "AC Service in Ulwe").strip()
    price = os.environ.get("PRICE", "").strip()
    slug = os.environ.get("SLUG", "test").strip()
    scene = os.environ.get("SCENE", "An Indian AC technician servicing a split air conditioner on a wall").strip()

    photo = ai_photo(scene)
    img = shade(cover(photo) if photo else gradient())
    d = ImageDraw.Draw(img)

    pill(d, 56, 48, "AIRENZA AIRCON  ·  OPEN 24x7", font(F_BOLD, 26), SKY, WHITE)

    size = 82
    while size > 50:
        fh = font(F_BOLD, size)
        lines = wrap(d, title, fh, W - 112)
        if len(lines) <= 2:
            break
        size -= 4
    y = 122
    for ln in lines:
        d.text((56, y), ln, font=fh, fill=WHITE, stroke_width=2, stroke_fill=(6, 22, 40))
        y += int(size * 1.12)
    if price:
        pill(d, 56, y + 26, price, font(F_BOLD, 42), WHITE, NAVY, 28, 12)

    # Address bar
    bar_top = H - 196
    d.rounded_rectangle([36, bar_top, W - 36, H - 32], radius=26, fill=(255, 255, 255, 242))
    # map pin icon
    cx, cy = 96, bar_top + 82
    d.ellipse([cx - 34, cy - 34, cx + 34, cy + 34], fill=SKY)
    d.ellipse([cx - 15, cy - 22, cx + 15, cy + 8], fill=WHITE)
    d.polygon([(cx - 13, cy - 2), (cx + 13, cy - 2), (cx, cy + 22)], fill=WHITE)
    d.ellipse([cx - 6, cy - 13, cx + 6, cy - 1], fill=SKY)
    d.text((154, bar_top + 24), ADDRESS_1, font=font(F_MED, 30), fill=NAVY)
    d.text((154, bar_top + 66), ADDRESS_2, font=font(F_BOLD, 36), fill=BLUE)
    d.text((154, bar_top + 118), "Air conditioning repair shop  ·  airenza.in", font=font(F_MED, 24), fill=(70, 96, 120))

    out_dir = os.path.join(ROOT, "gbp")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, slug + ".jpg")
    img.convert("RGB").save(out, "JPEG", quality=90, optimize=True)
    print("saved", out, "ai_photo" if photo else "gradient")


if __name__ == "__main__":
    sys.exit(main())
